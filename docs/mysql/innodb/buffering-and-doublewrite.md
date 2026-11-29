# Change Buffer、自适应哈希与 Doublewrite <a href="#concept-change-buffer" id="concept-change-buffer"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

相关术语：change buffer、插入缓冲、AHI、adaptive hash index、torn page、双写缓冲

这三种 InnoDB 结构分别减少二级索引随机读取、加速热点查找，以及保护大页写入的完整性。

## Change Buffer <a href="#change-buffer" id="change-buffer"></a>

符合条件的二级索引页未驻留时，可先把变更登记在缓冲结构，待该页读入或后台处理时合并。

需要立即完成唯一性判断的常规唯一索引写入不走这条延后路径。最终合并仍会发生，因此收益取决于随机读节省与合并成本。

MySQL 8.0 的默认 innodb\_change\_buffering 为 all，8.4 改为 none。运行值可用 SHOW VARIABLES LIKE 'innodb\_change\_buffering' 核实。

## 自适应哈希索引 <a href="#ahi" id="ahi"></a>

InnoDB 根据重复访问模式为缓存中的索引页建立键前缀到记录的哈希路径，命中时减少树查找。

建表、维护和并发保护都有成本，失配或不适用的访问仍走 B+ Tree。

## Doublewrite <a href="#doublewrite" id="doublewrite"></a>

写最终表空间前，先保存完整页副本。若崩溃导致部分写，可从完整副本恢复页面，再应用 redo。

8.0.20 起使用独立 Doublewrite 文件。检测模式与能够修复页面的模式具有不同保证。

## 相互关系 <a href="#cooperation" id="cooperation"></a>

Change Buffer 管待合并的索引修改，自适应哈希是可重建的内存加速结构，Doublewrite 为崩溃恢复提供完整页基础。它们不替代 Buffer Pool、索引和事务日志。

```mermaid
flowchart TB
  accTitle: Change Buffer、自适应哈希和 Doublewrite
  accDescr: 三种机制处理的对象分别是二级索引变更、热点索引查找和完整数据页。
  A["InnoDB 读写路径"] --> B["Change Buffer<br/>暂记二级索引变更"]
  A --> C["自适应哈希<br/>加速热点等值查找"]
  A --> D["Doublewrite<br/>保存完整页副本"]
```

## 官方参考 <a href="#references" id="references"></a>

* [Change Buffer](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-change-buffer.html)
* [Adaptive Hash Index](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-adaptive-hash.html)
* [Doublewrite Buffer](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-doublewrite-buffer.html)
* [InnoDB 配置参数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-parameters.html)
