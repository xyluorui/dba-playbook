# Redis 故障切换：从客户端中断到写入核对

> 适用：Redis Open Source 7.2.x，主从 + Sentinel、原生 Cluster。以下为方案设计与演练判据。
>
> 草稿 · 更新 2026-11-25 · 标签 高可用、复制、集群

一次写入已经返回成功，主节点随即掉电。用户关心两件事：多久可以再次写入，刚才那次修改还在不在。前者用恢复时间目标（RTO）约束，后者用恢复点目标（RPO）约束。评审 Sentinel 或 Cluster 前，先把这两个目标分别写下来。

## 从数据用途选择拓扑 <a href="#sec-1" id="sec-1"></a>

| 业务约束 | 可评估的部署 | 故障时要付出的代价 |
| --- | --- | --- |
| 数据可从上游重建，停顿可接受 | 单机加重建流程 | 启动只解决进程可用。冷缓存回源时要限制上游流量。 |
| 数据集和写入量均能由一台主节点承担，需要自动切主 | 一个复制组加 Sentinel，客户端支持主节点发现 | 副本异步接收变更，新主可能缺少已确认的写入。 |
| 写负载或容量需要跨节点分布 | Redis Cluster，各主分片配置跨故障域副本 | 读写受槽可用性、节点多数和客户端路由约束。每个分片都要单独检查。 |

例如，商品详情缓存可以从源库重建，可把验收重点放在切换期间的源库负载。若 Redis 保存唯一的任务状态，还要说明丢失或重复执行如何被发现、谁负责重放；这会直接改变方案是否可接受。

## 用一次网络分区解释 Sentinel 的两个门槛 <a href="#sec-2" id="sec-2"></a>

设三个 Sentinel 各在独立故障域，监控同一组主从，教学配置的 quorum 为 2。一个 Sentinel 无法联系主节点，会先形成自己的主观下线判断。至少两个 Sentinel 同意，才能形成客观下线判断。接下来还要选出负责故障转移的 Sentinel，并得到多数授权。仅剩一个 Sentinel 可通信时，两步都走不通；若候选副本也失联，即使有票也无法完成提升。

把进程数换成物理故障域再算一次。三个 Sentinel 中有两个在同一台机器上，该机器掉电就会同时丢两票。在另一个方向上，旧主可能仍能服务局部客户端一段时间。这些客户端确认过的写入可能在旧主重新跟随新主时丢失。客户端应通过 Sentinel 重新发现主节点，并为有副作用的重试设计业务去重。

## 从管理端检查控制面和数据面 <a href="#sec-3" id="sec-3"></a>

下面在有授权的管理机执行。变量分别指向一个 Sentinel、被监控的服务名和一个数据节点。不同 Sentinel 分别执行前两条，对照它们当前看到的主节点。

```bash
redis-cli -h "$SENTINEL_HOST" -p "$SENTINEL_PORT" SENTINEL CKQUORUM "$SERVICE_NAME"
redis-cli -h "$SENTINEL_HOST" -p "$SENTINEL_PORT" SENTINEL GET-MASTER-ADDR-BY-NAME "$SERVICE_NAME"
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" INFO replication
```

第一条反映当前票数是否足以判定下线和授权。第二条给出服务发现结果。第三条在主、副本上分别看 `role`、链路状态和复制偏移。比较偏移前确认同一段复制历史；偏移差以字节计，换算为时间还需同一时段的复制流量。上述检查通过后，仍需从实际客户端验证发现、认证、重连和写入。

**隔离验证（Redis 7.2.17）。** 一主一副本、三个 Sentinel，quorum 设为 2。在主从链路连通时，各 Sentinel 的 CKQUORUM 检查均通过，查询得到的主节点地址也一致。这个观察只覆盖正常状态下的仲裁检查与发现。

## 怎样设计一次可判读的演练 <a href="#sec-4" id="sec-4"></a>

1. 在隔离环境发出带唯一业务编号的写入，单独记录收到成功响应的编号、超时的编号和时间。超时意味着结果未知。
2. 分开演练主进程退出和网络分区，记录发现故障、提升成功、客户端首次持续成功三个时刻。用从业务失败到业务持续恢复的间隔核对 RTO。
3. 从新主核对已确认编号和重复处理情况，并观察旧主恢复后是否成为副本。按业务容许的数据损失核对 RPO。恢复服务后还要验证下一次故障有可用副本。
4. 若应用需要复制确认，可在同一连接的写入后评估 `WAIT` 并检查返回的副本数。Redis 7.2 新增 `WAITAOF` 可等待指定节点的 AOF 刷盘，需要核对相应节点的 AOF 配置和返回计数。二者超时均不会撤回写入，分区时也没有强一致保证。

## 知识点详解 <a href="#detail-reading" id="detail-reading"></a>

沿同一连接的复制偏移区分执行、复制和刷盘，解释超时后的写入。 [WAIT 与 WAITAOF 确认了哪次写入](write-acknowledgments.md)

## 延伸阅读 <a href="#sec-5" id="sec-5"></a>

* [复制、Sentinel 与 Cluster 的基础机制](../../cluster-ha/replication-and-routing.md)
* [Redis Sentinel 的 quorum、选举与客户端发现](https://redis.io/docs/latest/operate/oss_and_stack/management/sentinel/)
* [Redis 异步复制与复制历史](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/)
* [WAIT 的确认语义](https://redis.io/docs/latest/commands/wait/) 与 [WAITAOF 的刷盘条件](https://redis.io/docs/latest/commands/waitaof/)
