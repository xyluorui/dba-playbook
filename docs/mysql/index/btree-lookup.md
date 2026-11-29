# B+ Tree、聚簇索引与二级索引 <a href="#concept-btree" id="concept-btree"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 索引

相关术语：B树、B树索引、B+树、主键索引、二级索引、非聚簇索引、为什么用b+树

InnoDB 常规索引使用 B+ Tree。内页组织分隔键和子页指针，叶子有序存放索引条目。

## B+ Tree 的结构 <a href="#structure" id="structure"></a>

一个内部页可以容纳许多键和指针，较高扇出降低树高。查找从根页逐层缩小区间，到叶子完成精确定位。

叶子页按键顺序连接，范围读取可定位起点后连续访问。

## 聚簇索引 <a href="#clustered" id="clustered"></a>

聚簇叶子包含行数据。InnoDB 优先选择显式主键，缺省时选择首个所有键列均非 NULL 的唯一索引，否则生成隐藏行 ID。

一张表由一棵聚簇索引组织整行，主键选择会影响其他索引的定位信息。

## 二级索引与回表 <a href="#secondary" id="secondary"></a>

二级叶子保存索引键与定位聚簇记录所需主键。查询需要额外列时按主键访问聚簇树。

二级索引能提供全部所需列时可采用覆盖访问。MVCC 状态检查在某些条件下仍可能要求访问聚簇记录。

## 分裂与合并 <a href="#splits" id="splits"></a>

页面放不下新记录时可能重组或分裂，并向父页传播分隔变化。页面过稀时可尝试合并。

键分布决定写入集中还是分散，页缓存与并发页访问成本也会随之变化。

```mermaid
flowchart TB
  accTitle: B+ Tree、聚簇索引和回表
  accDescr: 二级索引条目的主键把两棵树连起来。需要额外列时，沿这个主键再查聚簇索引。图中只判断查询列是否覆盖。
  A["查二级索引内页"] --> B["二级索引叶子：索引键 + 主键"]
  B --> C{"需要额外列？"}
  C -->|需要| D["按主键找聚簇叶子"]
  C -->|不需要| E["覆盖访问"]
  D --> F["从聚簇记录取得完整行"]
```

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 聚簇与二级索引](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-index-types.html)
* [索引的页与填充结构](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-physical-structure.html)
* [多版本与二级索引的可见性检查](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-multi-versioning.html)
