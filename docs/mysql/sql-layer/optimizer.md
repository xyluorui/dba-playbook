# 优化器与成本模型

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

优化器在语义允许的候选方案中选择执行计划。它估算每条路径需要处理的行数与操作成本，再比较完整计划的总代价。

## 逻辑改写 <a href="#rewriting" id="rewriting"></a>

常量传播、条件化简、外连接简化、派生表合并和半连接变换都可能缩小后续搜索空间。每种变换都必须满足等价条件，保留 NULL、重复行和连接语义。

## 访问路径 <a href="#access" id="access"></a>

单表可选择全表扫描、索引扫描、等值访问和范围访问。索引列顺序、覆盖能力、回表开销以及排序需求共同影响代价。

连接优化还要决定表顺序和适用算法，尽量避免较大的中间结果反复驱动高成本访问。

## 行数与成本 <a href="#estimates" id="estimates"></a>

基数是某阶段预计产出的行数，选择率是过滤后保留的比例。统计信息描述表和索引规模、不同值数量与分布。

估计的 CPU、页读取、临时存储等成本用于比较候选。数据倾斜、列相关性或陈旧统计会导致估算偏差。

对于嵌套循环，外表预计产出量决定内表预计被调用多少次。单次索引查找虽便宜，调用次数很大时总代价仍可能高于另一种表序。优化器因此比较的是完整路径的累计工作。

## 输出执行计划 <a href="#plan" id="plan"></a>

计划确定访问顺序、索引、连接与其他算子。EXPLAIN 展示选择结果，Optimizer Trace 可以记录部分候选及其取舍。

Prepared Statement 的复用不等于所有参数值都使用永远固定的最优路径。

## 估算的边界 <a href="#limitations" id="limitations"></a>

计划代价用于方案比较，无法直接等同为毫秒。缓存、并发等待和存储状态会改变实际耗时，实际执行数据用于核对估算。

```mermaid
flowchart TB
  accTitle: 优化器选路
  accDescr: 保持语义的前提下，通过基数和成本比较选定执行计划。
A["查询结构"] --> B["等价改写"]
B --> C["候选索引、表序和算子"]
D["统计信息"] --> E["估算行数与代价"]
C --> E
E --> F["选择执行计划"]
```

保持语义的前提下，通过基数和成本比较选定执行计划。

## 官方参考 <a href="#references" id="references"></a>

* [SELECT 优化](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/select-optimization.html)
* [成本模型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/cost-model.html)
* [优化器跟踪](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/optimizer-tracing.html)
