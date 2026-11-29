# 集群与高可用

主从、哨兵、Cluster。

## 索引

| 文档 | 说明 | 更新时间 |
|------|------|----------|
| [从复制进度理解 Sentinel 切主与 Cluster 路由](replication-and-routing.md) | 区分复制进度、选举资格和槽路由，诊断副本读旧与重定向。 | 2026-11-25 |
| [PSYNC 怎样判定能否部分重同步](psync-backlog.md) | 用复制历史和偏移区间推导续传边界，再估算积压缓冲覆盖时长。 | 2026-11-25 |
| [Sentinel 如何从下线判断走到选举与提升](sentinel-election.md) | 用五个哨兵的网络分区推演仲裁、授权和候选副本排序。 | 2026-11-25 |
| [迁槽期间 MOVED、ASK 与 TRYAGAIN 怎样产生](slot-redirection.md) | 按迁移中 key 在两端的位置，跟踪单键和多键请求的路由。 | 2026-11-25 |
| [全量同步、无盘复制与增量追平](full-replication-sync.md) | 按基线、发送、接收与增量追平拆解全量同步。 | 2026-11-28 |
| [Cluster Gossip、故障判定与配置纪元](cluster-epochs-and-quorum.md) | 理解节点视图、故障多数派、候选授权和槽配置纪元。 | 2026-11-28 |

> 写作规范见仓库根目录 `AGENTS.md` 与 `CONTRIBUTING.md`。
