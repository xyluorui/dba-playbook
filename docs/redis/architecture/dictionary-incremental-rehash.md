# Redis 字典、哈希冲突与渐进式 Rehash

> 适用 Redis 7.2.x · 单机、主从和 Cluster 数据节点
>
> 草稿 · 更新 2026-11-28 · 标签 架构、内存

相关术语：字典扩容、哈希冲突、哈希表、rehashidx、负载因子、dict、渐进式扩容

## 键字典与渐进式 Rehash <a href="#concept-redis-rehash" id="concept-redis-rehash"></a>

**概念** 渐进式 Rehash 把字典的扩缩容拆成多次搬迁，避免一次移动全部条目。

**设计原理**

* **两张表** 新表先分配桶数组，新成员进新表。旧桶中的成员按新掩码迁移。
* **查找和切换** 搬迁期间查找考虑两张表。旧表搬空后释放，迁移期间要承担两份桶数组和分批搬运开销。

**流程图**

```mermaid
flowchart TB
  accTitle: 键字典与渐进式 Rehash
  accDescr: 迁移前后使用不同桶掩码，过渡期的读取要在两张表中检查。
  A["字典触发扩容，分配新桶数组"] --> B["新成员写入新表"]
  A --> C["旧成员逐桶按新掩码迁移"]
  B --> D["迁移中查找兼顾两张表"]
  C --> D
  D --> E["旧表搬空后切换"]
```

迁移前后使用不同桶掩码，过渡期的读取要在两张表中检查。

**详解与参考**

Redis 用字典把 key 映射到内部对象，采用字典编码的 Hash、Set 等结构也有自己的字典。逻辑上的一个键值查找，实际要经过散列、桶定位、冲突比较，并在扩缩容期间兼顾两张表。

## 散列值如何映射到桶 <a href="#buckets" id="buckets"></a>

Redis 字典的哈希表大小为 2 的幂。先计算 key 的哈希值，用掩码从哈希结果取低位，定位到一个桶。不同 key 若落到同一桶，字典用链组织冲突成员，并以实际 key 相等为准。即便两个 key 桶号相同，它们仍是两个对象。平均查找代价受负载因子影响，也可能因冲突链变长而上升。

## 扩容时为什么要同时查两张表 <a href="#migration" id="migration"></a>

设旧表大小为 4，新表大小为 8。散列值低位分别为二进制 001 和 101 的两个键，旧掩码下都在桶 1，新掩码下分别到桶 1 和桶 5。只扩充桶数组而不移动旧成员，会导致按新规则找不到键。

Redis 先分配新表，再用 rehashidx 跟踪旧表已经迁移到哪里。已迁移成员按新掩码放到新桶。新增成员写到新表。迁移中，查找和删除需要考虑两个位置，直到旧表清空后才能释放旧表并完成切换。迁移工作可分散到访问字典和后台周期任务。单次搬迁仍取决于桶内实际成员数。

## 渐进过程的内存和时间边界 <a href="#limits" id="limits"></a>

迁移期间两份桶数组可以同时存在，条目通常被重新链接。若单个字典从 1,048,576 桶扩到 2,097,152 桶，且每个桶指针为 8 字节，两份桶数组合计约 24 MiB。该估算不含成员对象、分配器和碎片。持久化子进程工作期间，扩缩容或迁移还可能增加 `COW`。Redis 会按实现策略调整缩放积极程度。

需要观察实例内存时，在同一节点用 `INFO memory` 采集 `used_memory` 和 RSS 的字节趋势，再用 `MEMORY USAGE` 量化代表性容器。有两张表属于过程中的一个可能原因，仅凭进程 RSS 无法定位到某个字典。

## 为什么渐进扫描可能重复 <a href="#iteration" id="iteration"></a>

`SCAN` 的游标遍历要适应桶的拆分和合并。遍历中如果扩缩容，某些访问范围可能重叠，返回同一个成员多次。稳定存在于完整迭代期间的键会被看到。写入或删除中的成员按接口约定可能出现或不出现。应用应按 key 做幂等处理。详见 [SCAN 的一致性](../solutions/migration-governance/scan-consistency.md) 和 [小 Hash 的 listpack 编码](hash-listpack.md)。

## 官方参考 <a href="#references" id="references"></a>

* [Redis 7.2.17 字典实现](https://github.com/redis/redis/blob/7.2.17/src/dict.c)
* [Redis 7.2.17 数据库键查找实现](https://github.com/redis/redis/blob/7.2.17/src/db.c)
* [Redis 7.2.17 周期性任务](https://github.com/redis/redis/blob/7.2.17/src/server.c)
* [SCAN 保证与限制](https://redis.io/docs/latest/commands/scan/)

返回 [本章导读](request-execution.md) · [知识地图](../overview.md)
