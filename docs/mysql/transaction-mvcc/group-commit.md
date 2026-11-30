# MySQL 组提交：Flush、Sync 与 Commit

> 适用：MySQL 8.0.x；单实例、InnoDB 普通写事务；`log_bin=ON`、`sql_log_bin=ON`、`binlog_order_commits=ON`。复制相关说明按 `binlog_format=ROW`、`gtid_mode=ON`。
>
> 草稿 · 更新 2026-11-29 · 基于参考文章与官方资料整理；未执行本文的性能对比或崩溃实验。

**组提交（group commit）让多笔独立事务共用日志同步，摊薄持久化成本；它不把这些事务合并成一笔事务。**

先阅读[两阶段提交](two-phase-commit.md)：2PC 解决 InnoDB 与 binlog 的提交决定如何一致，组提交解决并发提交时怎样减少重复同步。本文以 `innodb_flush_log_at_trx_commit=1`、`sync_binlog=1`（“双 1”）解释正常成功路径，不包含外部 XA、混合存储引擎和日志 I/O 失败处理。

## 为什么需要组提交 <a href="#why-group-commit" id="why-group-commit"></a>

[WAL](../log/redo-write-ahead.md) 使提交不必等待修改过的数据页全部写回磁盘，但仍需满足日志的持久化要求。并发小事务频繁等待同步时，日志同步延迟可能成为吞吐瓶颈。

理解这里的“刷盘”，要区分三个动作：

| 动作 | 含义 | 能否直接当作事务持久化完成 |
| --- | --- | --- |
| 修改内存日志缓冲 | 生成 redo、累积会话 binlog cache | 不能。 |
| 写日志文件 | 把缓冲内容写到文件；普通缓冲 I/O 下可能仍在操作系统缓存 | 不能仅凭写入完成判断。 |
| 同步日志 | 用同步操作满足相应日志的持久化要求 | 仍需结合另一份日志及事务状态判断，且依赖存储正确兑现同步。 |

假设若干笔事务的 binlog 已写出，一次同步可以覆盖它们，而不是每笔事务各自等待一次同步。这是机制示意，不代表同步耗时固定，也不代表吞吐按组大小线性增长。写入字节数、锁竞争、CPU、热点行和存储带宽仍可能限制性能。

未开启 binlog 时，InnoDB 自身也能批量满足多个事务的 redo 持久化要求；开启 binlog 后，Server 需要在保持内部 2PC 顺序的同时协调两份日志。不能把早期版本中 binlog 对组提交的限制套用到 MySQL 8.0，认为“开启 binlog 就没有 redo 组提交”。

## 三阶段怎样协作 <a href="#stages" id="stages"></a>

MySQL 8.0.46 的 [`MYSQL_BIN_LOG::ordered_commit()` 源码文档](https://dev.mysql.com/doc/dev/mysql-server/8.0.46/group__Binary__Log.html)给出了阶段、队列和执行顺序。进入该路径前，引擎已经 prepare；此时可以暂缓单笔事务的日志同步，由后续批量操作承担。

```mermaid
flowchart LR
  accTitle: MySQL 源端组提交的三阶段
  accDescr: 多个已准备的事务入队，Flush 批量处理 redo 并写出 binlog，Sync 同步 binlog，Commit 完成各事务的引擎提交。
  A["多个事务分别 prepare"] --> B["Flush 队列<br/>批量处理 redo<br/>写出 binlog cache"]
  B --> C["Sync 队列<br/>按策略同步 binlog"]
  C --> D["Commit 队列<br/>完成各事务的引擎提交"]
  D --> E["唤醒等待线程<br/>各会话返回结果"]
```

这是源实例普通事务的三阶段主路径。上述源码文档还列出副本应用线程维持提交顺序的 Stage 0，不应把它当成所有源端事务都要经过的额外刷盘阶段。

### Leader 与 follower

每个阶段有队列和相应的并发控制。线程进入一个空队列时成为该阶段的 **leader**，代表队列中的事务执行阶段工作；后续加入的 **follower** 等待最后阶段完成。Leader 是执行提交的会话线程所承担的角色，不是单独的后台线程，也不是整个实例永久只有一个 leader。

进入下一阶段时，当前队列还可能与已经等待的事务汇合，因此不同阶段的批次成员和 leader 不必始终相同。各阶段可以流水推进：前一批处理引擎提交时，后一批可以处理日志。它不是用一把全局锁把所有事务从 prepare 到响应完整串行化。

### Flush：先保证引擎日志，再写 binlog

1. Leader 收集本阶段队列，调用引擎日志处理接口。在本文“双 1”前提下，满足这批已准备事务所需的 redo 持久化要求。
2. 将各会话的 binlog cache 按顺序写入 binlog 文件，保留每笔事务各自的事件和提交边界。
3. 推进到 Sync 阶段。

**这里的 Flush 不表示数据页全部落盘，也不表示 binlog 已经完成同步。** Redo 与 binlog 有不同的缓冲和同步路径，不能仅凭阶段名推断它们的持久化状态。

### Sync：一批事务共享 binlog 同步

Leader 按 `sync_binlog` 策略决定是否同步 binlog。本文设为 `1`，每个提交组都要求同步；一次同步可覆盖组内多笔事务。

`binlog_group_commit_sync_delay` 可以在同步前主动多等一会儿，使更多事务加入；`binlog_group_commit_sync_no_delay_count` 可以在事务数量达到阈值时提前结束这段等待。两个参数控制的是等待策略，不是内部 2PC 的开关。

### Commit：完成各自的引擎提交

本文 `binlog_order_commits=ON` 时，由 leader 按 binlog 顺序调用各事务的引擎提交。InnoDB 完成事务状态转换、释放相应事务锁，随后等待线程被唤醒，各会话继续返回。

不要把这一阶段理解成“再把每笔事务的数据页同步到磁盘”。在前面已持久化 prepare 所需 redo 和完整 binlog 提交记录的前提下，恢复已经有提交依据，因此不需要为每笔事务再单独同步一次 redo commit 记录后才保证可恢复；这也不等于 Commit 阶段绝不生成 redo、绝无 I/O 或没有耗时。

若把 `binlog_order_commits` 设为 `OFF`，引擎提交可以由各线程执行，顺序可能不同于 binlog 顺序，不能继续套用上述有序 Commit 描述。见[官方参数说明](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html#sysvar_binlog_order_commits)。

## 组提交是否改变崩溃裁决 <a href="#recovery" id="recovery"></a>

**不改变。批量的是 I/O，恢复裁决仍落实到每笔事务。** 以下继续假设“双 1”、日志未损坏且存储正确兑现同步。

| 崩溃窗口 | 重启时的判断 |
| --- | --- |
| Flush 已完成，binlog 同步尚未完成 | Redo 中可能有 prepared 事务；若 binlog 没有匹配的完整提交记录则回滚，有有效记录则可完成提交。不能只凭“还没 Sync”断言一定回滚。 |
| Sync 成功，尚未完成引擎 Commit | 对有匹配完整 binlog 提交记录的 prepared 事务完成提交。 |
| 引擎已提交，但客户端未收到成功 | 事务可能已经提交，断线或超时不等于回滚。 |

同组事务仍有独立的内部 XID、事务边界和客户端结果，不构成“全组一起成功或一起失败”的业务原子性保证。具体匹配和恢复过程见[两阶段提交的崩溃裁决](two-phase-commit.md#crash-recovery)。

## 参数：等待、吞吐与持久性 <a href="#parameters" id="parameters"></a>

以下均为 MySQL 8.0 的全局动态变量。默认值以 8.0 首个 GA 版本 8.0.11 为起点；8.0 系列中下表所列默认值一致。参数定义见[binlog 官方手册](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html)和 [InnoDB 官方手册](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-parameters.html#sysvar_innodb_flush_log_at_trx_commit)。

| 参数 | 自 8.0.11 起的默认值 | 影响与风险 |
| --- | --- | --- |
| `innodb_flush_log_at_trx_commit` | `1` | 保持提交所需 redo 的持久性；设为 `0` 或 `2` 会改变故障丢失边界，不是开启组提交的方法。 |
| `sync_binlog` | `1` | 每个提交组同步 binlog；`0` 依赖操作系统，`N > 1` 每 N 个提交组同步，故障时可能丢失已提交事务的 binlog。 |
| `binlog_group_commit_sync_delay` | `0` | 单位微秒，范围 `0–1000000`；`0` 不主动延迟，但自然并发仍可组提交。增加它可能以延迟换批量，也可能加剧竞争。 |
| `binlog_group_commit_sync_no_delay_count` | `0` | 范围 `0–100000`；`0` 不因数量提前结束等待。正值为提前结束 delay 的数量阈值，不是固定组大小，也不是组大小上限；delay 为 `0` 时无效。 |
| `binlog_order_commits` | `ON` | 维持引擎提交与 binlog 顺序；不要仅为吞吐就关闭。 |

`sync_binlog=0` 或 `1` 时，delay 对每个提交组生效；`sync_binlog=N > 1` 时，每 N 个提交组应用一次 delay。`sync_binlog=0` 下即使配置了等待，也不会因此获得强制同步的持久性保证。

**主动等待不等于必然收益。** 低并发时可能等完仍凑不出更多事务；高并发时可能本来已有足够批量，再加等待只增加排队、锁持有时间和尾延迟。没有适用于所有实例的“最佳微秒数”。

## 如何只读核对 <a href="#observe" id="observe"></a>

在 MySQL 8.0 源实例上执行；只查询，不修改全局配置：

```sql
mysql> SELECT VERSION(), @@GLOBAL.log_bin, @@SESSION.sql_log_bin,
    ->        @@SESSION.binlog_format, @@GLOBAL.gtid_mode;
mysql> SHOW GLOBAL VARIABLES WHERE Variable_name IN (
    -> 'innodb_flush_log_at_trx_commit', 'sync_binlog',
    -> 'binlog_group_commit_sync_delay',
    -> 'binlog_group_commit_sync_no_delay_count', 'binlog_order_commits');
```

若已启用 Performance Schema 和对应文件 I/O instrumentation，并有查询权限，可在同一观察窗口起止各采样一次：

```sql
mysql> SELECT EVENT_NAME, COUNT_WRITE, SUM_TIMER_WRITE,
    ->        COUNT_MISC, SUM_TIMER_MISC
    -> FROM performance_schema.file_summary_by_event_name
    -> WHERE EVENT_NAME IN ('wait/io/file/sql/binlog',
    ->                      'wait/io/file/innodb/innodb_log_file');
```

这些是累计值，应比较同一实例、未重置统计期间的区间增量；等待时间以皮秒计。`COUNT_MISC` 包括 `SYNC`、打开、关闭等多种操作，**不能把它直接当成 fsync 次数，也不能用事务数除以它计算精确的平均组大小**。缺少记录或值为零也可能是采集未启用。字段含义见 [Performance Schema 文件 I/O 汇总表](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-file-summary-tables.html)。

定位提交慢还要同时看应用端 COMMIT 延迟、事务吞吐、存储同步延迟及锁等待。不能因为观察到 binlog 文件写入，就认定瓶颈一定在 Sync。

### 调优验证清单（待执行）

本文没有实测数据，不提供预设的 TPS 提升比例。验证宜在隔离测试实例进行：

1. 记录准确小版本、原始参数、存储条件、事务大小和并发数；先以“双 1”、delay 为 `0` 建立基线。
2. 保持负载与持久性配置相同，只小步改变等待参数；分别覆盖低并发与高并发，不把改变刷盘策略后的差异算作组提交收益。
3. 同窗口比较吞吐、COMMIT 的 P95/P99、超时率、文件 I/O 等待和锁等待；有副本时还要检查应用吞吐及延迟。
4. 若收益不足或尾延迟超标，恢复记录的原始参数，并用上面的 `SHOW GLOBAL VARIABLES` 核对。运行时修改与配置文件、持久化配置分开管理，避免重启后配置偏离。

生产调整须先明确延迟预算、完成审批并准备原值回退；这些全局参数会影响整个实例后续的相关提交，不只影响执行修改的会话。本文不建议直接在生产执行压测或故障注入。

## 常见问题与历史版本陷阱 <a href="#faq" id="faq"></a>

- **delay 为 `0` 就没有组提交吗？** 不是。它只关闭主动等待，已有的并发队列仍能形成提交组。
- **“双 1”等于每笔事务两次 fsync 吗？** 不是。Redo 与 binlog 都有持久化要求，但可以批量满足；不要按每笔固定次数估算实际 I/O。
- **组越大越好吗？** 不一定。多等一会儿会增加事务延迟，锁释放也可能更晚；应比较吞吐与尾延迟而不是只追组大小。
- **组提交就是组复制吗？** 不是。前者是日志提交优化；后者是多成员复制与协调机制，见[复制确认模型](../replication-ha/replication-confirmation-models.md)。
- **组提交能提高副本并行度吗？** 在 MySQL 8.0 的逻辑时钟依赖调度下，源端并发提交关系可能带来更多并行机会，但不能保证副本更快；仍取决于依赖、worker 和热点，见[并行复制](../replication-ha/parallel-applier.md)。

参考文章提到过旧版 delay 导致提交长时间等待的问题。官方将其记录为 **Bug #91055 / #28091735**：等待循环分段扣减时，取整后的间隔与剩余时间不匹配，可能导致剩余时间下溢回绕，表现为提交挂起。修复见 [MySQL 5.7.24 Release Notes](https://dev.mysql.com/doc/relnotes/mysql/5.7/en/news-5-7-24.html) 与 [MySQL 8.0.13 Release Notes](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-13.html)。

这是历史缺陷，不是当前版本要求参数“必须为 10 的倍数”的规则。旧环境要核对精确版本及厂商补丁，不能只靠参数取整规避；本文也没有复现该缺陷。

## 参考与整理范围 <a href="#references" id="references"></a>

- 指定参考：[《[图解MySQL]MySQL组提交(group commit)》](https://developer.cloud.tencent.com/article/1446669)。借鉴其从日志持久化讲到三阶段队列的思路，本文重新组织说明，未转载原文或图片；版本行为以官方资料为准。
- [MySQL 8.0.46 Binary Log 源码文档](https://dev.mysql.com/doc/dev/mysql-server/8.0.46/group__Binary__Log.html)：`ordered_commit()` 的阶段与 leader/follower 协作。
- [MySQL 8.0 Binlog 参数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html)：同步策略、等待参数及提交顺序。
- [MySQL 8.0 InnoDB 参数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-parameters.html#sysvar_innodb_flush_log_at_trx_commit)：redo 持久性边界。

继续阅读：[两阶段提交与崩溃恢复](two-phase-commit.md)、[Binlog 格式与事件](../log/binlog-events-and-group-commit.md)。
