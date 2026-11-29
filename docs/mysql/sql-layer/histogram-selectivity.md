# 统计信息、基数与选择率

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 索引

统计信息是优化器对数据规模和分布的摘要。基数估计决定执行计划中预计要处理多少行。

## 表与索引统计 <a href="#table-index" id="table-index"></a>

表行数、索引页数和不同键值数量帮助估算扫描及等值访问成本。InnoDB 的统计多来自采样，因而允许误差。

持久化统计使统计结果可以跨重启保留，自动或显式更新决定它何时反映数据变化。

## 选择率 <a href="#selectivity" id="selectivity"></a>

选择率表示条件保留下来的比例，预计输出可由输入行数与选择率组合得到。不同值数量高只能描述整体区分度，无法独自表达单个热门值。

## 直方图 <a href="#histogram" id="histogram"></a>

直方图按列保存值频率或分桶边界，用于估算某些条件的选择率。它能表达数据倾斜，但单列直方图无法完整描述多列之间的相关性。

直方图描述分布，不提供读取行的索引路径。相关列即使没有二级索引，也可能利用分布信息估算输出。

## 误差的传播 <a href="#limitations" id="limitations"></a>

上游低估输出会让内表探测、排序和物化的成本也被低估。统计采样、数据变更和谓词相关性都会影响估算质量。

## 官方参考 <a href="#references" id="references"></a>

* [优化器统计](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/optimizer-statistics.html)
* [InnoDB 持久化统计](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-persistent-stats.html)
