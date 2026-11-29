# 从复制进度理解 Sentinel 切主与 Cluster 路由

> 适用 Redis Open Source 7.2.x。分别讨论主从复制、Sentinel 和原生 Cluster；代理或托管服务的发现接口需以服务说明为准。
>
> 草稿 · 更新 2026-11-25 · 标签 高可用、复制、集群

“有副本”能否回答主节点失联后谁来接写？还缺两个条件：有人有权提升副本，并且客户端能找到新主。若数据分片，还要知道目标 key 属于哪个槽。

## 按知识点继续阅读 <a href="#topic-readings" id="topic-readings"></a>

* [全量同步、无盘复制与增量追平](full-replication-sync.md)。按基线、发送、接收与增量追平拆解全量同步。
* [Cluster Gossip、故障判定与配置纪元](cluster-epochs-and-quorum.md)。理解节点视图、故障多数派、候选授权和槽配置纪元。
* [PSYNC 怎样判定能否部分重同步](psync-backlog.md)：用复制历史和偏移区间推导续传边界，再估算积压缓冲覆盖时长。
* [Sentinel 如何从下线判断走到选举与提升](sentinel-election.md)：用五个哨兵的网络分区推演仲裁、授权和候选副本排序。
* [迁槽期间 MOVED、ASK 与 TRYAGAIN 怎样产生](slot-redirection.md)：按迁移中 key 在两端的位置，跟踪单键和多键请求的路由。

## 一份写入怎样到达副本 <a href="#copy" id="copy"></a>

主节点修改数据后沿复制流发送变更，普通写入确认无需等待副本追上。副本断开再连接时，会带上已知复制历史的标识与偏移量请求同步。如果主节点仍能识别该历史，且复制积压缓冲区保留了缺失字节，就能部分重同步。否则要全量同步基线数据，再补同步期间产生的写入。频繁全量同步会额外消耗内存、网络与恢复时间。

在同一复制历史下，比较主节点 `master_repl_offset` 与目标副本已处理的偏移，差值的单位是字节。差值在连续采样间扩大，说明该时段副本处理速度落后于写入速度。链路在线且字节差一度为零，也只能说明采样时刻追平，下一笔写入仍可能暂时读不到。

`WAIT` 可让发起写入的同一个连接等待指定数量的副本确认之前写入的复制位置；应用应检查返回的实际副本数。达到数量也无法保证下一次故障一定提升这些副本，且复制确认本身不代表副本磁盘已持久化。

## Sentinel 怎样决定可以切主 <a href="#sentinel" id="sentinel"></a>

1. 单个 Sentinel 观察到主节点超过配置窗口无有效响应，标记主观下线。达到该主节点配置的 quorum 个 Sentinel 同意后，才建立客观下线判断。
2. 发起切换还需获得 Sentinel 多数授权，若 quorum 更高则也要达到它。假设有五个 Sentinel、quorum 为二，两个能达成故障判断，至少三个授权才可执行自动切换。
3. 负责切换的 Sentinel 选择合格副本并提升，重配其他副本。客户端通过 Sentinel 按服务名重新发现主节点，重连后重新确认角色。应用仍需处理故障窗口内的超时与重试重复。

Sentinel 监控整个复制组，不把一个数据集拆到多个主节点。多个 Sentinel 若共用一个故障域，一次网络或宿主机故障就可能使多数授权无法取得。

## Cluster 增加了槽路由与分片级选举 <a href="#cluster" id="cluster"></a>

原生 Cluster 将全部 key 空间划分为 16,384 个槽，主节点各自负责部分槽，每个分片可有自己的副本。客户端缓存槽到节点的映射，按 key 计算位置后直连。在主节点失效时，合格副本还需获得负责槽的主节点多数授权才能接管；单一分片只有主节点而没有可用副本时，不能从别的分片拼出它的数据。

| 客户端信号 | 它回答什么 | 应用端应如何理解 |
| --- | --- | --- |
| MOVED | 当前节点认为槽归另一个节点 | 重定向并刷新槽映射。重复出现时核对客户端能否直连所有节点公布的地址。 |
| ASK | 迁槽过程中的临时去向 | 当前请求在目标连接先发 ASKING 后重试，保留原来的长期映射。 |
| CROSSSLOT | 同一原生命令里的多个 key 属于不同槽 | 确实需要一起操作的 key 可用同一非空 hash tag。把所有用户用同一 tag 会把流量集中到一个分片。 |

## 从控制端和数据端各取一份证据 <a href="#locate" id="locate"></a>

以下端口是本机独立测试拓扑的示例。若只有一种拓扑，只执行对应小节。主从示例 6379 为主、6380 为其副本。

```bash
redis-cli -p 6379 INFO replication
redis-cli -p 6380 INFO replication
```

在副本看 `master_link_status` 和 `master_sync_in_progress`，再把 `slave_repl_offset` 与主节点同时段的偏移对照。若有拓扑变动先核对复制历史。以下两行连 Sentinel 端口，示例组名为 demo-master。

```bash
redis-cli -p 26379 SENTINEL get-master-addr-by-name demo-master
redis-cli -p 26379 SENTINEL ckquorum demo-master
```

前者给出该 Sentinel 认为的主地址，后者检查当前可用 Sentinel 能否满足 quorum 与授权门槛。确认应用能连接被发现的数据节点。以下命令则连接 Cluster 数据节点，示例端口 7000。

```bash
redis-cli -p 7000 CLUSTER INFO
redis-cli -p 7000 CLUSTER SHARDS
redis-cli -p 7000 CLUSTER KEYSLOT 'demo:{42}:meta'
redis-cli -p 7000 CLUSTER KEYSLOT 'demo:{42}:items'
```

两条 KEYSLOT 使用相同 tag，应该得到同一槽。再从 SHARDS 查包含该槽的范围，并检查其中的主节点及副本。若问题是副本读旧，先核对复制进度；若是连错节点或频繁重定向，先查发现与路由。即使客户端能读另一个健康分片，也仍需单独验证故障分片。

**个人实验验证。** 在 Redis 7.2.17 本机隔离主从中验证了副本连接与数据传播；用一个测试 Sentinel 验证发现主地址和 CKQUORUM 查询，用一个启用 Cluster 的测试节点验证两个示例 key 同槽。选举与多节点故障判断依据官方协议说明。

## 官方参考 <a href="#references" id="references"></a>

* [复制与部分重同步](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/)
* [WAIT 的连接作用域和保证](https://redis.io/docs/latest/commands/wait/)
* [Sentinel 故障判断与授权](https://redis.io/docs/latest/operate/oss_and_stack/management/sentinel/)
* [Cluster 槽路由、重定向与选举规范](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)
* [CLUSTER SHARDS 的拓扑信息](https://redis.io/docs/latest/commands/cluster-shards/)
