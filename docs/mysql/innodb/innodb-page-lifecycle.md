# InnoDB 的内存、磁盘与后台线程

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

InnoDB 是事务型存储引擎，以页为基本存储和缓存单位，以索引组织记录，通过日志、版本和锁维持事务语义。

## InnoDB 架构图 <a href="#innodb-architecture" id="innodb-architecture"></a>

![InnoDB 架构图：内存中有 Buffer Pool、Change Buffer、自适应哈希索引和 Log Buffer；磁盘上有表空间、redo 日志和 Doublewrite 文件。](../../.gitbook/assets/innodb-architecture-8-0.png)

InnoDB 的内存与磁盘结构。图源：[《MySQL 8.0 参考手册》图 17.1](https://dev.mysql.com/doc/refman/8.0/en/innodb-architecture.html)。

## 内存结构 <a href="#memory" id="memory"></a>

Buffer Pool 缓存数据与索引页，Log Buffer 暂存 redo。Change Buffer 对适用的二级索引变更做延后合并，自适应哈希为热点访问建立辅助查找路径。

同一份数据可以同时有内存页与磁盘页，内存页修改后成为脏页。

## 磁盘结构 <a href="#disk" id="disk"></a>

表空间存放数据页、索引页等对象，undo 表空间保存事务撤销和版本信息。redo 文件记录重做所需的变化，Doublewrite 保存可用于修复部分写的完整页。

binlog 属于 Server，InnoDB 通过提交协议与它协调。

## 后台线程 <a href="#threads" id="threads"></a>

Page Cleaner 推进刷脏，I/O 线程处理相应存储 I/O，Purge 清理不再被回滚和读视图依赖的历史。

后台任务把昂贵工作分散到前台提交之外，但空闲页不足或 redo 空间不足时，前台仍可能等待。

## 读写的衔接 <a href="#read-write" id="read-write"></a>

读取先查缓冲池，缺页时从表空间加载。修改驻留页时生成 undo 和 redo，提交按日志策略确认，数据页随后刷回。

这种设计利用页缓存与批量写入降低随机 I/O，同时依赖 WAL 保证恢复能力。

## 官方参考 <a href="#references" id="references"></a>

* [Buffer Pool 与 LRU 管理](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-buffer-pool.html)
* [表空间类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-tablespace.html)
* [行格式与页外存储](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-row-format.html)
* [Change Buffer 的适用条件](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-change-buffer.html)
