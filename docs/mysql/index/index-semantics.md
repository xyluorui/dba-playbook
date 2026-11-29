# 主键、唯一索引与特殊索引

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 索引

索引的键内容、约束、方向和可见性决定其能表达哪些搜索和唯一性规则。

## 主键与唯一键 <a href="#keys" id="keys"></a>

主键要求所有键列非 NULL。UNIQUE 维护键值唯一，但一般允许多条含 NULL 的记录。

聚簇主键被二级索引用作行定位符，过宽的主键会放大多个索引条目。

## 前缀索引 <a href="#prefix" id="prefix"></a>

字符串前缀索引只保存指定前缀，缩小键长但可能保留更多候选。完整等值需继续验证全值。

唯一前缀索引约束前缀唯一，可能拒绝完整值不同但前缀相同的记录。

## 函数与降序索引 <a href="#functional" id="functional"></a>

8.0.13 起支持函数键部分，内部依赖隐藏的虚拟生成列。索引表达式限制和结果类型影响可用性。

8.0 支持实际降序存储与混合方向；5.7 接受 DESC 定义但忽略方向。

## 不可见、全文与空间索引 <a href="#visible" id="visible"></a>

不可见索引默认不参与优化器选路，仍被维护且继续执行唯一性检查。

FULLTEXT 组织词项到文档的关系，SPATIAL 使用空间结构缩小几何候选。它们的匹配语义与普通标量范围不同。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 聚簇与二级索引](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-index-types.html)
* [CREATE INDEX 键部分与表达式](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-index.html)
* [降序索引](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/descending-indexes.html)
* [不可见索引](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/invisible-indexes.html)
