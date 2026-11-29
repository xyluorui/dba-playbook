# Nested Loop 与 BKA <a href="#concept-join" id="concept-join"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

相关术语：连接算法、NLJ、hash连接、哈希连接、join buffer、表连接、连接顺序

Nested Loop 用外表结果反复驱动内表。BKA 在这一逻辑上把多次索引访问组合为批次。

## 嵌套循环 <a href="#loop" id="loop"></a>

外表取一行，按该行的连接键初始化内表，读取所有匹配并生成结果，再处理下一条外表行。

带索引的内表查找可缩小每次范围，缺乏合适路径时可能反复执行较大扫描。

## 代价的放大 <a href="#multiplication" id="multiplication"></a>

外表产出数量决定内表循环次数，内表每次命中量决定输出规模。两个估算的偏差可以逐级放大。

左连接还要为无匹配外表行生成补 NULL 的结果。

## 批量键访问 <a href="#bka" id="bka"></a>

BKA 在 join buffer 收集外表行及探测键，通过 MRR 批量访问内表，再关联回各条外表记录。

重新组织读取改善局部性，缓冲和匹配管理增加内存与 CPU 工作。

## 算法选择 <a href="#comparison" id="comparison"></a>

索引条件、内外表规模和缓存状态影响 BKA 收益。它与 Hash Join 在是否依赖内表索引、维护什么中间状态上不同。

```mermaid
flowchart TB
  accTitle: Nested Loop、BKA 与 Hash Join
  accDescr: 三种算法得到同样的连接语义，组织内表访问或中间状态的方式不同。
  A["连接输入"] --> B["Nested Loop"]
  A --> C["BKA"]
  A --> D["Hash Join"]
  B --> E["外表逐行探测内表"]
  C --> F["一批键经 MRR 探测"]
  D --> G["一侧建表，另一侧探测"]
```

## 官方参考 <a href="#references" id="references"></a>

* [Nested Loop 连接算法](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/nested-loop-joins.html)
* [BKA 与 BNL](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/bnl-bka-optimization.html)
* [Multi-Range Read](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mrr-optimization.html)
* [Hash Join](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/hash-joins.html)
