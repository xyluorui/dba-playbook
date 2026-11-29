# Redo、Undo、Binlog 与日志体系 <a href="#concept-wal" id="concept-wal"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 持久化

相关术语：三大日志、预写日志、write ahead logging、LSN、检查点、Doublewrite、WAL

日志将内存中的修改与可恢复、可复制的历史连接起来。InnoDB 和 Server 维护不同日志，分别服务于页恢复、事务撤销和外部重放。

## Redo Log <a href="#redo" id="redo"></a>

Redo 是 InnoDB 对页修改的重做记录，包含恢复修改所需的对象、位置和变化信息。

它采用有容量边界的循环空间，检查点推进后旧段可以复用。WAL 要求写页之前先保证相应日志可恢复。

## Undo Log <a href="#undo" id="undo"></a>

Undo 描述怎样撤销事务修改，以及一致性读怎样还原旧版本。事务提交后，更新 undo 可能继续为旧视图保留。

## Binary Log <a href="#binlog" id="binlog"></a>

Binlog 属于 Server，记录可供复制与 PITR 使用的事务事件。ROW 记录行变化，DDL 仍采用语句类事件。

文件按序追加和轮换，保留周期由复制、恢复与归档需求决定。

## 其他日志 <a href="#other" id="other"></a>

Relay Log 是副本收到的上游事件流。错误日志记录启动、故障等信息，慢日志记录满足条件的执行语句，通用日志记录连接和收到的命令。

这些日志各自的触发条件与用途不同，不能从一个日志已写入推导另一个阶段已完成。

## 提交协调 <a href="#coordination" id="coordination"></a>

InnoDB 与 binlog 采用内部提交协调，使可恢复事务状态与对外提交记录一致。数据页实际写回可以晚于提交。

```mermaid
flowchart TB
  accTitle: Redo、Undo、Binlog 与 WAL
  accDescr: 按用途区分三类日志，再用 WAL 约束 redo 与数据页的写出次序。
  A["一条 UPDATE"] --> B["undo：撤销与历史版本"]
  A --> C["redo：重做页修改"]
  A --> D["binlog：复制与 PITR"]
  C --> E["日志先持久化"]
  E --> F["对应脏页才可写回"]
```

## 官方参考 <a href="#references" id="references"></a>

* [redo 文件、容量和状态量](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-redo-log.html)
* [InnoDB 崩溃恢复的各阶段](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-recovery.html)
* [binlog 与 prepared 事务决议](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/binary-log.html)
* [sync\_binlog 与提交组](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html)
