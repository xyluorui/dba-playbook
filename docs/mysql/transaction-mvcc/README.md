# 事务与 MVCC

ACID、隔离级别、读视图、版本可见性及事务提交。

## 概念目录

| 顺序 | 概念 | 内容 |
|------|------|------|
| 1 | [事务、ACID 与并发控制](transaction-read-views.md) | 事务是具有明确开始和结束边界的一组数据库操作。InnoDB 通过日志、锁、版本和约束共同实现事务语义。 |
| 2 | [隔离级别与并发异常](acid-and-isolation.md) | 隔离级别定义并发事务可观察到的数据以及访问需要的同步程度。InnoDB 结合 MVCC 和锁实现不同级别。 |
| 3 | [MVCC、Read View 与可见性算法](read-view-visibility.md) | MVCC 让一个逻辑记录保留可恢复的多个版本。Read View 记录一致性读的事务边界，使查询按同一套规则选择行版本。 |
| 4 | [Undo、版本链与 Purge](undo-purge-horizon.md) | Undo 记录撤销修改及还原历史版本所需的信息。Purge 在事务和读视图不再依赖相应历史后清理它。 |
| 5 | [自动提交、保存点与 XA](transaction-control-and-xa.md) | 事务控制定义修改何时成为最终结果。保存点在事务内部划定局部回滚位置，XA 让外部协调者决定多个资源分支的结果。 |
| 6 | [MySQL 两阶段提交：从 COMMIT 到崩溃恢复](two-phase-commit.md) | 跟踪一笔 InnoDB 写事务的提交路径，理解 binlog 如何裁决崩溃前已准备的事务。 |
| 7 | [MySQL 组提交：Flush、Sync 与 Commit](group-commit.md) | 理解三阶段队列如何共享日志同步，以及批量、提交延迟和持久性之间的边界。 |
