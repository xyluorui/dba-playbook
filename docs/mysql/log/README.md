# 日志与崩溃恢复

日志分工、WAL、Binlog、两阶段提交和恢复。

## 概念目录

| 顺序 | 概念 | 内容 |
|------|------|------|
| 1 | [Redo、Undo、Binlog 与日志体系](transaction-log-recovery.md) | 日志将内存中的修改与可恢复、可复制的历史连接起来。InnoDB 和 Server 维护不同日志，分别服务于页恢复、事务撤销和外部重放。 |
| 2 | [WAL、Redo Buffer 与刷盘](redo-write-ahead.md) | WAL 允许提交先依赖持久化日志，随后批量写回脏页，减少每次事务直接写随机数据页的要求。 |
| 3 | [Binlog 格式、事件与组提交](binlog-events-and-group-commit.md) | Binlog 将 Server 执行的变更组织成有序事件和事务边界，用于副本重放及时间点恢复。 |
| 4 | [内部两阶段提交与事务裁决](binlog-commit-decision.md) | 内部两阶段提交协调 InnoDB 与 binlog，使数据库内的可恢复结果和外部事件历史遵守同一事务决定。 |
| 5 | [InnoDB 崩溃恢复机制](innodb-crash-recovery.md) | 崩溃恢复利用持久化页、redo 和 undo 重建一致的引擎状态，再完成事务提交或撤销。 |
