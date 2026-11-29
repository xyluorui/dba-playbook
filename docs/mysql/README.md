# MySQL

按组件职责与概念依赖组织的 MySQL 知识。适用 MySQL 8.0.x，以 InnoDB 为默认引擎。

[知识地图](overview.md)

## 章节目录

| 章节 | 内容 |
|------|------|
| [00 · MySQL 架构与连接](architecture/README.md) | Server、存储引擎与文件层的职责，以及连接和会话的生命周期。 |
| [01 · Server 层](sql-layer/README.md) | 按解析、预处理、优化与执行展开 SQL 的处理阶段。 |
| [02 · InnoDB 架构](innodb/README.md) | 内存、磁盘、后台线程及页的缓存、修改和恢复。 |
| [03 · 索引](index/README.md) | 索引结构、联合键顺序、覆盖访问和特殊索引语义。 |
| [04 · 事务与 MVCC](transaction-mvcc/README.md) | ACID、隔离级别、读视图、版本可见性及事务控制。 |
| [05 · 锁与并发](lock/README.md) | 锁模式、索引区间、死锁检测与等待。 |
| [06 · 日志与崩溃恢复](log/README.md) | 日志分工、WAL、Binlog、两阶段提交和恢复。 |
| [07 · 复制](replication-ha/README.md) | 日志传递、GTID、并行回放及复制确认模型。 |
| [08 · 查询处理](query-optimization/README.md) | 查询成本、排序、聚合、物化和分页。 |
| [09 · 数据类型与表设计](schema-design/README.md) | 数值、字符、时间、NULL 及关系约束。 |
| [10 · 管理与恢复](ops/README.md) | 身份权限、参数作用域、备份、PITR 与 DDL。 |
| [11 · 查询算法](algorithms/README.md) | 连接、存在性判断和中间状态的算法原理。 |
| [分布式与管理概念](solutions/README.md) | 高可用、路由、恢复、观测及迁移涉及的基础概念。 |
