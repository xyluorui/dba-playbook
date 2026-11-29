# Redis 内存增长来自数据、缓冲还是分配器

> 适用 Redis Open Source 7.2.x。单机、主从和 Sentinel 按数据节点分析，原生 Cluster 逐分片采样；分配器细分指标与所用内存分配器和操作系统有关。
>
> 草稿 · 更新 2026-11-25 · 标签 内存、容量、参数

看到 RSS 上升，先分清数据变多、连接和缓冲变大、分配器保留页面，以及后台作业造成的额外主机压力。这些情况对“加容量、查 key 或改客户端”的选择完全不同。

## 按知识点继续阅读 <a href="#topic-readings" id="topic-readings"></a>

* [大 key、热 key 与异步释放的内存路径](key-size-and-lazyfree.md)。量化单 key 字节数和热度，梳理摘除、异步释放及 RSS 的关系。
* [达到 maxmemory 后如何选择淘汰对象](eviction-sampling.md)：依次判定计费内存、候选范围和 LRU/LFU 的近似评分。
* [用分配器的四个字节数拆解 Redis RSS](allocator-fragmentation.md)：区分活动页空隙、分配器驻留和进程额外开销，再解释峰值后的 RSS。
* [Redis 键的惰性过期、主动回收与主从传播](key-expiration.md)：区分到期、摘除和物理释放，并跟踪过期删除怎样到达副本。

## 用字节数拆开内存 <a href="#accounting" id="accounting"></a>

在目标节点本机的管理终端连接数据端口，下例端口为 6379。对同一进程至少保留两个时点的样本，同时保留主机或容器的内存曲线。

```bash
redis-cli -p 6379 INFO memory
redis-cli -p 6379 INFO clients
redis-cli -p 6379 INFO persistence
redis-cli -p 6379 INFO keyspace
redis-cli -p 6379 INFO stats
```

| 先算什么 | 如何解释，接着看什么 |
| --- | --- |
| `used_memory_dataset = used_memory − used_memory_overhead` | 数据集字节数增长时，对照 key 数、类型与成员数；大量很小的 key 也会增加字典和过期索引等管理开销。平均每 key 字节数只能看趋势，不能替代分布。 |
| `used_memory_rss − used_memory` | 这是进程常驻大小与 Redis 分配量的差，不等同于碎片。如果 RSS 居高且数据释放了，对照 `allocator_frag_bytes`、`allocator_rss_bytes` 与分配器类型；很小的实例仅看比率会夸大问题。 |
| `used_memory − mem_not_counted_for_evict` | 可作为与 maxmemory 对照的近似量。部分复制或 AOF 缓冲排除在淘汰计算之外，操作系统仍需为它们供内存。maxmemory 大于零时才有这层数据上限。 |
| 主机可用余量，与 fork 期间的 `current_cow_size` 或最近作业的 COW 字节对照 | 写时复制额外压力跨父子进程，不能只盯父进程 RSS。关注写入高峰与快照、重写重叠时的宿主机或容器占用。 |

例如同一节点的已分配量回落，但 RSS 仍接近历史峰值，先查分配器是否仍持有刚释放的页；若已分配量和 `mem_clients_normal` 一起上涨，优先定位回复堆积的连接。如果数据规模、连接与后台作业都趋稳，持续增长仍能重现，再保留精简复现、版本和曲线调查泄漏。

## 从类型候选定位到一个具体 key <a href="#scan" id="scan"></a>

```bash
redis-cli -p 6379 --bigkeys -i 0.1
redis-cli -p 6379 SCAN 0 MATCH 'demo:*' COUNT 100
redis-cli -p 6379 TYPE demo:profile
redis-cli -p 6379 HLEN demo:profile
redis-cli -p 6379 MEMORY USAGE demo:profile SAMPLES 5
```

先按实例和逻辑库限定范围。bigkeys 用 SCAN 遍历，按类型比较字符串字节数或集合基数，未必找到占用字节最多的对象。游标遍历时把上一次返回的游标传回，直到返回 0 才完成，COUNT 只提示每步工作量；可能返回重复项或空批次，并发增删还会改变结果。在线扫描会持续占用 CPU 和带宽，低峰限速，观察客户端延迟，Cluster 按主分片逐个执行。

示例 HLEN 仅适用于已确认的 Hash。MEMORY USAGE 包括该 key 和 value 的分配开销，嵌套类型默认抽样 5 个元素。样本代表性差时估计会偏离真实值；`SAMPLES 0` 遍历所有嵌套元素，大对象会长时间占据执行线程。大小与访问频率还需分别测量，频率判断见[热 key 排查](../performance/latency-diagnosis.md#keys)。

## 为什么还有物理内存却出现 OOM <a href="#eviction" id="eviction"></a>

先读 `maxmemory`、`maxmemory_policy` 和 `Δevicted_keys`。64 位 7.2 默认 `maxmemory 0`、`noeviction`。配置正数上限并保留 noeviction 后，超限时需要额外内存的写会收到 OOM。volatile 系列只从有过期时间的 key 里选候选，如果没有合格 key 也可能拒绝写入。另一个方向上，即使 Redis 尚未触发淘汰，主机内存不足也会触发操作系统干预。

若数据本应有界，先按业务语义检查 TTL、集合是否持续增长和对象能否分段。拆分可以约束单次操作的成本，却会增加 key 元数据和多 key 操作的协调成本。修改淘汰策略前先区分可重建缓存和权威数据，并在代表性负载下验证命中率及后端能否承担回源流量。

**个人实验验证。** 在 Redis 7.2.17 隔离单机写入两个字段的教学 Hash，使用 SCAN 找到该 key，bigkeys 将其列为 Hash 候选，MEMORY USAGE 返回正的分配字节数。该字节数与分配器、平台及对象编码有关。

## 官方参考 <a href="#references" id="references"></a>

* [INFO 字段、单位与版本](https://redis.io/docs/latest/commands/info/)
* [MEMORY USAGE 的字节口径与抽样](https://redis.io/docs/latest/commands/memory-usage/)
* [SCAN 游标、重复结果和 COUNT](https://redis.io/docs/latest/commands/scan/)
* [redis-cli 扫描、延迟采样及限速选项](https://redis.io/docs/latest/develop/tools/cli/)
* [maxmemory 与淘汰策略](https://redis.io/docs/latest/develop/reference/eviction/)
