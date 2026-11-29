# MySQL 概念知识地图

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

MySQL 知识按组件职责和概念依赖排列，先理解 Server 层的语句处理，再进入存储、事务、日志和分布式协作。

## 00 · MySQL 架构与连接 <a href="#chapter-0" id="chapter-0"></a>

Server、存储引擎与文件层的职责，以及连接和会话的生命周期。

* [MySQL 分层架构](architecture/mysql-layered-architecture.md)
* [连接器、认证与权限](architecture/connection-lifecycle.md)
* [会话、连接池与事务状态](architecture/session-state-reset.md)
* [存储引擎、数据字典与原子 DDL](architecture/engine-dictionary-boundaries.md)

## 01 · Server 层 <a href="#chapter-1" id="chapter-1"></a>

按解析、预处理、优化与执行展开 SQL 的处理阶段。

* [Server 层的组成与执行流程](sql-layer/sql-execution-and-explain.md)
* [解析器与语法树](sql-layer/parser.md)
* [预处理器与名称解析](sql-layer/preprocessor.md)
* [优化器与成本模型](sql-layer/optimizer.md)
* [执行器与迭代器模型](sql-layer/executor.md)
* [预处理语句与参数绑定](sql-layer/parsing-binding-cost.md)
* [统计信息、基数与选择率](sql-layer/histogram-selectivity.md)
* [执行计划与 EXPLAIN 字段](sql-layer/iterator-loops.md)

## 02 · InnoDB 架构 <a href="#chapter-2" id="chapter-2"></a>

内存、磁盘、后台线程及页的缓存、修改和恢复。

* [InnoDB 的内存、磁盘与后台线程](innodb/innodb-page-lifecycle.md)
* [Buffer Pool 与页面管理](innodb/buffer-pool-lru.md)
* [表空间、页结构与行格式](innodb/tablespaces-and-records.md)
* [脏页、LSN 与检查点](innodb/dirty-page-flushing.md)
* [Change Buffer、自适应哈希与 Doublewrite](innodb/buffering-and-doublewrite.md)

## 03 · 索引 <a href="#chapter-3" id="chapter-3"></a>

索引结构、联合键顺序、覆盖访问和特殊索引语义。

* [索引的作用、分类与设计原理](index/composite-index-design.md)
* [B+ Tree、聚簇索引与二级索引](index/btree-lookup.md)
* [联合索引与最左前缀](index/composite-range-bounds.md)
* [覆盖索引、ICP 与 MRR](index/index-filtering.md)
* [主键、唯一索引与特殊索引](index/index-semantics.md)

## 04 · 事务与 MVCC <a href="#chapter-4" id="chapter-4"></a>

ACID、隔离级别、读视图、版本可见性及事务控制。

* [事务、ACID 与并发控制](transaction-mvcc/transaction-read-views.md)
* [隔离级别与并发异常](transaction-mvcc/acid-and-isolation.md)
* [MVCC、Read View 与可见性算法](transaction-mvcc/read-view-visibility.md)
* [Undo、版本链与 Purge](transaction-mvcc/undo-purge-horizon.md)
* [自动提交、保存点与 XA](transaction-mvcc/transaction-control-and-xa.md)
* [MySQL 两阶段提交：从 COMMIT 到崩溃恢复](transaction-mvcc/two-phase-commit.md)

## 05 · 锁与并发 <a href="#chapter-5" id="chapter-5"></a>

锁模式、索引区间、死锁检测与等待。

* [锁的分类与并发控制](lock/innodb-lock-waits.md)
* [共享锁、排他锁、意向锁与自增锁](lock/lock-granularity-and-modes.md)
* [记录锁、间隙锁与 Next-Key Lock](lock/next-key-intervals.md)
* [死锁、锁等待与超时](lock/deadlock-wait-graph.md)

## 06 · 日志与崩溃恢复 <a href="#chapter-6" id="chapter-6"></a>

日志分工、WAL、Binlog、两阶段提交和恢复。

* [Redo、Undo、Binlog 与日志体系](log/transaction-log-recovery.md)
* [WAL、Redo Buffer 与刷盘](log/redo-write-ahead.md)
* [Binlog 格式、事件与组提交](log/binlog-events-and-group-commit.md)
* [内部两阶段提交与事务裁决](log/binlog-commit-decision.md)
* [InnoDB 崩溃恢复机制](log/innodb-crash-recovery.md)

## 07 · 复制 <a href="#chapter-7" id="chapter-7"></a>

日志传递、GTID、并行回放及复制确认模型。

* [复制架构与日志传递](replication-ha/replication-progress.md)
* [GTID、事务集合与自动定位](replication-ha/gtid-auto-position.md)
* [并行复制与提交依赖](replication-ha/parallel-applier.md)
* [异步、半同步与组复制](replication-ha/replication-confirmation-models.md)

## 08 · 查询处理 <a href="#chapter-8" id="chapter-8"></a>

查询成本、排序、聚合、物化和分页。

* [查询执行的成本与优化原理](query-optimization/query-diagnosis.md)
* [排序、Filesort 与归并](query-optimization/filesort-runs.md)
* [聚合、去重、物化与临时表](query-optimization/materialization-and-pruning.md)
* [分页、LIMIT 与有序访问](query-optimization/cursor-pagination.md)

## 09 · 数据类型与表设计 <a href="#chapter-9" id="chapter-9"></a>

数值、字符、时间、NULL 及关系约束。

* [数据类型、键与关系设计](schema-design/schema-decisions.md)
* [字符集、排序规则与字符串比较](schema-design/collation-equality.md)
* [DECIMAL、浮点与精确计算](schema-design/decimal-rounding.md)
* [NULL、时间类型、JSON 与约束](schema-design/null-time-and-constraints.md)

## 10 · 管理与恢复 <a href="#chapter-10" id="chapter-10"></a>

身份权限、参数作用域、备份、PITR 与 DDL。

* [账号、权限、监控与实例管理](ops/instance-baseline.md)
* [系统变量、作用域与持久化](ops/system-variable-scopes.md)
* [逻辑备份、物理备份与恢复目标](ops/backup-and-recovery-model.md)
* [PITR、日志位置与事务边界](ops/binlog-replay-boundary.md)
* [MDL、在线 DDL 与变更算法](ops/ddl-metadata-lock.md)

## 11 · 查询算法 <a href="#chapter-11" id="chapter-11"></a>

连接、存在性判断和中间状态的算法原理。

* [查询算法的分类与执行语义](algorithms/algorithm-field-guide.md)
* [Nested Loop 与 BKA](algorithms/nested-loop-and-bka.md)
* [Hash Join 的构建与探测](algorithms/hash-join-build-probe.md)
* [半连接、反连接与 FirstMatch](algorithms/semijoin-firstmatch.md)

## 分布式与管理概念 <a href="#chapter-12" id="chapter-12"></a>

高可用、路由、恢复、观测及迁移涉及的基础概念。

* [分布式与管理概念总览](solutions/overview.md)
* [故障转移与多数派](solutions/high-availability/README.md)
* [路由、分片与读一致性](solutions/scaling-routing/README.md)
* [恢复链与一致性快照](solutions/backup-recovery/README.md)
* [指标与语句统计](solutions/observability/README.md)
* [迁移与校验](solutions/migration-governance/README.md)

## 官方参考 <a href="#references" id="references"></a>

* [SQL 语句](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sql-statements.html)
* [InnoDB 存储引擎](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-storage-engine.html)
* [复制](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication.html)
