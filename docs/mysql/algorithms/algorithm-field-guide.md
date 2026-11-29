# 查询算法的分类与执行语义

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

查询算法把关系运算落实成查找、组合、排序与状态维护。输入、输出语义和中间状态决定算法适用范围。

## 查找算法 <a href="#lookup" id="lookup"></a>

B+ Tree 提供有序范围，Hash 提供按键探测。联合索引的有序关系还能支持部分排序、分组和提前停止。

## 连接算法 <a href="#joins" id="joins"></a>

Nested Loop 对每条外表结果访问内表，BKA 将一批索引探测组合，Hash Join 用一侧建表、另一侧探测。

内连接保留所有匹配对，外连接还需保留不匹配侧的行及 NULL 补齐。

## 半连接与反连接 <a href="#existence" id="existence"></a>

半连接只关心某个外表行是否存在匹配，匹配次数不会复制外表结果。反连接表达无匹配时保留。

NULL 和子查询形态会影响等价变换的条件。

## 排序、聚合与物化 <a href="#state" id="state"></a>

排序维护顺序，聚合维护每组统计，物化保存子计划结果。它们可能消费大量输入后才输出首行。

## 工作量 <a href="#costs" id="costs"></a>

算法成本由输入规模、键分布、循环次数、条目宽度和内存可用量共同决定。只看最终返回行数无法表达中间工作。

## 官方参考 <a href="#references" id="references"></a>

* [Buffer Pool 的组织与预取](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-buffer-pool.html)
* [InnoDB 多版本与清除](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-multi-versioning.html)
* [索引锁与 next-key 锁](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-locking.html)
* [Doublewrite 保护的故障边界](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-doublewrite-buffer.html)
