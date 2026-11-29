# InnoDB 崩溃恢复机制 <a href="#concept-crash-recovery" id="concept-crash-recovery"></a>

> 适用：MySQL 8.0.x，单实例、InnoDB 持久表上的普通 DML。涉及 Server 提交裁决时，假定 `log_bin=ON`、`sql_log_bin=ON`、`binlog_format=ROW`、`gtid_mode=ON`。不展开副本中继日志、外部 XA 或原子 DDL 的恢复细节。
>
> 草稿 · 更新 2026-11-29 · 依据 MySQL 8.0 官方手册和 8.0.46 源码文档整理，未做故障注入验证。

**崩溃恢复要回答两个不同的问题：磁盘上的页缺了哪些修改？哪些事务的修改最终应该保留？** InnoDB 用 Doublewrite（必要时）和 redo 恢复页，用 undo 撤销该回滚的事务；对于处在内部 prepare 状态的普通事务，Server 用 binlog 中有效的提交记录决定提交还是回滚。

## 为什么磁盘上的页不能直接当作事务结果 <a href="#starting" id="starting"></a>

执行 `UPDATE` 后，修改首先发生在缓冲池里。**页刷盘和事务提交各自推进**，崩溃时可以同时遇到两种情况：

- **事务已提交，数据页还没写回。** 提交不要求所有相关数据页立即刷盘；只要必要的持久化材料还在，重启就可以用 redo 补上页的变化。
- **数据页已经写回，事务还没提交。** 后台刷脏页可以早于提交。写回的是整页，页里可能同时有不同事务的修改；重启不能丢掉整张页，而要用 undo 撤销未提交事务自己的改动。

这靠 [WAL（预写日志）](redo-write-ahead.md)保证：在一个脏页写回表空间前，覆盖该页修改所需的 redo 必须先持久化。WAL 约束的是 **redo 和数据页的写入顺序**，不是要求数据页等到事务提交才刷盘。

| 恢复材料 | 解决的问题 | 不能据此推断什么 |
| --- | --- | --- |
| Doublewrite 完整页副本 | 目标页写了一半时，能否换回一张可用的页 | 这张页上的事务是否都已提交 |
| Redo | 完整页还缺哪些修改，包括数据页和 undo 页的变化 | 记录里的修改是否属于已提交事务 |
| Undo | 某个事务应该撤销时，怎样撤销其行与索引改动 | Server 是否已经记录该事务的提交决定 |
| Binlog | 对内部 prepared 事务，是否有可用的提交记录 | 数据页是否已经写回，或副本是否已应用 |

## 第一步：从检查点找出需要扫描的 redo <a href="#checkpoint" id="checkpoint"></a>

**LSN（Log Sequence Number）是 redo 流的位置**，不是事务 ID、GTID 或 binlog 文件偏移。启动时，InnoDB 找到最近的有效检查点，从那里向前扫描直到有效日志的末尾，并识别涉及的表空间。恢复读不到崩溃前还只存在于进程内存里的 redo。如果 redo 引用的表空间没有找到，恢复可能无法继续；此时应该核对挂载和表空间路径，而不是删除 redo 绕过错误。

MySQL 8.0 使用 **模糊检查点（fuzzy checkpoint）**。它不是某个时刻的全库快照，也不会要求一次刷完整个缓冲池。后台分批刷脏页，检查点推进后，早于该位置、已反映在磁盘页中的修改不必再从 redo 补做，但这些修改不见得都已提交。某些磁盘页也可能已经包含检查点之后的修改。这就是为什么**从哪个位置扫描日志**和**对某个页实际应用哪些记录**是两个问题。[MySQL 8.0：InnoDB 检查点](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-checkpoints.html) · [恢复中的表空间发现](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-recovery.html)

版本差异：MySQL 8.0.30 起用 `innodb_redo_log_capacity` 配置 redo 容量，默认位于 `#innodb_redo/` 的文件采用 `#ib_redoN` 命名；此前由 `innodb_log_file_size` 与 `innodb_log_files_in_group` 管理，常见文件名是 `ib_logfile0`、`ib_logfile1`。**配额和文件大小不等于实际需扫描的日志量。** [MySQL 8.0：Redo Log](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-redo-log.html)

## 第二步：必要时修复页，再按页进度应用 redo <a href="#pages" id="pages"></a>

### Doublewrite：先有一张可用的页

一次 InnoDB 页写入可能跨多个底层写单元。如果写了一部分就崩溃，磁盘页可能混有新旧内容，这就是 **torn page（页撕裂）**。Redo 通常只记录如何修改页，而不是为每次变化保存完整页镜像，不能指望它总能凭空重建破损页。

启用完整的 Doublewrite 保护时，InnoDB 先把待刷页写到 Doublewrite 区，再写入表空间的目标位置。恢复时，如果目标页不完整且存在可用的完整副本，InnoDB 可以用副本修复目标页，然后再补所需的 redo。正常的旧页本身没有坏，不需要因为 LSN 较旧就换页。Doublewrite 也不是备份：没有可用副本时，它不能救回任意损坏或丢失的页。

MySQL 8.0.20 起，Doublewrite 区从系统表空间移到独立文件；8.0.30 起支持 `DETECT_AND_RECOVER`（等同于 `ON`）与 `DETECT_ONLY`。后者只写检测所需的元数据，不保存可用于修复的完整页副本。[MySQL 8.0：Doublewrite Buffer](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-doublewrite-buffer.html)

### Redo：只补页上还没有的修改 <a href="#redo" id="redo"></a>

对完整页或已修复的页，InnoDB 根据页 LSN 和 redo 记录的位置识别哪些变化已经体现在页里、哪些还需要补做。也就是说，**不是从检查点开始把每条操作盲目再做一遍**。例如，一次 B+ 树结构调整可能涉及多个页。MySQL 8.0.46 的实现以 mini-transaction（MTR）组织这类底层修改，只恢复完整的 redo 记录组；一个 MTR 不是一次 SQL 事务，完整的 MTR 不等于 SQL 事务已提交。[MySQL 8.0.46：Redo 日志记录组与 WAL](https://dev.mysql.com/doc/dev/mysql-server/8.0.46/PAGE_INNODB_REDO_LOG.html) · [页恢复实现 `log0recv.cc`](https://dev.mysql.com/doc/dev/mysql-server/8.0.46/log0recv_8cc.html)

Redo 会恢复包括未提交事务在内的页变化，也会恢复 undo 页和恢复事务状态所需的底层信息。**先让页和事务元信息有可用的恢复基础，再决定哪些改动该撤销**，并不意味着未提交数据对业务可见。

## 第三步：根据事务状态提交或回滚 <a href="#undo" id="undo"></a>

以下裁决按「双 1」、存储正确兑现同步、恢复所需文件完好讨论。正常 `COMMIT` 的时序见 [MySQL 两阶段提交：从 COMMIT 到崩溃恢复](../transaction-mvcc/two-phase-commit.md#commit-path)。

| 重启时恢复出的状态 | 正常恢复如何处理 |
| --- | --- |
| 事务仍活跃，尚未进入 prepare | 使用 undo 回滚，即使它的改动已经刷入表空间。 |
| 内部 prepared，并找到匹配的有效 binlog 提交记录 | 完成 InnoDB 提交，不重新执行 binlog 的行事件。 |
| 内部 prepared，但在正常可读的 binlog 中没有匹配的完整提交记录 | 回滚。日志尾部只有行事件、没有完整事务结束记录，不算提交。 |
| 引擎已恢复出已提交状态 | 保留改动；客户是否收到成功响应是另一回事。 |

在正常的 binlog 恢复路径上，Server 检查最后一个需要恢复的 binlog 文件，收集完整的内部事务 XID，并确定最后有效位置。用于匹配的内部 XID **不是**复制用的 GTID。日志文件丢失、比预期短或损坏是异常，不应把它当成普通的「事务没有提交」。如果是**外部 XA**，恢复后仍处于 PREPARED 的分支要根据外部协调者的决定处理，不能套用普通事务的表格。[MySQL 8.0：Binlog 崩溃恢复](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/binary-log.html) · [8.0.46：`Binlog_recovery`](https://dev.mysql.com/doc/dev/mysql-server/8.0.46/classbinlog_1_1Binlog__recovery.html) · [MySQL 8.0：XA 状态](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/xa-states.html)

**用一笔跨页转账串起来（机制推演，不是实测）**：同一笔事务修改借方页和贷方页。崩溃时，假设借方页已经刷盘，贷方页尚未刷盘，但两边的 redo 都已留存。恢复时，InnoDB 跳过借方页上已有的修改，补齐贷方页。若事务仍然活跃，两边改动都要撤销；若恢复出内部 prepared，且 binlog 中有有效的提交记录，则保留两边改动。**同样的页恢复过程，可以得出不同的事务结果。**

```mermaid
flowchart TB
  accTitle: MySQL 8.0 崩溃恢复的两层问题
  accDescr: 先按检查点和有效 redo 恢复页，必要时借助 Doublewrite，再根据事务状态决定保留或撤销改动。
  A["从有效检查点扫描 redo"] --> B["需要且有完整副本时修复破损页"]
  B --> C["按页 LSN 补做遗漏的修改"]
  C --> D{"恢复出的普通事务状态"}
  D -->|已提交| E["保留改动"]
  D -->|仍活跃| F["用 undo 撤销"]
  D -->|内部 prepared| G{"有匹配的完整 binlog 提交记录？"}
  G -->|有| H["完成引擎提交"]
  G -->|没有| F
```

## 能恢复到哪里：区分进程崩溃和整机掉电 <a href="#durability" id="durability"></a>

写进日志文件和同步到可靠介质不是一回事。只有 `mysqld` 退出时，操作系统页缓存可能仍在；操作系统崩溃或整机掉电时，没有真正持久化的内容可能消失。所以一次杀进程测试成功，不能替代掉电验证。

- **InnoDB redo**：自 MySQL 8.0.11（8.0 首个 GA）起，`innodb_flush_log_at_trx_commit` 默认 `1`，按提交要求写出并同步。值 `0` 通常周期性写出及同步；值 `2` 在提交时写出，通常周期性同步。较弱配置可能丢失已经向应用确认的近期事务；不能把默认刷盘周期当成确定的丢失上限。
- **Server binlog**：自 MySQL 8.0.11 起，`sync_binlog` 默认 `1`，每个提交组同步；`0` 交由操作系统同步，`N > 1` 时每 N 个提交组同步。放宽该参数后，主机故障可能造成已提交的 InnoDB 修改缺少对应的 binlog 历史，影响复制或 PITR。
- **双 1 的边界**：需要把 `COMMIT` 成功作为本地持久化的确认点时，推荐两项都设为 `1`，前提是存储正确兑现同步。这不保证磁盘损毁后仍能恢复，也不保证[副本已收到或应用事务](../replication-ha/replication-confirmation-models.md)。即使本地提交已落定，应用断线仍可能没收到响应；应在当前可写实例用同一业务请求号核对并幂等重试。

参考：[InnoDB 提交刷盘参数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-parameters.html#sysvar_innodb_flush_log_at_trx_commit) · [Binlog 同步策略](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html#sysvar_sync_binlog)

## 怎么判断正在恢复，还是恢复卡住了 <a href="#availability" id="availability"></a>

1. **尚不能连接：先读出故障实例的 MySQL 错误日志。** 按时间区分 InnoDB 初始化、redo 扫描与应用、Server 提交协调，以及启动失败。若日志进度在推进且没有重复的页损坏或 I/O 错误，不要用反复重启来「催」恢复。若报告文件缺失、校验错误、磁盘 I/O 错误或 binlog 短于预期，优先保留现场并检查存储、挂载和错误上下文。不要删除 redo 或 binlog。
2. **已能连接，但部分写入仍卡住：检查后台回滚和锁。** Redo 应用在 InnoDB 初始化时完成，后台回滚却可能和新连接并行；被恢复事务持有的锁可能继续阻塞访问。不要把后台回滚和 purge 混为一谈：回滚撤销未提交改动，purge 清理不再需要的历史版本。不能从 `History list length` 推出回滚百分比。
3. **决定是否恢复流量：验证业务而非只看端口。** 按业务不变量核对关键数据及超时请求，观察锁等待与错误率；如果实例承担复制源角色，再分别核对副本的接收与应用进度。把「进程启动」「SQL 能连」「关键路径恢复」当作不同时间点记录。

总体耗时取决于日志有效区间、要读写多少页、存储性能和待回滚事务的工作量。**Checkpoint age（当前 LSN 与检查点 LSN 的差）只是 redo 处理量的线索，不是重启 ETA，也不包含回滚成本。** [MySQL 8.0：恢复阶段及后台回滚](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-recovery.html)

### 实例可连接后的只读检查 <a href="#observe" id="observe"></a>

在故障实例用有监控权限的账号执行以下 MySQL 8.0 查询。重点看同一实例的多次采样以及错误日志；这些结果不能替代崩溃前的配置和指标快照。`@@SESSION` 只代表当前诊断连接，不代表故障前的业务连接。

```sql
mysql> SELECT VERSION(), @@GLOBAL.log_bin, @@SESSION.sql_log_bin, @@SESSION.binlog_format,
    ->        @@GLOBAL.gtid_mode, @@GLOBAL.innodb_flush_log_at_trx_commit,
    ->        @@GLOBAL.sync_binlog, @@GLOBAL.innodb_doublewrite,
    ->        @@GLOBAL.innodb_force_recovery;
mysql> SHOW ENGINE INNODB STATUS\G
mysql> SELECT trx_id, trx_state, trx_started, trx_rows_locked, trx_rows_modified
    -> FROM information_schema.innodb_trx
    -> WHERE trx_state = 'ROLLING BACK';
mysql> SELECT requesting_engine_transaction_id, blocking_engine_transaction_id
    -> FROM performance_schema.data_lock_waits;
```

`SHOW ENGINE INNODB STATUS` 的 `LOG` 和 `TRANSACTIONS` 段可用于观察日志位置和事务状态；`ROLLING BACK` 本身不证明是崩溃恢复导致的回滚，需同启动日志和锁等待对应起来。MySQL 8.0.30 起可直接采集三个 LSN 状态量（更早的 8.0 版本看 InnoDB Monitor 的 `LOG` 段）：

```sql
mysql> SHOW GLOBAL STATUS WHERE Variable_name IN (
    ->   'Innodb_redo_log_current_lsn',
    ->   'Innodb_redo_log_flushed_to_disk_lsn',
    ->   'Innodb_redo_log_checkpoint_lsn'
    -> );
```

当前 LSN 与已同步 LSN 的差反映 redo 生成与同步之间的距离，不是「可能丢失的事务数」；当前 LSN 与检查点之差反映检查点落后多少，不是「还剩多少数据页要重做」。参考：[InnoDB Monitor](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-standard-monitor.html) · [Server 状态变量](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/server-status-variables.html) · [INNODB_TRX](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/information-schema-innodb-trx-table.html) · [data_lock_waits](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-data-lock-waits-table.html)

## 崩溃恢复、强制恢复和 PITR 的边界 <a href="#boundaries" id="boundaries"></a>

| 场景 | 应走的路径 |
| --- | --- |
| 意外退出，但表空间和日志可用 | 正常启动，由 MySQL 自动恢复；不需要手工重放 binlog 行事件。 |
| 正常启动因损坏失败 | 保留原始文件，优先评估可用备份或健康副本。如需抢救可读数据，在隔离的物理副本上评估 `innodb_force_recovery`，不把能连上当作已修复。 |
| 误删已提交，或原盘丢失且不能原地恢复 | 用经验证的备份，在独立目标实例做 [PITR](../ops/backup-and-recovery-model.md)，按 binlog 事务边界回放到目标位置并做数据验证。正常重启不会撤销已提交的误操作。 |

MySQL 8.0 中 `innodb_force_recovery` 是启动参数，默认 `0`；用于紧急启动后尽量导出可读数据。仅在保留原始副本的前提下，从最低非零级别开始验证，按需要逐级提高。级别 `3` 会跳过崩溃后的事务回滚，`6` 会跳过 redo 前滚，`4` 及以上可能永久损坏文件。**退出抢救模式不是把数值改回 `0` 就能恢复一致性**：应在干净实例还原或导入，并校验数据后再考虑接流量。[MySQL 8.0：强制恢复](https://dev.mysql.com/doc/refman/8.0/en/forcing-innodb-recovery.html) · [MySQL 8.0：时间点恢复](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/point-in-time-recovery.html)

## 延伸阅读 <a href="#references" id="references"></a>

* [Redo、Undo、Binlog 与日志体系](transaction-log-recovery.md)：三类日志的职责与边界。
* [MySQL 两阶段提交：从 COMMIT 到崩溃恢复](../transaction-mvcc/two-phase-commit.md)：从一笔事务理解 prepare、组提交、XID 和客户端结果未知。
* [Undo、历史链与 Purge](../transaction-mvcc/undo-purge-horizon.md)：区分事务回滚、一致性读与历史版本清理。
