# 故障检测、选主、隔离与切换

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 高可用

故障转移将写入职责从旧主转给新主。其正确性需要同时处理角色、历史与客户端访问。

## 故障检测 <a href="#detection" id="detection"></a>

超时说明一段链路没有及时响应，可能来自进程停止、网络分区或长暂停。检测系统通常只能得到可达性证据。

## 新主选择 <a href="#election" id="election"></a>

候选应满足相应复制历史和协议条件，选择最新可用节点可以缩小损失，但异步复制可能仍缺少旧主确认的事务。

本章按 InnoDB、ROW、GTID ON 讨论事务历史。

## 写入隔离 <a href="#fencing" id="fencing"></a>

网络分区时旧主可能仍服务部分客户端。仲裁和 fencing 约束可写资格，防止多个独立写入者产生无法直接合并的历史。

## 客户端收敛 <a href="#routing" id="routing"></a>

入口更新、连接池重连和事务重试帮助客户端收敛到新主。已发送但结果未知的事务需要按业务标识确认。

## 故障后的保证 <a href="#consistency" id="consistency"></a>

数据损失边界由候选拥有的历史与持久性决定，可用性由检测、授权、提升和重新接入共同决定。

## 官方参考 <a href="#references" id="references"></a>

* [多数派与可容忍故障数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-fault-tolerance.html)
* [网络分区与丢失多数派](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-network-partitioning.html)
* [单主选举行为](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-single-primary-mode.html)
* [组复制切换期间的一致性](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-configuring-consistency-guarantees.html)
