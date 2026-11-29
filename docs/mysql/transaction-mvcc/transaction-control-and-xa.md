# 自动提交、保存点与 XA

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 事务

事务控制定义修改何时成为最终结果。保存点在事务内部划定局部回滚位置，XA 让外部协调者决定多个资源分支的结果。

## 自动提交 <a href="#autocommit" id="autocommit"></a>

MySQL 8.0 的 autocommit 默认 ON。START TRANSACTION 可开启多语句事务，结束后恢复原默认模式。

从 autocommit=0 改为 1 会提交当前事务，大多数 DDL 也有隐式提交语义。

## 保存点 <a href="#savepoints" id="savepoints"></a>

SAVEPOINT 记录事务内位置，ROLLBACK TO 撤销该点之后的工作但继续事务，RELEASE 删除标记。

局部回滚通常不会释放保存点之后为已有记录取得的全部行锁，新插入记录被撤销时有相应区别。

## 语句与事务回滚 <a href="#errors" id="errors"></a>

重复键等常见错误通常只回滚当前语句。死锁受害事务整笔回滚，默认锁超时通常回滚失败语句。

最终事务结果由实际提交或回滚边界决定，应用需要检查错误并结束事务。

## XA 状态 <a href="#xa" id="xa"></a>

外部协调者以 XID 标识分支，依次 START、END、PREPARE，再统一决定 COMMIT 或 ROLLBACK。PREPARED 分支在最终裁决前保留资源。

8.0.29 起默认支持 prepare 后脱离原会话的 XA 分支。外部 XA 与 InnoDB/binlog 内部两阶段提交的参与者范围不同。

## 官方参考 <a href="#references" id="references"></a>

* [事务控制](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/commit.html)
* [保存点语句与锁的处理](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/savepoint.html)
* [隐式提交语句](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/implicit-commit.html)
* [XA 事务状态](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/xa-states.html)
