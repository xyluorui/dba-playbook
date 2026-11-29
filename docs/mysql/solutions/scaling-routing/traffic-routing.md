# 读写分离、路由与分片

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 架构

读写分离把允许副本读取的请求送往副本，分片让不同数据范围拥有不同写入节点，两者解决不同层次的容量问题。

## 路由层 <a href="#routing" id="routing"></a>

路由按当前角色、请求属性或分片键选择目标。连接池可能保留旧角色连接，因此角色变化和连接生命周期需要协同。

## 读写分离 <a href="#read-write" id="read-write"></a>

副本可分摊读取，但异步接收与应用会产生旧值。事务内读写、锁定读和写后读应保持所需的一致性。

本章复制前提为 InnoDB、ROW、GTID ON。

## 分片 <a href="#shard" id="shard"></a>

分片键决定数据归属，范围、哈希或业务目录映射影响均衡性和范围查询。热点键可能将负载仍集中到一个分片。

## 跨分片 <a href="#coordination" id="coordination"></a>

跨分片连接、分页、唯一约束与事务需要额外聚合或协调。分片后本地索引只对其所属数据范围提供访问能力。

## 官方参考 <a href="#references" id="references"></a>

* [复制如何承担横向读扩展](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-solutions-scaleout.html)
* [等待 GTID 与返回值](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/gtid-functions.html)
* [GTID 集合与复制定位](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-gtids.html)
* [客户端如何跟踪自己刚提交的 GTID](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/session-state-tracking.html)
