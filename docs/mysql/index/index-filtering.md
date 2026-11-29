# 覆盖索引、ICP 与 MRR <a href="#concept-icp-covering" id="concept-icp-covering"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 索引

相关术语：索引覆盖、索引下推、index condition pushdown、using index、using index condition、multi range read

二级索引访问可分为定位范围、检查索引条目和获取完整行。覆盖索引、ICP 和 MRR 分别优化这些步骤。

## 覆盖索引 <a href="#covering" id="covering"></a>

索引包含查询需要的列时，可直接提供投影和适用条件。覆盖是特定查询与索引的关系。

二级索引隐含的主键列也可参与覆盖，部分 MVCC 检查仍可能访问聚簇记录。

## 索引条件下推 <a href="#icp" id="icp"></a>

需要完整行时，ICP 让引擎先判断仅依赖索引列的适用条件。通过条件的条目才回表。

它减少回表候选，未必改变索引的扫描边界。Using index condition 是计划中的相应标志。

## 多范围读取 <a href="#mrr" id="mrr"></a>

MRR 缓存一批行定位符并按行位置重新安排读取，改善二级索引回表的局部性。

缓冲和排序会增加开销，因此是否选用由可用访问路径与成本共同决定。

## 机制关系 <a href="#comparison" id="comparison"></a>

覆盖访问尽量省去完整行读取，ICP 提前排除候选，MRR 调整仍需读取的行的访问顺序。BKA 可借助 MRR 批量处理连接探测。

```mermaid
flowchart TB
  accTitle: 覆盖索引、ICP 与 MRR
  accDescr: 覆盖访问可直接取得所需列。需要完整行时，ICP 可先过滤，MRR 则可重排行的读取次序。
  A["读到二级索引条目"] --> B{"查询是否覆盖？"}
  B -->|是| C["从条目取列"]
  B -->|否| D["可用时以 ICP 筛掉候选"]
  D --> E["可选 MRR 批量排序定位符"]
  E --> F["访问聚簇记录"]
```

## 官方参考 <a href="#references" id="references"></a>

* [索引条件下推](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/index-condition-pushdown-optimization.html)
* [Multi-Range Read](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mrr-optimization.html)
* [二级索引的主键扩展](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/index-extensions.html)
* [InnoDB 多版本机制](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-multi-versioning.html)
