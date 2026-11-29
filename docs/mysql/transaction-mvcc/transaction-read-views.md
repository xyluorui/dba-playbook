# 事务、ACID 与并发控制

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 事务

事务是具有明确开始和结束边界的一组数据库操作。InnoDB 通过日志、锁、版本和约束共同实现事务语义。

## ACID <a href="#acid" id="acid"></a>

原子性让事务修改整体提交或撤销，持久性保证已确认提交在相应故障范围内可恢复，隔离性约束并发事务的交错，一致性要求状态满足定义的约束和业务不变量。

数据库只能直接执行它拥有的约束，跨行和跨系统的业务规则还需要应用正确组织事务。

## 实现机制 <a href="#implementation" id="implementation"></a>

Undo 支持撤销和历史版本，redo 提供崩溃重做依据。锁协调有冲突的访问，MVCC 为一致性读选择可见版本。

这些机制相互配合，例如回滚本身也需要修改页，并由 redo 保护相应变化。

## 普通读与锁定读 <a href="#reads" id="reads"></a>

普通一致性读按 Read View 选择版本。FOR SHARE、FOR UPDATE 和写入路径读取并保护相应当前记录，锁定范围受索引和隔离级别影响。

同一事务读取自己的修改，可能同时观察到固定快照与自身更新的组合。

## 事务生命周期 <a href="#lifecycle" id="lifecycle"></a>

autocommit 控制未显式开启事务时的默认提交方式。显式事务通过 COMMIT 或 ROLLBACK 结束，部分错误只回滚语句。

事务越长，持锁时间和旧视图保留时间可能越长，影响并发和历史清理。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 多版本结构与 Purge](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-multi-versioning.html)
* [一致性读和自身写入的可见性](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-consistent-read.html)
* [四种隔离级别及锁定读](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-transaction-isolation-levels.html)
* [本地事务与 autocommit](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/commit.html)
