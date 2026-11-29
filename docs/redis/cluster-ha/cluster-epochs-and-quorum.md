# Cluster Gossip、故障判定与配置纪元

> 适用 Redis 7.2.x · 原生 Cluster，拓扑示例用三个持槽主节点
>
> 草稿 · 更新 2026-11-28 · 标签 集群、复制、高可用

Cluster 同时维护连接探测、投票与槽归属。节点发现邻居失联、允许副本接管、客户端得知新路由分别属于三个阶段。复制数据仍由异步复制维护。

## Cluster Bus 传播节点视图 <a href="#gossip" id="gossip"></a>

Cluster 节点用独立的 Cluster Bus 持续通信。PING/PONG 等消息可携带发送方状态与其他节点的部分视图，通过 Gossip 让状态逐步扩散。每个节点有自己的本地视图。控制面消息能到达不代表客户端连接也可达。数据端口负责普通命令，Bus 端口负责节点间协议，排查时要分别确认链路。

## PFAIL 与 FAIL 的判定范围 <a href="#failure" id="failure"></a>

节点在超过 `cluster-node-timeout` 等条件后可将另一个节点标为 `PFAIL`，这是本地疑似故障。持槽主节点的有效故障报告达到多数要求时可升级为 FAIL，并传播判定。比如三个持槽主节点中，一个失联，剩余两个互通且都确认该状态时有多数。Redis 7.2 的参考配置将 `cluster-node-timeout` 设为 15,000 ms，现网应在实际节点用 redis-cli `CONFIG GET` `cluster-node-timeout` 核对。调低会更快发现故障，也可能把网络抖动和阻塞误判为故障。

## 副本如何取得接管权 <a href="#voting" id="voting"></a>

符合条件的故障分片副本申请投票，持槽主节点在同一选举纪元按规则授权。候选通常根据复制进度和排名错开申请，争取较新副本优先。获得多数后，获胜者提升为主并宣告原分片的 slots。缺少足够存活的持槽主节点或合格副本时，即使仍有部分节点能对外连接，也未必能完成这次接管。Sentinel 则由外部哨兵授权，详见 [Sentinel 的选举](sentinel-election.md)。

## currentEpoch 和 configEpoch 分别计什么 <a href="#epochs" id="epochs"></a>

currentEpoch 是节点看到的选举等协议活动的逻辑纪元。configEpoch 绑定某个主节点服务的槽配置版本。发生槽所有权冲突时，较高的配置纪元帮助节点收敛到新配置。客户端再根据 `MOVED` 或拓扑刷新更新路由。纪元的增加也不会让一个落后的副本突然拥有没复制到的写。用 redis-cli `CLUSTER NODES`、`CLUSTER INFO` 和 `INFO replication` 分别核对拓扑、集群状态和数据进度。

## 官方参考 <a href="#references" id="references"></a>

* [Redis Cluster 规范](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)
* [Redis 7.2.17 Cluster 实现](https://github.com/redis/redis/blob/7.2.17/src/cluster.c)
* [Redis 7.2.17 Cluster 配置](https://github.com/redis/redis/blob/7.2.17/redis.conf)
* [CLUSTER NODES](https://redis.io/docs/latest/commands/cluster-nodes/)

返回 [本章导读](replication-and-routing.md) · [知识地图](../overview.md)
