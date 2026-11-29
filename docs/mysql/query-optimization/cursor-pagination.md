# 分页、LIMIT 与有序访问

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

分页是从定义好的结果顺序中取一段。OFFSET 按位置跳过记录，Keyset Pagination 按上次边界继续搜索。

## 确定顺序 <a href="#stable-order" id="stable-order"></a>

分页排序需要可以消除并列歧义的键。若只按非唯一时间排序，同一时间下各行的相对位置可能不稳定。

加入主键作为次序键可定义稳定的全序。

## OFFSET <a href="#offset" id="offset"></a>

LIMIT offset,count 通常要先取得并跳过 offset 条，再输出 count 条。高偏移可能保留很少结果却处理大量前缀。

覆盖访问和延后取得完整行可以减少部分代价，不能改变按位置跳过前缀的基本语义。

## 游标边界 <a href="#cursor" id="cursor"></a>

Keyset 把最后一条的排序键作为下一页条件，利用联合索引定位后续范围。混合升降序需要按各键方向展开严格边界。

它适合连续翻页，任意跳到第 N 页需要额外定位信息。

## 并发数据变化 <a href="#concurrency" id="concurrency"></a>

多请求使用不同快照时，插入、删除和排序键更新会改变结果。稳定排序减少歧义，固定快照才约束跨页的同一数据时点。

## 官方参考 <a href="#references" id="references"></a>

* [LIMIT 与排序相同值的非确定性](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/limit-optimization.html)
* [行构造器优化与范围访问](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/row-constructor-optimization.html)
