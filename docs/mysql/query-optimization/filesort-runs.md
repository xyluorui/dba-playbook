# 排序、Filesort 与归并

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

排序算子按 ORDER BY 定义的键建立结果顺序。Filesort 表示需要独立排序过程，其工作可以在内存或临时存储中完成。

## 索引顺序 <a href="#ordering" id="ordering"></a>

索引能提供所需顺序时可省去相应排序。联合键的常量前缀、方向、连接顺序和过滤条件决定这种顺序是否可直接使用。

## 排序缓冲 <a href="#buffer" id="buffer"></a>

Filesort 收集排序键及用于取得输出列的信息，缓冲内排序后输出。每个排序条目的宽度影响同样空间能容纳多少候选。

## 排序段与归并 <a href="#merge" id="merge"></a>

输入超出可用缓冲时，可以把有序段写入临时存储，再进行多路归并。段数、条目宽度和归并轮数共同影响 I/O。

## Top-N <a href="#top-n" id="top-n"></a>

有 LIMIT 时，适用计划可以只维护当前最优 N 个候选，减少保存与最终排序的状态。

是否仍需读取全部输入取决于能否从访问顺序确定其余候选不可能更优。

## 官方参考 <a href="#references" id="references"></a>

* [ORDER BY 优化、filesort 与跟踪字段](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/order-by-optimization.html)
* [LIMIT 的优化机会](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/limit-optimization.html)
