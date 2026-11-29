# WAL、Redo Buffer 与刷盘

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 持久化

WAL 允许提交先依赖持久化日志，随后批量写回脏页，减少每次事务直接写随机数据页的要求。

## Redo 的进度 <a href="#path" id="path"></a>

页修改生成 redo 并进入 Log Buffer，日志写入文件后可能仍在操作系统缓存，只有同步到可靠存储边界才满足相应持久性要求。

写入进度、持久化进度、数据页进度与检查点进度各不相同。

## 提交刷盘策略 <a href="#policy" id="policy"></a>

MySQL 8.0 的 innodb\_flush\_log\_at\_trx\_commit 默认 1，提交时写出并同步 redo。值 2 在提交时写出，周期性同步。值 0 主要按周期写出和同步。

周期受调度与 I/O 影响，较弱策略可能丢失已返回成功的近期事务。SHOW VARIABLES LIKE 'innodb\_flush\_log\_at\_trx\_commit' 可核对运行值。

## 日志容量与复用 <a href="#checkpoint" id="checkpoint"></a>

Redo 循环空间不能越过仍需保留的恢复起点。脏页刷回帮助检查点前进，空间压力可能让前台等待。

8.0.30 起可用 innodb\_redo\_log\_capacity 管理总容量，旧版使用日志文件数量与大小组合。

## 持久性边界 <a href="#durability" id="durability"></a>

日志缓冲减小生成与写出之间的耦合，组提交可分摊同步 I/O。最终保证还依赖操作系统与设备是否正确兑现同步。

Server binlog 的 sync\_binlog 与 redo 策略共同影响两类日志可恢复位置。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 日志缓冲及大事务](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-redo-log-buffer.html)
* [InnoDB redo log 和恢复位置](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-redo-log.html)
* [提交刷盘取值、间隔及故障语义](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-parameters.html#sysvar_innodb_flush_log_at_trx_commit)
* [引擎监控的 LOG 部分](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-standard-monitor.html)
