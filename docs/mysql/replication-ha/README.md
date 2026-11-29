# 复制

日志传递、GTID、并行回放及复制确认模型。

## 概念目录

| 顺序 | 概念 | 内容 |
|------|------|------|
| 1 | [复制架构与日志传递](replication-progress.md) | MySQL 复制将源端 binlog 传给副本，再由副本执行。本文统一以 MySQL 8.0、InnoDB、ROW、GTID ON 为前提。 |
| 2 | [GTID、事务集合与自动定位](gtid-auto-position.md) | GTID 是全局事务标识，常以源 UUID 与序列号组合表达。GTID 自动定位让复制按缺失事务集合续传。 |
| 3 | [并行复制与提交依赖](parallel-applier.md) | 并行复制允许副本多个 worker 同时执行不同事务，但需要保留冲突与提交顺序要求。 |
| 4 | [异步、半同步与组复制](replication-confirmation-models.md) | 复制模式决定一笔事务确认成功前需要哪些节点达到什么进度。本文以 InnoDB、ROW、GTID ON 为前提。 |
