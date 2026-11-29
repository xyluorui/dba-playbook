# 多数派、成员视图与网络分区

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 高可用

多数派协议要求超过一半的有效成员共同推进决定，从而让不同多数集合必然相交。

## 多数交集 <a href="#quorum" id="quorum"></a>

在同一有效成员集合中，两个多数无法完全分离，交集可以承载协议要求的决定约束。

这是副本数量的关系，仍依赖具体协议如何记录、投票和恢复。

## 成员视图 <a href="#view" id="view"></a>

成员视图表示协议当前认可哪些节点及其角色。变更成员本身也需要有序处理，任意重置多个分区的成员资格会破坏原约束。

## 网络分区 <a href="#partition" id="partition"></a>

较小分区可能可连接但无权继续形成新的组决定，多数分区按协议继续服务。失联与数据损坏属于不同问题。

## 组复制边界 <a href="#replication" id="replication"></a>

MySQL Group Replication 将组通信、认证和成员管理结合。本文假设 InnoDB、ROW、GTID ON。

组内通过不等于每个成员均已应用，客户端读取还受成员应用进度与一致性配置影响。

## 官方参考 <a href="#references" id="references"></a>

* [Group Replication 的多数与网络分区](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-network-partitioning.html)
* [故障检测与成员响应](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-responses-failure.html)
