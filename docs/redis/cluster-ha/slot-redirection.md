# 迁槽期间 MOVED、ASK 与 TRYAGAIN 怎样产生

> 适用：Redis Open Source 7.2.x，原生 Redis Cluster 和支持重定向的客户端。
>
> 草稿 · 更新 2026-11-25 · 标签 高可用、集群、架构

相关术语：哈希槽、CRC16、分片、分区、moved、ask、asking、crossslot、迁槽、hash tag

## Cluster 槽、Hash Tag 和重定向 <a href="#concept-redis-cluster" id="concept-redis-cluster"></a>

**概念** Redis Cluster 将 key 映射到 16,384 个槽，再由槽归属定位节点。MOVED 和 ASK 表示不同状态下的重定向。

**设计原理**

* **槽映射** 有效 Hash Tag 只取大括号中的指定部分进行槽计算，使相关 key 同槽。
* **MOVED** 节点提示槽已有新归属。客户端更新路由后重试。
* **ASK** 迁槽期间临时引导这一条命令。在目标连接先发 ASKING，再执行该命令，常驻路由等待最终归属更新。

**流程图**

```mermaid
flowchart TB
  accTitle: Cluster 槽、Hash Tag 和重定向
  accDescr: MOVED 更新槽归属。ASK 只在目标连接上临时转发这一条命令。
  A["按 key 算槽，发送请求"] --> B{"收到重定向"}
  B -->|MOVED| C["更新槽路由，再重试"]
  B -->|ASK| D["目标连接先 ASKING"]
  D --> E["重发本次命令，保留旧路由"]
```

MOVED 更新槽归属。ASK 只在目标连接上临时转发这一条命令。

**详解与参考**

迁槽不是瞬间搬走整个槽：部分 key 已到新主，其他 key 仍在原主。客户端的槽表一般仍指向原主，因此节点要根据槽归属和请求中的 key 位置选择如何回答。用两个同槽键可以把所有关键分支串起来。

## 路由依据与迁移角色 <a href="#sec-1" id="sec-1"></a>

Cluster 将 key 映射到 16384 个槽。`demo:{42}:a` 和 `demo:{42}:b` 的有效哈希标签都是 42，故属于同一槽。槽原由 A 管理，迁移期间 A 标记为 MIGRATING，B 标记为 IMPORTING。此时“槽的正式所有者”和“某个 key 此刻所在的节点”可能不同。下面关注普通读命令；不在同槽的多 key 命令会先遭遇 CROSSSLOT。只碰巧在同一台机器上并不能跨过该限制。

## 让两个同槽 key 逐个从 A 移向 B <a href="#sec-2" id="sec-2"></a>

| 给 A 的请求 | A 上的两个 key | 服务器行为 | 客户端下一步 |
| --- | --- | --- | --- |
| GET a | a 仍在 A | A 直接返回结果 | 保留原槽表。 |
| GET a | a 已从 A 消失 | A 返回 ASK，指向 B | 在到 B 的同一连接先发 ASKING，再发一次 GET a。 |
| MGET a b | a 迁走、b 仍在 A | 两个位置无法由一个节点在该时刻统一处理，A 返回 TRYAGAIN | 有限退避后重试整个请求，保留原子语义。 |
| MGET a b | 两个在 A 均不存在 | A 可对整条请求返回 ASK | 向 B 执行一次临时路由。若有真正不存在的键，按该命令的正常语义返回空值。 |
| GET a | 迁移已经完成，槽正式属于 B | 旧槽表把请求送到 A，A 返回 MOVED | 客户端更新槽映射或刷新拓扑，再去 B。 |

A 观察到的是“本地是否有该 key”，因此一个从未创建的 key 也可能触发 ASK。B 在进口状态下需要 ASKING 才按临时路由处理该请求；它仅影响紧接的一次命令。若收到 ASK 就永久改写槽表，其他仍在 A 的 key 将被错误路由。

## 如何用只读命令验证判断条件 <a href="#sec-3" id="sec-3"></a>

在管理机连接已存在的测试 Cluster；示例端口是某个数据节点的端口。KEYSLOT 按名称计算，不要求示例键存在。

```bash
redis-cli -p 7000 CLUSTER KEYSLOT 'demo:{42}:a'
redis-cli -p 7000 CLUSTER KEYSLOT 'demo:{42}:b'
redis-cli -p 7000 CLUSTER SHARDS
redis-cli -c -p 7000 GET 'demo:{42}:a'
```

前两项应相等，用第三项查看这个槽归哪个分片。最后一项让 redis-cli 跟随重定向，空值也可能是键本来就不存在。要观察响应类型，可以在已知错误入口不用 -c 发一次同样的 GET，正常稳定集群应看到 MOVED；ASK 与 TRYAGAIN 的复现需要对应的迁移窗口。仅一条 MOVED 无法证明集群正在迁槽。

应用收到明确的重定向时，服务端已经告知这次命令未在该节点完成。若是连接断开或请求超时，则可能已经执行，重放非幂等命令要处理重复写入。迁移过程中将 MGET 临时拆成两条 GET 会改变一致性边界，做法需由调用方的业务语义决定。

**个人实验验证（Redis 7.2.17）。** 三个独立主分片实测：一个同槽键先迁走时，对它的 GET 返回 ASK，MGET 两个键返回 TRYAGAIN；两个都已迁走时 MGET 返回 ASK，跟随重定向可读到两个值；最终变更槽归属后原主返回 MOVED。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[从复制进度理解 Sentinel 切主与 Cluster 路由](replication-and-routing.md)。

* [Redis Cluster 规范中的重定向与槽迁移](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)
* [ASKING 的单次语义](https://redis.io/docs/latest/commands/asking/) 与 [CLUSTER KEYSLOT](https://redis.io/docs/latest/commands/cluster-keyslot/)
* [Redis 7.2.17 的 Cluster 请求路由实现](https://github.com/redis/redis/blob/7.2.17/src/cluster.c)
