# 并行复制与提交依赖

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 复制

并行复制允许副本多个 worker 同时执行不同事务，但需要保留冲突与提交顺序要求。

## 协调与执行 <a href="#scheduling" id="scheduling"></a>

Receiver 持续接收，coordinator 按依赖派发，worker 执行各自事务。接收能力和应用能力可分别成为瓶颈。

## 依赖来源 <a href="#dependencies" id="dependencies"></a>

LOGICAL\_CLOCK 根据源端记录的逻辑依赖安排并行，组提交可以暴露部分并发关系。WRITESET 跟踪冲突键来描述更细的依赖条件。

相关配置和支持方式随小版本及后续大版本变化，本文限定 8.0 的 ROW、GTID ON 复制。

## 执行与提交 <a href="#commit-order" id="commit-order"></a>

一个 worker 执行完仍可能等待更早事务提交。维持提交顺序有助于让副本观察到符合约定的事务前缀。

因此空闲 worker、正在执行 worker 和等待提交 worker 表示不同状态。

## 并行上限 <a href="#limits" id="limits"></a>

冲突热点、长事务、DDL 以及日志中的依赖关系会限制可并行程度。增加 worker 数不一定缩短关键路径。

## 官方参考 <a href="#references" id="references"></a>

* [接收线程、协调线程与工作线程](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-threads.html)
* [副本并行与提交顺序参数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-replica.html)
* [源端 binlog 事务依赖跟踪](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html)
