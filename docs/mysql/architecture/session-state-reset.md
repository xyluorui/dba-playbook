# 会话、连接池与事务状态

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

会话是连接上的执行上下文。连接池复用已建立的连接，因此会话状态可以跨越多次应用请求。

## 会话保存的内容 <a href="#state" id="state"></a>

会话状态包括当前库、字符集、SQL 模式、隔离级别、autocommit、用户变量、临时表和预处理语句。事务还可能持有行锁、MDL 与读视图。

全局变量一般影响后续会话取得的初值，已存在连接可以继续使用自己的会话值。

## 连接池的设计原理 <a href="#pooling" id="pooling"></a>

建连包含网络、认证和会话初始化。连接池把这部分开销分摊到多次请求，并限制同时向数据库发起工作的连接数。

一次应用请求结束只表示把连接还给池。若事务未结束，连接上仍可能保留未提交修改、锁和旧快照。

## 会话重置 <a href="#reset" id="reset"></a>

连接归还或借出时，需要按连接池的契约结束事务并恢复会话基线。协议级重置可以清理多种会话对象，具体行为由客户端驱动与服务端版本决定。

重置与重新连接不同，重新连接会创建新会话。语句中途断线时，应用还需确认事务结果是否已确定。

## 自动提交与事务边界 <a href="#transaction" id="transaction"></a>

autocommit 开启时，未处于显式事务的单条 InnoDB DML 可以独立提交。START TRANSACTION 开启多语句事务，COMMIT 或 ROLLBACK 结束它。

连接复用需要同时处理会话参数和事务生命周期。

## 官方参考 <a href="#references" id="references"></a>

* [C API 的 mysql\_reset\_connection 清理语义](https://docs.oracle.com/cd/E17952_01/c-api-8.0-en/mysql-reset-connection.html)
* [临时表作用域与同名遮蔽](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-temporary-table.html)
* [会导致隐式提交的语句](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/implicit-commit.html)
