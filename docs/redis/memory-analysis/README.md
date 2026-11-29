# 内存与大 key 分析

内存碎片、内存泄漏、大 key 扫描。

## 索引

| 文档 | 说明 | 更新时间 |
|------|------|----------|
| [Redis 内存增长来自数据、缓冲还是分配器](memory-attribution.md) | 按字节拆解数据、管理开销和 RSS，限速定位大 key 与淘汰压力。 | 2026-11-25 |
| [达到 maxmemory 后如何选择淘汰对象](eviction-sampling.md) | 依次判定计费内存、候选范围和 LRU/LFU 的近似评分。 | 2026-11-25 |
| [用分配器的四个字节数拆解 Redis RSS](allocator-fragmentation.md) | 区分活动页空隙、分配器驻留和进程额外开销，再解释峰值后的 RSS。 | 2026-11-25 |
| [Redis 键的惰性过期、主动回收与主从传播](key-expiration.md) | 区分到期、摘除和物理释放，并跟踪过期删除怎样到达副本。 | 2026-11-25 |
| [大 key、热 key 与异步释放的内存路径](key-size-and-lazyfree.md) | 量化单 key 字节数和热度，梳理摘除、异步释放及 RSS 的关系。 | 2026-11-28 |

> 写作规范见仓库根目录 `AGENTS.md` 与 `CONTRIBUTING.md`。
