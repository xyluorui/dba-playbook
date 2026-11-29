# 执行计划与 EXPLAIN 字段 <a href="#concept-explain" id="concept-explain"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

相关术语：执行计划、explain analyze、type、key、filtered、rows、loops、优化器、基数估计

执行计划描述访问表的顺序、使用的索引和算子。EXPLAIN 展示估计，EXPLAIN ANALYZE 展示实际执行数据。

## 传统 EXPLAIN <a href="#fields" id="fields"></a>

type 描述访问方式，key 是选中的索引，ref 描述用于等值查找的来源，rows 是预计读取量，filtered 是预计保留比例。

Extra 描述额外机制。Using index 常表示覆盖访问，Using index condition 表示 ICP，Using filesort 表示需要额外排序。

## 树形执行计划 <a href="#tree" id="tree"></a>

TREE 体现父子算子的依赖。父节点从子节点读取输入，连接的内表可能被外表反复驱动。

## 实际执行数据 <a href="#actual" id="actual"></a>

EXPLAIN ANALYZE 从 8.0.18 起执行支持的语句。rows 通常是每轮平均输出，loops 是执行轮数，time 描述首行和该轮完成的平均时间。

父算子时间包含子算子的工作，因此多个层级的时间不能直接求和。

## 估计与实际的关系 <a href="#interpretation" id="interpretation"></a>

行数与循环相乘能估算总产出，但输出行数与扫描行数仍需按算子语义区分。计划解释了访问策略，锁等待与网络回包等还可能影响端到端时间。

```mermaid
flowchart TB
  accTitle: EXPLAIN、rows 与 loops
  accDescr: 从估算走到实际，再找出行数或循环次数最早放大的位置。
  A["EXPLAIN：选路和估算"] --> B["EXPLAIN ANALYZE：实测行数和 loops"]
  B --> C["对照预估与实际"]
  C --> D["定位偏差或重复探测的算子"]
```

## 官方参考 <a href="#references" id="references"></a>

* [EXPLAIN ANALYZE 迭代器统计](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/explain.html)
* [嵌套循环连接算法](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/nested-loop-joins.html)
