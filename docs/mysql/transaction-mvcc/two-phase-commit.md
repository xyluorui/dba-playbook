# MySQL 两阶段提交：从 COMMIT 到崩溃恢复

> 适用：MySQL 8.0.x；单实例、InnoDB 普通写事务；`log_bin=ON`、`sql_log_bin=ON`。事件示例按 `binlog_format=ROW`、`gtid_mode=ON`。
>
> 草稿

**MySQL 内部两阶段提交解决的是：实例崩溃后，InnoDB 的数据结果和 binlog 里的事务历史如何保持一致。**

![MySQL 两阶段提交示意图](../../assets/two-phase-commit.png)

*图源：[小林 coding《MySQL 日志》](https://www.xiaolincoding.com/mysql/lock/how_update.html)。*

MySQL 8.0 在 InnoDB 和 Server 之间协调提交。InnoDB 先把事务推进到 prepare，Server 再写出包含内部 XID 的 binlog 提交记录并按策略同步，随后由 InnoDB 完成 commit。实例重启时，即使引擎只留有 prepare 状态，只要存在匹配的完整 binlog 提交记录，也能完成提交。

## 为什么需要两阶段提交 <a href="#why-2pc" id="why-2pc"></a>

假设两边分别决定提交。若 binlog 先保留了完整事务，而源实例恢复不出这笔事务，已有的复制历史可能包含源实例丢失的修改。若只有 InnoDB 完成提交，对应修改可能留在源库，复制和时间点恢复却缺少这笔事务的事件。

两阶段提交把这个问题变成重启后的裁决。引擎尚未进入 prepare 时，普通活跃事务会回滚。引擎恢复出 prepare 后，则以有效的 binlog 提交记录为准。图中的 A、B 是用于说明这一点的两个崩溃时刻，具体裁决仍以重启时能恢复的日志为准。

![MySQL 两阶段提交的崩溃点示意图](../../assets/two-phase-commit.png)

## 两阶段提交有什么问题

提交路径需要协调 InnoDB 和 binlog。存储写入或同步延迟会拉长提交时间；并发事务还要在组提交的阶段之间排队，协调 binlog 写入、同步和引擎的最终提交。批量优化的具体流程见[MySQL 组提交：Flush、Sync 与 Commit](group-commit.md)。

### 为什么两阶段提交的磁盘 IO 次数会很高？

InnoDB redo 和 Server 的 binlog 分别有内存缓冲区，有各自的持久化要求。MySQL 8.0 使用“双 1”配置时，提交路径需要等待所需的 redo 和 binlog 同步。多笔事务可以共用一次同步，所以实际 I/O 次数取决于组提交批次和负载，不宜按每笔事务固定两次刷盘估算。完整参数范围见[“双 1”保护的是什么](#durability)。

## 一笔 UPDATE 怎样提交 <a href="#commit-path" id="commit-path"></a>

执行 `UPDATE` 时，InnoDB 修改缓冲池中的页并生成 redo、undo；Server 把对应行变更放进事务的 binlog cache。此时既不要求数据页落盘，也不能把缓存中的行事件当作已提交。收到 `COMMIT` 后，正常路径如下：

```mermaid
flowchart LR
  accTitle: InnoDB 写事务的提交路径
  accDescr: InnoDB 先准备，Server 写入并同步 binlog 提交记录，再由 InnoDB 完成提交，最后返回成功。
  A["InnoDB prepare"] --> B["Server 写 binlog"]
  B --> C["按策略同步 binlog"]
  C --> D["InnoDB commit"]
  D --> E["客户端收到成功"]
```

1. **Prepare**：InnoDB 记录事务的准备状态，还没做最终提交。这里的逻辑阶段不等于每笔事务都单独调用一次 `fsync()`。
2. **Commit**：Server 将事务事件及 `Xid` 提交事件写入 binlog，按策略同步，再让 InnoDB 完成提交。这里的内部 `Xid` 用于关联准备状态和提交记录，不是复制使用的 GTID。

**两阶段提交和组提交不是一回事。** 2PC 规定谁先准备、谁记录决定；组提交让多笔事务共享 I/O。MySQL 8.0.46 的 [`MYSQL_BIN_LOG::ordered_commit()` 源码文档](https://dev.mysql.com/doc/dev/mysql-server/8.0.46/group__Binary__Log.html)显示，源端正常路径在引擎 prepare 后进入 **Flush → Sync → Commit**：Flush 批量处理引擎日志并写出各会话的 binlog cache；Sync 按 `sync_binlog` 策略同步；Commit 完成引擎提交。所以 `sync_binlog=1` 并不意味着一笔事务独占一次 binlog 同步。

## 崩溃后怎么判断提交还是回滚 <a href="#crash-recovery" id="crash-recovery"></a>

以下按“双 1”、存储正确兑现同步、日志未损坏的正常恢复路径讨论。判断依据是**重启时实际能恢复的状态**，不是应用之前看到了什么。

| 重启时看到什么 | 如何处理 |
| --- | --- |
| InnoDB 恢复出仍活跃、未准备的事务 | 用 undo 撤销未提交的改动。 |
| InnoDB 恢复出 prepared 事务，但 binlog 没有匹配的完整提交记录 | 回滚。日志尾部只有行事件或只有不完整的事务，不算提交。 |
| InnoDB 恢复出 prepared 事务，binlog 有匹配的完整提交记录 | 按内部 XID 匹配，完成引擎提交。无须把 binlog 的行事件重新执行一遍。 |
| InnoDB 的已提交状态已持久化 | 保留提交结果；客户端仍可能因断线没收到成功响应。 |

**写入文件不等于已同步到持久介质。** 如果崩溃发生在写 binlog 后、同步完成前，不能仅凭崩溃时间认定事务会回滚：还要看那条完整记录是否实际留存。单独看到 redo 里有这次修改，也不能认定事务已经提交。详见 [内部两阶段提交与事务裁决](../log/binlog-commit-decision.md#recovery)和 [InnoDB 崩溃恢复](../log/innodb-crash-recovery.md)。

## “双 1”保护的是什么 <a href="#durability" id="durability"></a>

两个参数均为全局动态变量，自 MySQL 8.0.11（8.0 首个 GA 版本）起，在 8.0 系列中默认都为 `1`。

| 参数 | 设为 `1` | 放宽后的边界 |
| --- | --- | --- |
| [`innodb_flush_log_at_trx_commit`](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-parameters.html#sysvar_innodb_flush_log_at_trx_commit) | 按提交要求写入并同步 redo，允许批量处理。 | `0` 通常周期性写入并同步，`2` 提交时写入、通常周期性同步；异常时可能丢失尚未持久化的 redo，不能把默认周期视为丢失上限。 |
| [`sync_binlog`](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html#sysvar_sync_binlog) | 每个提交组在引擎最终提交前同步 binlog。 | `0` 依赖操作系统同步；`N > 1` 每 N 个提交组同步。断电或操作系统崩溃时，已提交事务可能缺少 binlog 记录。 |

“双 1”是源实例本地持久性的推荐配置，不保证存储故障不丢数据，也不保证[副本已经收到或应用事务](../replication-ha/replication-confirmation-models.md)。不要为了降低提交延迟直接放宽参数；先评估可接受的数据丢失和复制不一致风险。

## 如何只读核对 <a href="#observe" id="observe"></a>

在 MySQL 8.0 源实例上，用以下查询核对版本、日志开关、当前会话日志格式、GTID 模式和刷盘配置：

```sql
mysql> SELECT VERSION(), @@GLOBAL.log_bin, @@SESSION.sql_log_bin,
    ->        @@SESSION.binlog_format, @@GLOBAL.gtid_mode,
    ->        @@GLOBAL.innodb_flush_log_at_trx_commit, @@GLOBAL.sync_binlog;
```

在持有**未加密测试 binlog 副本**的分析机上，用 MySQL 8.0 自带的 `mysqlbinlog` 解码（路径换成实际测试文件，不回放到数据库）：

```bash
$ mysqlbinlog --base64-output=DECODE-ROWS -vv /path/to/test-binlog.000001
```

按同一事务查找 GTID、`Table_map`、`Update_rows` 和结尾的 `Xid`。这只能观察 binlog 中的事件与提交边界，不能直接观察 InnoDB prepare、证明当时完成了物理同步，或替代崩溃恢复验证。见 [MySQL 8.0：mysqlbinlog 的行事件显示](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysqlbinlog-row-events.html)。

## 两个容易混淆的问题 <a href="#faq" id="faq"></a>

- **内部 2PC 等于分布式 XA 吗？** 不等于。这里协调同一 MySQL 实例内的 InnoDB 与 binlog；[外部 XA](transaction-control-and-xa.md#xa)中，MySQL 是资源管理器，外部协调者决定全局事务结果。`XA RECOVER` 用于查看处于 PREPARED 状态的外部 XA 分支，不用于排查普通 `COMMIT` 的内部阶段。见 [MySQL 8.0：XA 事务状态](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/xa-states.html)。
- **COMMIT 超时可以直接重试吗？** 不能把超时当成回滚。应用宜在同一事务内写入带唯一约束的业务请求号；断线重连后到当前可写源实例核对结果，用同一个请求号幂等重试，而不是再执行一次没有去重保护的扣减。
