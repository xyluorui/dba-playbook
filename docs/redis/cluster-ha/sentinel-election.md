# Sentinel 如何从下线判断走到选举与提升

> 适用：Redis Open Source 7.2.x，非 Cluster 主从加 Sentinel。
>
> 草稿 · 更新 2026-11-25 · 标签 高可用、复制

相关术语：哨兵、quorum、ODOWN、SDOWN、主观下线、客观下线、故障转移、多数派

## Sentinel 故障判定、选举与切主 <a href="#concept-redis-sentinel" id="concept-redis-sentinel"></a>

**概念** Sentinel 为复制组提供故障判定和自动切主。quorum 是主节点被判定客观下线的门槛。

**设计原理**

* **故障判定** 单个 Sentinel 先判主观下线，达到 quorum 的报告后判客观下线。
* **故障转移** 每次选举还需授权票数满足 quorum 和多数派。获准 Sentinel 提升合格副本，并公布新主供客户端重连。

**流程图**

```mermaid
flowchart TB
  accTitle: Sentinel 故障判定、选举与切主
  accDescr: quorum 用于判故障，领头 Sentinel 的授权还要满足多数票。
  A["单个 Sentinel 判主观下线"] --> B{"报告达到 quorum？"}
  B -->|达到| C["标记客观下线"]
  C --> D{"选举授权满足 quorum 与多数派？"}
  D -->|满足| E["选择并提升副本"]
  D -->|不足| F["本轮无法执行切主"]
```

quorum 用于判故障，领头 Sentinel 的授权还要满足多数票。

**详解与参考**

五个 Sentinel 监控同一个主从组。两台认为主节点已失联，是否已经能切主？需要依次回答三个问题：观察者能否认定主节点下线，哪个 Sentinel 有权组织切换，以及它能否找到合格副本。

## 从单个观察者到一次授权 <a href="#sec-1" id="sec-1"></a>

单个 Sentinel 在 down-after-milliseconds 指定的时间内未收到有效响应，会在自己的视角中标记主观下线（SDOWN）。不同观察者可以有不同结论。一个 Sentinel 取得足够数量的下线意见，才在自己这里对主节点形成客观下线（ODOWN）。这个门槛叫 quorum；Sentinel 没有把 ODOWN 当成提升某个副本的命令。

要组织一次自动故障转移，还要在新的配置纪元中为负责切换的 Sentinel 获得授权。对同一主节点，同一纪元内每个 Sentinel 的投票受限，组织者须得到已知 Sentinel 总数的多数，且票数至少达到 quorum。选举未成功可以在后续纪元重试。参与投票的是 Sentinel，候选新主则来自数据副本，这两组成员的职责不同。

## 用五台 Sentinel 检验多数门槛 <a href="#sec-2" id="sec-2"></a>

假定五个 Sentinel 相互发现、均监控同一服务，且日志与配置已稳定，quorum 为 2。多数需要 3 票。若少数一侧的两个观察者都失去与主节点的联系，可以相互报告并满足 2 个下线意见；若它们同时与另三个 Sentinel 隔离，手里最多只有 2 票，无法得到自动切换授权。这个门槛使隔离的少数派难以自行提升副本。

若可通信的一侧有 3 个观察者、其中满足必要的下线意见，并能投票且有合格副本，它才具备继续切换的条件。把同一例子的 quorum 提高到 4，则 3 个观察者即使互通，也达不到指定门槛。quorum 是为每个被监控服务设置的参数；提高它会减少部分误判机会，也会提高丢失故障域后的切换难度。

## 当选者怎样选出要提升的副本 <a href="#sec-3" id="sec-3"></a>

先过滤已断开、状态异常、探测或信息过旧，以及与原主失联过久的副本。`replica-priority 0` 的副本不会被提升。剩余者按较小的正 priority、较大的已处理复制偏移、字典序较小的 run ID 依次打破平局。7.2 默认 priority 为 100。把较落后的副本设置为更高优先级（更小的正数），可能使其排在较新的副本之前。

举例：A 的 priority=100、offset=700，B 的 priority=100、offset=750，C 的 priority=0、offset=800。三者均可连接时，C 先被过滤，在 A、B 之间选 B。若把 A 的 priority 改为 50，A 会在比较 offset 之前胜出。偏移是异步复制进度，选出当时最合适者也无法保证原主已确认的写入都在新主上。

## 从当前配置能验证到哪一步 <a href="#sec-4" id="sec-4"></a>

在管理机分别连接各 Sentinel 的哨兵端口，以真实监控服务名代替 demo-master；数据节点的 INFO 要向数据端口查询。

```bash
redis-cli -p 26379 SENTINEL MASTER demo-master
redis-cli -p 26379 SENTINEL REPLICAS demo-master
redis-cli -p 26379 SENTINEL CKQUORUM demo-master
redis-cli -p 26379 SENTINEL GET-MASTER-ADDR-BY-NAME demo-master
```

CKQUORUM 用于检查此时看得到的参与者是否足以覆盖门槛。一次成功回复无法代替未来网络分区的实测。正式验收还应对照提升后新主角色、其他副本重新跟随、应用重连，以及原主恢复时旧写入如何处置。以上五节点案例是规则推演，未提供生产切换耗时。

**个人实验验证（Redis 7.2.17）。** 另以一主一副本、三个 Sentinel、quorum 为 2 在本机隔离演练。所有参与者互相发现后停止原主，观测到副本角色变为主，三个 Sentinel 最终均返回新主地址。五个参与者分区及不同 priority 的选择为独立的算法推演。

## 官方依据与延伸阅读 <a href="#sec-5" id="sec-5"></a>

本章导读见[从复制进度理解 Sentinel 切主与 Cluster 路由](replication-and-routing.md)。

* [Sentinel 下线判断、选举与副本选择](https://redis.io/docs/latest/operate/oss_and_stack/management/sentinel/)
* [Redis 7.2.17 的选举计票与候选排序](https://github.com/redis/redis/blob/7.2.17/src/sentinel.c)
