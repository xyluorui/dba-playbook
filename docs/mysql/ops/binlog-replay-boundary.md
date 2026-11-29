# PITR、日志位置与事务边界

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 备份恢复

时间点恢复从一致备份出发，应用之后的 binlog，在目标事务边界停止。本文以 InnoDB、ROW、GTID ON 为前提。

## 文件位置 <a href="#coordinates" id="coordinates"></a>

事件起始位置定位该事件，end\_log\_pos 描述其后继边界。轮换后的文件名和偏移属于新的日志文件。

位置不能脱离具体文件序列比较。

## 原子回放 <a href="#transactions" id="transactions"></a>

一笔事务可以跨多种事件，恢复应使用完整事务边界。任意截断行事件可能得到无法提交的事务片段。

GTID 标识事务集合，便于判断快照已包含及仍需应用的历史。

## 时间与逻辑边界 <a href="#timestamps" id="timestamps"></a>

时间过滤帮助缩小日志范围，但事件时间、长事务和时区会影响解释。最终需要以实际提交边界表达目标状态。

## 恢复链 <a href="#recovery" id="recovery"></a>

先加载基础备份，再从配对位置顺序重放。应用到指定错误事务之前停止，并验证目标数据与已执行历史。

## 官方参考 <a href="#references" id="references"></a>

* [用事件位置进行时间点恢复](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/point-in-time-recovery-positions.html)
* [mysqlbinlog 的位置、行事件与输出选项](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysqlbinlog.html)
