# Sorted Set 怎样用字典与跳表同时支持查分和查排名

> 适用：Redis Open Source 7.2.x，数据节点的单机、主从、Sentinel 和 Cluster。
>
> 草稿 · 更新 2026-11-25 · 标签 架构、内存

相关术语：zset、有序集合、rank、跳表、skiplist、排行榜、跨度、span

## Sorted Set、跳表与排名 <a href="#concept-redis-zset" id="concept-redis-zset"></a>

**概念** Sorted Set 的成员唯一，先按 score 排序，同分时按成员字节序排序。

**设计原理**

* **成员索引** 在跳表编码下，字典按成员定位对应的信息，便于直接查分。
* **顺序索引** 跳表从高层跨过一段，再向下定位。节点保存跨度，可累加得到排名。满足紧凑编码条件的小集合可用 listpack。

**结构图**

```mermaid
flowchart TB
  accTitle: Sorted Set、跳表与排名
  accDescr: 字典用于按成员查找，跳表根据分数和成员排序。跨度用于从查找路径计算排名。
  A["较大的 Sorted Set"] --> B["字典"]
  A --> C["跳表"]
  B --> D["按成员访问"]
  C --> E["沿层级找位置，累计跨度"]
```

字典用于按成员查找，跳表根据分数和成员排序。跨度用于从查找路径计算排名。

**详解与参考**

给排行榜一个成员名，要能很快查到它的分数；给出第 100 名，又要能按分数顺序定位。普通哈希表适合第一个问题，却没有天然的有序位置。Redis 7.2 的 skiplist 编码为同一个 Sorted Set 维护成员字典和带跨度的跳表。

## 两个入口如何指向同一个成员 <a href="#sec-1" id="sec-1"></a>

成员字典以成员字符串为键，值关联跳表节点的 score。ZSCORE 已知成员名，先按名字在字典查找，通常只需常数级查找。跳表以“分数、成员”作为排序条件，先按分数升序，再按成员字节序解决同分并列；同一个成员始终只出现一次。字典与节点复用成员字符串，两个入口仍需维护各自的指针和结构开销。

小集合可能使用单一的 listpack 编码，以有序的成员与分数紧凑保存，按成员查找可能需要遍历。Redis 7.2 默认 `zset-max-listpack-entries 128`、`zset-max-listpack-value 64`（成员字节数阈值）。超过相应条件时可转成 skiplist 编码。提高阈值可能节省小对象的指针开销，却会提高线性查找和插入搬移成本。先看 OBJECT ENCODING 再解释具体读路径。

## 用跨度一步步算出 ZRANK <a href="#sec-2" id="sec-2"></a>

假设底层按顺序排列 A(10)、B(20)、C(20)、D(30)。最低层每次向前一个成员；高层的 forward 可以跨过若干底层成员，span 记录沿这条边前进了多少个底层位置。各节点拥有的层数随机产生，下例是允许的一种形状，不是固定的内存布局。

查询 C 时先由字典取得 score=20，然后从跳表头部自最高层向下查找目标二元组 (20,C)。假定从头有一条边可直达 B，跨度为 2，于是累计排名从 0 变为 2。再假定该层从 B 的下一条边会越过 C 抵达 D，于是下降一层；在底层沿 B→C 前进 1，累计为 3。内部位置以 1 起算，ZRANK 的公开返回值从 0 起算，所以 C 的排名为 2。若只以 score 比较，B 与 C 的位置就无法唯一确定。

反方向按排名取成员时从已走跨度出发，只在累计跨度不会超过目标位置时沿指针前进。接近目标后逐层下探。ZRANGE 的按排名范围读取先定位起点，再沿底层顺序输出所需成员；常用复杂度估算为 O(log N + M)，M 是实际返回数。读取整个榜单仍须支付全部遍历和回包成本。

## 一次改分为什么要照顾两个结构 <a href="#sec-3" id="sec-3"></a>

ZADD 在字典中检查成员是否存在。新成员要插入有序位置，在经过的各层维护跨度，再登记成员字典。已存在成员改分时，若新分数仍满足邻居的有序关系，某些情况下只需改节点分数；排序位置改变时，删除原有跳表节点，按新分数重新插入，同时使字典关联新的 score 位置。成员基数保持不变。查询过程中普通命令不会看到中间更新了一半的结构。

在独占测试单机降低 Sorted Set 的成员数阈值，使用未占用的教学 key。这个运行时设置会影响整个实例。

```bash
redis-cli -p 6379 CONFIG SET zset-max-listpack-entries 2
redis-cli -p 6379 ZADD demo:rank 10 A 20 B 20 C 30 D
redis-cli -p 6379 OBJECT ENCODING demo:rank
redis-cli -p 6379 ZSCORE demo:rank C
redis-cli -p 6379 ZRANK demo:rank C
redis-cli -p 6379 ZADD demo:rank 5 C
redis-cli -p 6379 ZRANGE demo:rank 0 -1 WITHSCORES
redis-cli -p 6379 ZCARD demo:rank
```

先确认编码为 skiplist。C 初始分数 20、公开排名 2；改为 5 后，顺序应为 C、A、B、D，ZCARD 仍为 4。用 `MEMORY USAGE` 对代表性集合按字节估容量，别从成员字符串的长度推断整棵跳表的成本。

**个人实验验证（Redis 7.2.17）。** 在四成员示例中观察到 skiplist，C 的初始分数和排名分别为 20 和 2。将 C 改为 5 后，ZRANGE 返回 C、A、B、D，集合仍有四个成员。内部层高与跨度路径为算法示意，未读取进程内存。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[一条 Redis 命令怎样读取内存对象](request-execution.md)。

* [ZRANK 返回的排名与复杂度](https://redis.io/docs/latest/commands/zrank/)、[ZSCORE](https://redis.io/docs/latest/commands/zscore/) 和 [ZRANGE](https://redis.io/docs/latest/commands/zrange/)
* [Redis 7.2.17 的字典、跨度、排名与更新分数实现](https://github.com/redis/redis/blob/7.2.17/src/t_zset.c)
* [7.2.17 紧凑编码阈值](https://github.com/redis/redis/blob/7.2.17/redis.conf)
