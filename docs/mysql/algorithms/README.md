# 查询算法

连接、存在性判断和中间状态的算法原理。

## 概念目录

| 顺序 | 概念 | 内容 |
|------|------|------|
| 1 | [查询算法的分类与执行语义](algorithm-field-guide.md) | 查询算法把关系运算落实成查找、组合、排序与状态维护。输入、输出语义和中间状态决定算法适用范围。 |
| 2 | [Nested Loop 与 BKA](nested-loop-and-bka.md) | Nested Loop 用外表结果反复驱动内表。BKA 在这一逻辑上把多次索引访问组合为批次。 |
| 3 | [Hash Join 的构建与探测](hash-join-build-probe.md) | Hash Join 将一侧输入按连接键建哈希表，另一侧计算键并探测候选，避免逐个外表记录重复访问内表。 |
| 4 | [半连接、反连接与 FirstMatch](semijoin-firstmatch.md) | 半连接对每条外表行仅判断匹配是否存在，反连接判断匹配是否不存在。它们直接表达存在性语义。 |
