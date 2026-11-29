# 达到 maxmemory 后如何选择淘汰对象

> 适用：Redis Open Source 7.2.x，64 位单机、主从、Sentinel 数据节点及原生 Cluster；逐节点观察。
>
> 草稿 · 更新 2026-11-25 · 标签 内存、容量

相关术语：maxmemory、淘汰策略、noeviction、allkeys、volatile、LRU、LFU、volatile-ttl、过期与淘汰区别

## 内存淘汰、LRU 与 LFU <a href="#concept-redis-eviction" id="concept-redis-eviction"></a>

**概念** 内存淘汰是在 maxmemory 压力下移除 key 的机制。LRU 近似按最近访问，LFU 近似按访问频率。

**设计原理**

* **选范围** allkeys 系列从所有键选，volatile 系列只从设有 TTL 的键选。候选为空时，相应写入可能失败。
* **选对象** Redis 从候选中抽样。LRU 优先选更久未访问的键，LFU 优先选衰减后频率更低的键。noeviction 保留现有键并拒绝需要扩充内存的命令。

**流程图**

```mermaid
flowchart TB
  accTitle: 内存淘汰、LRU 与 LFU
  accDescr: 策略先决定候选范围，再依据近似 LRU、LFU 等规则挑出被淘汰的键。
  A["使用内存触及 maxmemory"] --> B{"策略允许淘汰？"}
  B -->|不允许| C["拒绝需要新增内存的命令"]
  B -->|允许| D["在 allkeys 或 volatile 范围抽样"]
  D --> E{"有候选？"}
  E -->|有| F["按 LRU / LFU 等策略驱逐"]
  E -->|没有| C
```

策略先决定候选范围，再依据近似 LRU、LFU 等规则挑出被淘汰的键。

**详解与参考**

机器还有空闲内存，某些写命令却收到 OOM；另一台机器则在 key 的 TTL 到期前将它删掉。理解这两种结果，要沿同一顺序查三件事：节点是否超过 maxmemory，当前策略允许从哪些 key 中挑选，以及怎样从候选中选出要释放的对象。

## 对照淘汰计费的字节数 <a href="#sec-1" id="sec-1"></a>

7.2 的 64 位实例默认 `maxmemory 0`，表示未设置该上限；默认策略为 `noeviction`。设置了上限的主节点会比较实际分配的内存与上限，并对部分 AOF、复制缓冲等作扣除。用 `used_memory − mem_not_counted_for_evict` 近似观察参与比较的量，同一时间单独保留进程 RSS、容器上限和后台任务峰值。maxmemory 管理 Redis 的淘汰与部分写入准入，宿主机和容器的限制另行生效。副本默认忽略自己的 maxmemory 判定并服从主节点发来的删除，提升为主后要重新检查容量策略。

假设本次采样分配 108 MiB，免计缓冲 12 MiB，上限 100 MiB，则估算计费量 96 MiB。即使 RSS 更高，此采样也不足以说明因 maxmemory 触发了淘汰。相反，即便主机仍有物理余量，计费量超过 100 MiB 时也可能发生淘汰或命令被拒。单条写入申请大量内存时，进程也可能暂时超过目标。

## 先划候选集合，再挑要删除的键 <a href="#sec-2" id="sec-2"></a>

| 策略 | 候选从哪里来 | 如何分出先后 |
| --- | --- | --- |
| allkeys-lru / allkeys-lfu | 全部 key | 按近似访问时间或衰减后的近似频次选。 |
| volatile-lru / volatile-lfu / volatile-ttl | 仅设有过期时间的 key | 在对应候选里按 LRU、LFU 或较短的剩余 TTL 选择。没有可淘汰键时仍可能拒绝新增内存的命令。 |
| allkeys-random / volatile-random | 全部 key / 有 TTL 的 key | 在对应候选中随机取。 |
| noeviction | 不删除现有对象来腾出空间 | 内存超限时拒绝受 OOM 限制的命令，仍可处理许多读取或释放内存的请求。 |

LRU/LFU 维护抽样候选池。假设 A、B、C 中 A 最久没访问，但本次只取到 B、C，且池内没有 A，就可能优先删 B。上游默认 `maxmemory-samples 5`，增大样本数可以改善近似效果，也会增加选择开销。一次结果不能证明实现会全局精确排序。

LFU 为对象保存有限位数的计数与时间信息。访问采用概率递增，使高频对象需要更多访问才能再加 1；长时间未访问则按时间段衰减。7.2 的 `lfu-log-factor` 默认 10，影响递增变慢的程度；`lfu-decay-time` 默认 1 分钟，影响老热点保留多久。变更前先用代表性访问分布比较命中率和尾延迟。

## 从节点结果区分过期、淘汰和拒绝 <a href="#sec-3" id="sec-3"></a>

在负责该数据的主节点读取下列字段。Cluster 中要保存分片维度和角色。

```bash
redis-cli -p 6379 CONFIG GET maxmemory maxmemory-policy maxmemory-samples
redis-cli -p 6379 INFO memory
redis-cli -p 6379 INFO stats
redis-cli -p 6379 INFO errorstats
```

同一进程取相邻快照：Δexpired\_keys 表示到期清理，Δevicted\_keys 表示因淘汰而删除。客户端 OOM 可以在没有任何 eligible key 的情况下出现。若怀疑某个写入瞬时占用很大，选低峰对有关键做 `MEMORY USAGE`，大量候选再用每节点限速 SCAN；另见[内存归因](memory-attribution.md)。业务依赖每条记录都存在时，应先弄清外部持久来源和恢复办法，再决定是否允许提前删除。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[Redis 内存增长来自数据、缓冲还是分配器](memory-attribution.md)。

* [Redis 淘汰策略与近似 LRU / LFU](https://redis.io/docs/latest/develop/reference/eviction/)
* [Redis 7.2.17 的内存扣除、抽样与 LFU 衰减](https://github.com/redis/redis/blob/7.2.17/src/evict.c)
* [7.2.17 配置及副本内存策略](https://github.com/redis/redis/blob/7.2.17/redis.conf)
