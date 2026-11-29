# 用分配器的四个字节数拆解 Redis RSS

> 适用：Redis Open Source 7.2.x，64 位单机、主从、Sentinel 数据节点及原生 Cluster；逐节点观察。
>
> 草稿 · 更新 2026-11-25 · 标签 内存、容量

删除一批对象后，used\_memory 已下降，但进程 RSS 仍很高。内存可能已在分配器内可供下次申请，却还由进程驻留；也可能是活动页之间留下不能立即交还的空隙。要决定下一步测什么，需要把“高了多少字节”分解到相邻层级。

## 从应用分配量走到操作系统驻留量 <a href="#sec-1" id="sec-1"></a>

当构建使用支持详细统计的分配器（常见为 jemalloc）时，在同一节点查看以下四个量。页面、图表和容器若使用不同单位，先统一为字节。INFO 的部分指标异步刷新，短窗口内会有采样时差。

| 相邻层级 | 可计算的差值 | 解释范围 |
| --- | --- | --- |
| allocator\_allocated → allocator\_active | active − allocated，对应 allocator\_frag\_bytes | 已有活跃分配的页中，为对齐、大小类别或混合存活周期留下的空间。 |
| allocator\_active → allocator\_resident | resident − active，对应 allocator\_rss\_bytes | 分配器仍驻留的页与元数据等；其中可能包含能在后续分配中被复用的空间。 |
| allocator\_resident → used\_memory\_rss | RSS − resident，对应 rss\_overhead\_bytes | 进程其他映射、栈、共享库及统计时差等；出现负差时先核对平台和采样。 |

`used_memory` 是 Redis 自身按分配记录统计的内存，可先与 RSS 比较，再用分配器四项细分。`mem_fragmentation_ratio` 同时受到分配器和进程层差异的影响；分母很小时，比例很大也可能只涉及很少字节。若 `mem_allocator` 为 libc 等不同实现，详细指标可能缺失或退化为估算，先确认可用口径，勿从近似值硬判分配器内部原因。

## 用一组假设值定位最大差额 <a href="#sec-2" id="sec-2"></a>

假定一次同口径快照中 allocated=600 MiB、active=760 MiB、resident=810 MiB、RSS=830 MiB。活动页差额 160 MiB，分配器额外驻留 50 MiB，进程与分配器的差额 20 MiB。后三者相加正好解释 RSS 与 allocated 的 230 MiB 差距。解释优先级应放在活动页为何比存活分配多出 160 MiB。

另考虑运行负载刚从高峰回落的情况：allocated 和 active 已降，resident 仍高。若随后以相似的对象大小重新装入数据，allocated 增长而 RSS 暂稳，便与保留页被复用相符。单凭“刚刚删过数据，RSS 没降”无法区分可复用内存与持续增长的问题。

## 把采样和负载阶段放在一起 <a href="#sec-3" id="sec-3"></a>

在授权的数据节点采集，按写入高峰、删除后和回填期分别保留快照。Cluster 中同一组数据比较应落在同一个节点。

```bash
redis-cli -p 6379 INFO memory
redis-cli -p 6379 MEMORY STATS
redis-cli -p 6379 INFO persistence
```

先核对进程身份、构建和分配器，记录 used\_memory\_dataset、used\_memory\_overhead、used\_memory\_peak 以及四项字节数。如果 dataset 持续上涨，按业务前缀低峰分批 SCAN 后对候选执行 MEMORY USAGE，限制扫描速率；若 dataset 已平稳而 active − allocated 扩大，则观察对象大小分布、过期和删除造成的空洞。fork 期间还需核对 COW 和容器总用量，容量上限按整个故障域内可能同时增长的用量估计。

主动碎片整理需要支持的分配器构建，会消耗 CPU；清理分配器可释放页与搬移仍然存活的对象也是两种不同操作。先辨明哪一层是主要差额，复测时同时比较内存字节数与应用尾延迟。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[Redis 内存增长来自数据、缓冲还是分配器](memory-attribution.md)。

* [INFO memory 指标与分配器支持](https://redis.io/docs/latest/commands/info/)
* [MEMORY STATS 字段](https://redis.io/docs/latest/commands/memory-stats/)
* [Redis 7.2.17 对内存差值的计算](https://github.com/redis/redis/blob/7.2.17/src/object.c)
