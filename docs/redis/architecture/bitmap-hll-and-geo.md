# Bitmap、HyperLogLog 与 Geo 索引

> 适用 Redis 7.2.x · 单机、主从与 Cluster 数据节点，多 key 操作须满足同槽条件
>
> 草稿 · 更新 2026-11-28 · 标签 架构、内存

相关术语：位图、bitmap、hyperloglog、hll、近似去重、经纬度、地理索引、geohash、基数估计

## Bitmap、HyperLogLog 与 Geo <a href="#concept-redis-special-types" id="concept-redis-special-types"></a>

**概念** Bitmap 记录位标记，HyperLogLog 估算不同值数量，Geo 用空间索引查范围内的点。

**设计原理**

* **Bitmap** 以 String 存位，从偏移 0 分配到最高位。编号稀疏时，内存也随最高位增长。
* **HyperLogLog** 用哈希更新寄存器，从寄存器的统计量估计基数。Redis 实现的标准误差约 0.81%。
* **Geo** 将经纬度编码为有序集合的 score，通过空间区间找候选，再做范围过滤。

**选型图**

```mermaid
flowchart TB
  accTitle: Bitmap、HyperLogLog 与 Geo
  accDescr: 根据业务要问的是存在、规模还是空间位置来选择表示。
  A["要回答什么？"] --> B["位是否设置 → Bitmap"]
  A --> C["不同值有多少 → HyperLogLog"]
  A --> D["附近有哪些点 → Geo"]
```

根据业务要问的是存在、规模还是空间位置来选择表示。

**详解与参考**

这三个接口表达三种不同问题：某一位是否设置、不同值大概有多少、哪些地点在范围内。各自依赖特定表示方式，空间和正确性边界也随之不同。

## Bitmap 是对 String 逐位解释 <a href="#bitmap" id="bitmap"></a>

位偏移从 0 开始。偏移 9 在第二个字节中，即使只把这一位设为 1，底层 String 也要覆盖到第二个字节。以最高偏移 k 表示，至少需要 floor(k/8)+1 字节。假设 ID 为 999,999，需要约 125,000 字节保存到该偏移，和置了几位没有直接关系。因此它适合编号稠密、上界可控的集合，稀疏的大 ID 会放大内存和初次填充开销。

`BITCOUNT` 统计 1 的位数，`BITOP` 按位组合多个集合。低成本的单个位读取与扫描许多字节的聚合需要分别估算。

## HyperLogLog 估算去重基数 <a href="#hll" id="hll"></a>

Redis 先把输入哈希，将一部分位划分到寄存器，另一部分位的前导零数量用来更新寄存器。罕见的长零串提供规模信息，许多寄存器联合降低估算噪声。再次加入同一成员，哈希的结果与之前相同，寄存器不会因此继续增长。`PFCOUNT` 返回估计值。`PFMERGE` 按寄存器取最大值合并分片的摘要。

Redis 的标准误差约 0.81%，这是统计精度，不能当作每次的误差上界。稀疏表示可更小，稠密表示约 12 KiB 加少量对象开销。要判断某个成员是否存在、列出原值或精确删掉一项时，应采用保留成员的结构。

## Geo 把地点编码进有序集合 <a href="#geo" id="geo"></a>

`GEOADD` 将经纬度编码为可用于有序查找的 geohash 分数，把名称作为 ZSET 成员。经纬度网格的位交错使同一区域的点集中在一些分数区间。`GEOSEARCH` 先限定候选网格，再按距离、矩形等条件过滤。地点更新为同一个名称时是改这个成员的分数。它不保留旧轨迹。经纬度和单位的取值有命令约束，球面距离也可能和道路导航距离不同。

## 先按输出要求判断 <a href="#choosing" id="choosing"></a>

一个 Bitmap 能说“编号 17 是否出现”，但需要编号和位偏移的稳定映射。HyperLogLog 可以合并估计不同访客数，不能列出访客。Geo 在已有位置里返回范围候选，结果大小与当前分布、半径和请求限制共同相关。容量测试可结合 redis-cli `MEMORY USAGE` 记录实际字节，不能把三种结构用同一个每元素开销估算。

个人实验验证（Redis 7.2.17 空白单机）。在空 Bitmap 中只设置第 9 位，`STRLEN` 为 2，`BITCOUNT` 为 1。对同一个 HyperLogLog 依次写入 a、b、a，`PFCOUNT` 在这组输入上返回 2。`GEOADD` 后对键检查 `TYPE`，返回 zset。

## 官方参考 <a href="#references" id="references"></a>

* [Redis Bitmap](https://redis.io/docs/latest/develop/data-types/bitmaps/)
* [HyperLogLog](https://redis.io/docs/latest/develop/data-types/probabilistic/hyperloglogs/)
* [Redis 7.2.17 HyperLogLog 实现](https://github.com/redis/redis/blob/7.2.17/src/hyperloglog.c)
* [GEOADD](https://redis.io/docs/latest/commands/geoadd/)
* [GEOSEARCH](https://redis.io/docs/latest/commands/geosearch/)

返回 [本章导读](request-execution.md) · [知识地图](../overview.md)
