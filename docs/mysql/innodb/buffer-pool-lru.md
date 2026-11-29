# Buffer Pool 与页面管理 <a href="#concept-buffer-pool" id="concept-buffer-pool"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 内存

相关术语：bufferpool、缓存池、冷热页、free list、flush list、page cleaner、刷脏、缓冲池

Buffer Pool 缓存 InnoDB 的数据页和索引页。它通过空闲、冷热与刷脏管理在有限内存中复用页框。

## 页缓存与缺页 <a href="#page" id="page"></a>

索引访问先根据页号查找缓存。命中时直接使用已有页，缺页则准备空闲页框并读取存储。

一次 SQL 可访问多个索引层级和多条记录。物理读量由需要的页、驻留情况和扫描范围决定。

## 三条管理链 <a href="#lists" id="lists"></a>

Free List 管理可分配页框，LRU List 管理驻留页的替换顺序，Flush List 管理待刷新的脏页。

一页可以同时出现在 LRU 与 Flush List，冷热和脏净是两个独立属性。

## Midpoint Insertion <a href="#lru" id="lru"></a>

LRU 分为 young 与 old。新读入页通常进入 old 区中点附近，满足访问条件后晋升 young，以降低顺序扫描或预读造成的缓存污染。

热点被反复访问可留在较热位置，长期未访问的页逐渐成为替换候选。

## 替换脏页 <a href="#eviction" id="eviction"></a>

干净页符合条件时可以直接复用。脏页要先按 WAL 要求写回，仍被使用或固定的页也不能随意淘汰。

因此读命中率、空闲页数量和刷脏进度要作为不同性质理解。

```mermaid
flowchart TB
  accTitle: Buffer Pool、脏页与 LRU
  accDescr: 查询是否命中页缓存与脏页是否需要写回，都可以沿这条路径解释。
  A["按索引定位一页"] --> B{"缓冲池已有此页？"}
  B -->|无| C["读入页框，进入 LRU old 区"]
  B -->|有| D["访问页"]
  C --> D
  D -->|满足晋升条件| E["进入 young 区"]
  D -->|页被修改| F["进入 Flush List，等待刷脏"]
```

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB Buffer Pool 与 midpoint insertion](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-buffer-pool.html)
* [扫描抗性、首次访问时间和 old 区比例](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-performance-midpoint_insertion.html)
* [INNODB\_BUFFER\_POOL\_STATS 计数含义](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/information-schema-innodb-buffer-pool-stats-table.html)
