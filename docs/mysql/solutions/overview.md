# 分布式与管理概念总览

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 架构

多节点数据库同时涉及事务历史、节点角色、访问入口与恢复材料。扩展和故障处理能力依赖这些部分的协作。

## 高可用 <a href="#availability" id="availability"></a>

复制提供冗余，故障检测判断失联，选举决定新写入者，隔离约束旧写入者，路由帮助客户端找到当前角色。

这些步骤分别影响可用性与一致性，多副本数量本身不能替代仲裁和隔离。

## 扩展 <a href="#scaling" id="scaling"></a>

读副本扩展读取，分片把数据和写入分散到多个所有者。跨分片查询、事务与全局约束需要额外协调。

## 历史与恢复 <a href="#recovery" id="recovery"></a>

复制持续更新副本，备份独立保留历史，binlog 将备份向后推进。RPO 描述可接受丢失，RTO 描述恢复时长。

## 观测与变更 <a href="#management" id="management"></a>

监控用计数、状态和事件表达系统运行，迁移需要协调全量快照、增量复制与最终写入归属。

先明确逻辑时点和唯一写入者，才能解释校验及回退的正确性。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB Cluster](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysql-innodb-cluster-introduction.html)
* [MySQL 8.0 Group Replication 的实例要求](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-requirements.html)
