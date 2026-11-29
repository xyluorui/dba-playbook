# 聚合、去重、物化与临时表 <a href="#concept-sort-and-temp" id="concept-sort-and-temp"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

相关术语：using filesort、using temporary、排序、临时表、materialization、物化、group by、分区、partition pruning

聚合维护分组状态，去重维护已见结果，物化保存子查询结果。内部临时表为这些中间状态提供存储。

## GROUP BY 与 DISTINCT <a href="#grouping" id="grouping"></a>

GROUP BY 按分组键累计聚合值，DISTINCT 按完整输出键消除重复。若索引提供有利顺序，部分策略可减少状态或跳过重复组。

MySQL 8.0 的 GROUP BY 不保证输出顺序，需要顺序时由 ORDER BY 指定。

## 派生表与 CTE <a href="#materialize" id="materialize"></a>

优化器可以将适用的派生表合并进外层，也可以先形成中间结果再访问。物化允许复用，代价是生成与保存结果。

可为物化结果建立临时索引，也可延迟到实际需要时生成。

## 内部临时表 <a href="#temp" id="temp"></a>

MySQL 8.0 默认内存引擎为 TempTable，8.0.16 起磁盘内部临时表采用 InnoDB。

8.0.28 起 tmp\_table\_size 限制单个 TempTable 内部表，共享分配还受 temptable\_max\_ram 等限制。内存与 mmap、磁盘路径具有不同资源开销。

## 分区裁剪 <a href="#pruning" id="pruning"></a>

分区裁剪根据谓词推导需要访问哪些分区。保留分区内部还需选择索引或扫描，裁剪和索引访问是两层判断。

```mermaid
flowchart TB
  accTitle: Filesort、内部临时表和分区裁剪
  accDescr: 裁剪分区减少输入，内部临时表保留中间结果，filesort 执行额外排序。这些算子可按实际计划组合。
  A["查询计划"] --> B["选数据范围 → 分区裁剪"]
  A --> C["保存中间结果 → TempTable"]
  A --> D["需要有序输出 → filesort"]
```

## 官方参考 <a href="#references" id="references"></a>

* [GROUP BY 优化](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-by-optimization.html)
* [聚合函数语义](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/aggregate-functions.html)
* [合并与物化](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/derived-table-optimization.html)
* [内部临时表](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/internal-temporary-tables.html)
