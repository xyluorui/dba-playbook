# Redis 扩容：从热点识别到分片路由

> 适用：Redis Open Source 7.2.x，主从读扩展、原生 Cluster。以下为方案设计与演练判据。
>
> 草稿 · 更新 2026-11-25 · 标签 架构、容量、集群、内存

增加节点之前，先回答一个问题：慢的是许多不同的 key，还是同一个 key？如果大多数请求都落到一个排行榜上，迁走其他槽只会让空闲节点更多。要按访问模式区分容量不足、总吞吐不足和单 key 热点。

## 找到约束再选扩展方式 <a href="#sec-1" id="sec-1"></a>

| 观测到的约束 | 可评估的方案 | 先确认的条件 |
| --- | --- | --- |
| 数据放得下，读流量挤满主节点 | 增加读副本，把允许旧值的读路由到副本 | 普通主从可直接读副本；在原生 Cluster 中，客户端应把只读请求路由到该槽对应的副本，并在该连接上启用 READONLY。写后立即读的请求需有独立策略。 |
| 不同 key 的内存或写入量合计超过单机能力 | 按槽把数据和写入分到多个主节点 | 客户端能发现拓扑；事务、脚本和多 key 命令涉及的 key 能放在同一槽。 |
| 单个 key 的访问特别集中 | 对可过期的热门读评估本地缓存；对可拆分的数据评估分桶 | 拆分计数器后精确求和要读多个桶；分桶后排行榜的全局名次需要重新计算。 |

容量按最忙分片核算。逐节点比较高峰期 `used_memory`、`used_memory_rss`、网卡吞吐和命令耗时，记录离容器或机器内存上限还剩多少字节。即使槽数平均，每个槽所含 key 的大小和请求频率也可能相差很大。

## 用购物篮解释同槽约束 <a href="#sec-2" id="sec-2"></a>

设查询一次要读取同一个购物篮的两组属性，使用 `cart:{42}:summary` 和 `cart:{42}:items`。花括号内同一段文本参与哈希，两者落入同一槽。其他购物篮使用各自的编号，可以分布在其他槽。若所有购物篮都使用固定的 `{cart}`，整个业务会挤到一个槽上。

在管理机连接任一开启 Cluster 的节点，变量填写该节点的地址和端口。以下查询不要求示例 key 已存在。前两项用于验证同槽，最后一项查看槽由哪些分片负责。在 Redis 7.2.17 三主分片的隔离实验中，这两个 key 的槽号均为 8000。

```bash
redis-cli -h "$NODE_HOST" -p "$NODE_PORT" CLUSTER KEYSLOT 'cart:{42}:summary'
redis-cli -h "$NODE_HOST" -p "$NODE_PORT" CLUSTER KEYSLOT 'cart:{42}:items'
redis-cli -h "$NODE_HOST" -p "$NODE_PORT" CLUSTER SHARDS
```

遇到 `CROSSSLOT`，先列出这一次命令的全部 key，再逐个验证槽。拆成多个请求可实现独立读写，却会改变整批命令的原子性。即使两个槽当前恰好归同一主节点，也要遵守同槽约束。

## 槽迁移期间客户端怎样找节点 <a href="#sec-3" id="sec-3"></a>

平时客户端缓存槽到主节点的映射。收到 `MOVED` 说明槽归属需要更新，客户端应重新获取路由。迁移中源节点收到针对已迁走 key 的请求，可能返回 `ASK`；客户端到目标节点，用同一连接先发 `ASKING`，再重发这一次命令，下次请求仍按原槽表出发。迁移中的同槽多 key 命令若所需 key 分散在两边，还可能返回 `TRYAGAIN`。

这些重定向和网络超时的意义不同。服务端明确返回重定向时原命令未在那里执行；发送写命令后连接断开，执行结果就可能未知。对购物篮计数这类累加动作，盲目重放会多算一次。

## 扩容验收用哪几组对照 <a href="#sec-4" id="sec-4"></a>

* **数据分布**：按分片比较迁移前后的字节数、CPU 与请求量。对怀疑的大集合先用 `MEMORY USAGE` 看样本，再以低峰期逐主节点限速的 SCAN 查找同类 key。扫描会产生额外请求，应记录延迟并控制批量。
* **客户端**：用真实客户端版本分别验证正常访问、一次槽迁移、连接中断和重连。记录重定向持续时间、错误率、尾延迟以及写入去重情况。
* **资源余量**：在目标分片上预留迁入数据、副本同步和后台操作的空间。若最忙分片的延迟升高或资源余量低于预设下限，暂停下一批迁移，先定位是迁移流量还是热点集中。

## 知识点详解 <a href="#detail-reading" id="detail-reading"></a>

逐字节推导空花括号、嵌套括号的槽号，并检查多 key 操作边界。 [从 key 的字节算出 Cluster 哈希槽](hash-tag-boundaries.md)

## 延伸阅读 <a href="#sec-5" id="sec-5"></a>

* [如何区分容量、碎片和大 key](../../memory-analysis/memory-attribution.md)
* [Redis Cluster 的槽、重定向和迁移语义](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)
* [CLUSTER SHARDS 的分片与节点字段](https://redis.io/docs/latest/commands/cluster-shards/) 和 [CLUSTER KEYSLOT](https://redis.io/docs/latest/commands/cluster-keyslot/)
* [READONLY 与 Cluster 副本读](https://redis.io/docs/latest/commands/readonly/)
