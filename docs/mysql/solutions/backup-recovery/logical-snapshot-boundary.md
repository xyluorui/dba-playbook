# 一致性快照与逻辑备份

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 备份恢复

一致性逻辑备份让多张事务表的读取基于同一逻辑时点，避免逐表读取时混入互不兼容的提交状态。

## 快照的含义 <a href="#snapshot" id="snapshot"></a>

InnoDB RR 一致性视图固定版本可见性。不同表在不同真实时间导出，也可读取同一快照所包含的提交集合。

## 覆盖范围 <a href="#coverage" id="coverage"></a>

保证依赖参与表支持一致性读。非事务表、并发 DDL 和导出对象定义各有额外边界。

## 日志配对 <a href="#coordinates" id="coordinates"></a>

为后续 PITR，需要将备份状态与正确的 binlog 或 GTID 位置关联，避免遗漏或重放已包含事务。

本文前提为 InnoDB、ROW、GTID ON。

## 保留成本 <a href="#cost" id="cost"></a>

长时间导出持有旧视图时可能延迟 purge，生成备份的读取也消耗缓存和 I/O。一致性定义与任务的资源成本是不同属性。

## 官方参考 <a href="#references" id="references"></a>

* [mysqldump 的 single-transaction 与 source-data 选项](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysqldump.html)
* [InnoDB 一致性非锁定读](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-consistent-read.html)
