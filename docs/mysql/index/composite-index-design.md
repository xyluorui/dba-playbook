# 索引的作用、分类与设计原理

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 索引

索引是按键组织的数据结构，用空间和写入维护成本换取更小的查询范围、可复用的顺序和约束检查能力。

## 三种主要用途 <a href="#purposes" id="purposes"></a>

查找时用键缩小候选范围，排序和分组时利用已有顺序，唯一索引维护规定的键值唯一性。

索引增加写入时要维护的结构，索引页也占用缓存与磁盘。

## 分类维度 <a href="#classifications" id="classifications"></a>

聚簇与二级描述行数据的物理组织关系。主键、唯一和普通描述约束语义。联合、前缀、表达式描述键包含哪些内容。

一个索引可以同时是联合、唯一、降序或不可见，分类维度可以组合。

## 键顺序 <a href="#key-order" id="key-order"></a>

联合索引按整个键的字典序排列。固定左侧列可使右侧列形成连续范围，排序需求也受列方向和常量前缀影响。

条件能用于构造边界、能在索引中过滤、能提供输出列，是三个独立能力。

## 设计中的取舍 <a href="#costs" id="costs"></a>

宽键增加每页条目大小并可能提高树高。多个重复索引增加更新、分裂和日志工作。

选择索引需要考虑实际谓词、返回列、顺序和写入频率，优化器仍会按成本比较候选路径。

## 官方参考 <a href="#references" id="references"></a>

* [聚簇索引的选择及二级索引内容](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-index-types.html)
* [复合索引与列顺序](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/multiple-column-indexes.html)
* [范围提取与 Skip Scan](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/range-optimization.html)
* [索引类型和函数键限制](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-index.html)
