# 复制架构与日志传递

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 复制

MySQL 复制将源端 binlog 传给副本，再由副本执行。本文统一以 MySQL 8.0、InnoDB、ROW、GTID ON 为前提。

## 源端 <a href="#source" id="source"></a>

源端完成本地执行并生成 binlog，发送线程根据副本需要的位置输出有序事件流。

源端本地提交、传输完成和副本可见分别发生，异步复制不要求它们同时完成。

## 接收线程 <a href="#receiver" id="receiver"></a>

副本 receiver 接收事件并写入 relay log。接收位置描述日志已经到达哪里，与执行位置分开维护。

## 应用线程 <a href="#applier" id="applier"></a>

Applier 从 relay log 读取事务并执行，可由协调线程与多个 worker 按依赖并行处理。

执行完成、等待提交顺序和最终提交又是可区分状态。

## 位点与 GTID <a href="#positions" id="positions"></a>

文件名和字节偏移定位具体日志序列，GTID 标识逻辑事务。自动定位通过集合确定缺少哪些事务。

延迟秒数是简化指标，难以单独证明指定事务已执行或能被一个旧视图看见。

## 复制的边界 <a href="#failure" id="failure"></a>

异步链路可以落后，源端故障后的结果取决于新主已接收和应用的事务。复制还会传播误操作，独立备份提供另一种历史保留。

## 官方参考 <a href="#references" id="references"></a>

* [复制线程与并行应用](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-threads.html)
* [状态字段的含义、单位和局限](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/show-replica-status.html)
* [半同步提交、确认和超时退化](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-semisync.html)
* [复制并行度与版本差异](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-replica.html)
