# GTID、事务集合与自动定位

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 复制

GTID 是全局事务标识，常以源 UUID 与序列号组合表达。GTID 自动定位让复制按缺失事务集合续传。

## 事务身份 <a href="#identity" id="identity"></a>

同一逻辑事务经过复制仍保留其 GTID，使不同实例能比较哪些事务已执行。

GTID 集合可压缩为多个 UUID 下的区间，表示一段事务历史。

## 执行与清除集合 <a href="#sets" id="sets"></a>

gtid\_executed 记录已执行历史，gtid\_purged 表示其对应 binlog 已不在当前可供输出的日志中的部分。

副本还可能已经接收但未执行事务，需要和已提交历史分开理解。

## 自动定位 <a href="#auto-position" id="auto-position"></a>

副本提供已有历史，源端找出需发送的事务。如果缺失事务对应日志已被清除，无法仅靠该源继续补齐，需要其他恢复材料。

## 分叉事务 <a href="#errant" id="errant"></a>

副本本地生成、但不属于预期复制历史的事务可能成为 errant transaction。仅比较两个偏移大小无法表达这种集合差异。

## 前提 <a href="#premises" id="premises"></a>

本章使用 ROW、GTID ON。GTID 支持识别历史，无法把异步复制自动变成强一致，也不会刷新已建立的 RR 快照。

## 官方参考 <a href="#references" id="references"></a>

* [GTID 自动定位握手与找回已清理事务](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-gtids-auto-positioning.html)
* [GTID 集合函数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/gtid-functions.html)
