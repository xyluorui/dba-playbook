# 查询执行的成本与优化原理

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

查询优化通过减少必须访问、计算、暂存和传输的数据，降低执行成本，同时保持结果语义。

## 成本的组成 <a href="#cost" id="cost"></a>

扫描消耗页访问与记录比较，回表增加聚簇读取，连接可能扩大中间结果，排序和聚合需要状态，返回结果还要序列化和传输。

CPU、内存、I/O 和并发等待会在不同查询中占主导。

## 减少输入 <a href="#input" id="input"></a>

可索引条件和合适的键顺序减少候选，覆盖和 ICP 减少完整行访问，分区裁剪排除不可能匹配的分区。

谓词改写需要保留类型、NULL、时间边界和排序规则语义。

## 减少中间结果 <a href="#intermediate" id="intermediate"></a>

连接顺序、半连接、派生表合并和条件下推决定何时缩小数据。较大的中间集会放大后续排序、物化和重复探测。

## 输出与提前结束 <a href="#output" id="output"></a>

当访问路径已经提供正确顺序时，LIMIT 可让引擎较早停止。仍需全量聚合或排序时，少量输出并不意味着少量输入。

## 计划与真实成本 <a href="#plan" id="plan"></a>

优化器以统计估算选择计划，实际数据分布和缓存状态决定真实代价。EXPLAIN 描述方案，实际行数和循环用于核对其工作量。

## 官方参考 <a href="#references" id="references"></a>

* [指纹统计与汇总字段](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-statement-summary-tables.html)
* [EXPLAIN ANALYZE 的执行与输出](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/explain.html)
* [LIMIT 与并列排序键](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/limit-optimization.html)
* [Hash Join 的适用范围和版本变化](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/hash-joins.html)
