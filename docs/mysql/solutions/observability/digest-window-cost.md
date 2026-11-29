# SQL Digest 与区间聚合

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 监控

SQL Digest 将结构相同、字面量不同的语句归为同类，便于按一类语句统计次数、耗时与处理行数。

## 归一化 <a href="#normalization" id="normalization"></a>

字面量被概括为参数标记，语句结构形成摘要。同一 digest 可能覆盖不同数据分布和参数规模。

## 累计汇总 <a href="#aggregation" id="aggregation"></a>

执行次数、总耗时、扫描行与返回行等累计值描述自统计起点以来的工作。区间行为应对同一条目做差。

## 次数与单次成本 <a href="#cost" id="cost"></a>

总耗时高可以来自执行频繁，也可以来自每次执行昂贵。窗口平均耗时由耗时增量除以次数增量计算。

## 统计边界 <a href="#identity" id="identity"></a>

实例重启、摘要表重置或条目替换会使前后样本失去可比性。相同 digest 也不必然对应相同执行计划与时延分布。

## 官方参考 <a href="#references" id="references"></a>

* [Performance Schema 如何生成摘要及样本](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-statement-digests.html)
* [语句汇总表的分组方式与列](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-statement-summary-tables.html)
