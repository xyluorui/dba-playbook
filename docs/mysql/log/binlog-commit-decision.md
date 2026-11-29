# 内部两阶段提交与事务裁决 <a href="#concept-two-phase-commit" id="concept-two-phase-commit"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 事务

相关术语：2PC、两阶段提交、MySQL 二阶段提交、prepare、xid、group commit、双1

内部两阶段提交协调 InnoDB 与 binlog，使数据库内的可恢复结果和外部事件历史遵守同一事务决定。

如果想从一笔写事务出发，参见 [MySQL 两阶段提交：从 COMMIT 到崩溃恢复](../transaction-mvcc/two-phase-commit.md)。

## 协调的原因 <a href="#necessity" id="necessity"></a>

只完成引擎提交就崩溃，可能使数据已存在而 binlog 缺失。只写 binlog 却未保留可完成的引擎状态，又可能使副本拥有源端没有的事务。

协议把引擎置于能够按外部决定提交或撤销的准备状态。

## 正常提交 <a href="#stages" id="stages"></a>

InnoDB 先 prepare 并留下可恢复状态。Server 把事务写入 binlog，按配置满足同步要求，然后完成引擎 commit。

实现可以在多个事务之间使用组提交分摊 I/O，顺序仍要满足日志与引擎的协调约束。

## 崩溃裁决 <a href="#recovery" id="recovery"></a>

对内部 prepared 事务，恢复时检查是否存在有效完整的 binlog 提交记录。有记录则完成提交，无记录则回滚。

仍活跃且没有进入相应准备状态的事务走撤销路径。外部 XA 的裁决来源是其协调者的持久决定。

## 客户端结果未知 <a href="#uncertainty" id="uncertainty"></a>

客户端断开可能发生在最终提交之后、收到回复之前。因此网络错误不能独自证明事务已撤销，幂等业务标识用于确认与重试。

## 配置前提 <a href="#settings" id="settings"></a>

本章按 InnoDB、启用 binlog、ROW、GTID ON 解释。实际持久性由 redo 与 binlog 刷盘策略及存储同步共同决定。

```mermaid
flowchart TB
  accTitle: Binlog 两阶段提交与组提交
  accDescr: 对已准备事务，崩溃后是否有可恢复的完整提交记录决定引擎的处理。
  A["InnoDB prepare"] --> B["Server 写 binlog 提交记录"]
  B --> C["正常路径完成引擎 commit"]
  A -.中途崩溃.-> D{"恢复时有完整提交记录？"}
  B -.中途崩溃.-> D
  D -->|有| E["提交 prepared 事务"]
  D -->|没有| F["回滚 prepared 事务"]
```

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0 binlog 的同步、崩溃恢复与 prepared XID](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/binary-log.html)
* [binlog 同步参数与提交组](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html)
* [InnoDB 提交刷盘参数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-parameters.html#sysvar_innodb_flush_log_at_trx_commit)
