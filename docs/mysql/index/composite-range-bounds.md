# 联合索引与最左前缀 <a href="#concept-composite-index" id="concept-composite-index"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 索引

相关术语：联合索引、复合索引、最左匹配、范围查询、索引失效、索引列顺序

联合索引把多列组合为一个有序键。最左前缀说明从左起的键段如何帮助限定连续扫描区间。

## 字典序 <a href="#ordering" id="ordering"></a>

索引 (a,b,c) 先按 a 排，相同 a 再按 b，相同 b 再按 c。固定 a 和 b 后，c 的值在对应范围内连续。

跳过中间列时，后面的列通常不能形成一段单一的连续边界。

## 等值与范围 <a href="#ranges" id="ranges"></a>

等值前缀可继续向后构造范围。某一列使用范围后，后面的列是否还能收紧端点，要按具体条件与区间构造规则判断。

“能否参与边界”和“能否用于过滤”分别影响扫描条目数与回表候选数。

## 谓词的可索引性 <a href="#predicates" id="predicates"></a>

可索引谓词能够按键顺序表示为搜索区间。列上的函数、类型转换、字符集与排序规则都可能改变可用路径。

对表达式建立相应函数索引时，需要表达式及类型满足匹配规则。

## 多区间与特殊访问 <a href="#exceptions" id="exceptions"></a>

IN 等条件可能展开成多个区间。Skip Scan 等优化在满足条件时可处理缺少某些前缀约束的访问。

索引物理顺序由定义决定，WHERE 中 AND 条件的书写顺序通常不改变它。

```mermaid
flowchart TB
  accTitle: 联合索引与最左前缀
  accDescr: a 固定后，b 的范围包含多个 b 值。需要的 c 散在各个 b 值对应的组内。
  A["索引按 (a, b, c) 排序"] --> B["a = 7：固定第一段键"]
  B --> C["b 为范围：扫描连续键区间"]
  C --> D["在候选索引条目上检查 c"]
```

## 官方参考 <a href="#references" id="references"></a>

* [多列索引的范围构造与范围提取](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/range-optimization.html)
* [Index Condition Pushdown 适用条件与限制](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/index-condition-pushdown-optimization.html)
* [多个列组成的索引](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/multiple-column-indexes.html)
