# Change Buffer <a href="#change-buffer" id="change-buffer"></a>

InnoDB在Buffer Pool中开辟了一块内存，用来存储变更记录，用来缓存写操作到内存，就是Change Buffer。

MySQL使用它的**目的**是降低写操作的磁盘IO，提升数据库性能。

当用户执行SQL对非唯一索引进行更改时，如果索引对应的数据页不在缓存中时，InnoDB不会直接加载磁盘数据到缓存数据页中，而是缓存对这些更改操作(buffer changes)。

缓存区的更改操作会在磁盘数据被其它读操作加载到缓存中时合并(Merge)到对应的缓存数据页中。


Change Buffer的执行过程可以分为以下几个步骤：

**1. 更改暂存：**

当一个非主键索引的记录被更新或删除时，这些更改操作首先被暂存到Change Buffer中。Change Buffer使用特定的数据结构来记录更改操作的相关信息，如更改类型（插入、更新或删除）、更改的数据页地址以及更改的内容。

**2. 合并更改：**

当数据页从磁盘上读取到内存中时，Change Buffer中的相关信息会被用来合并这些更改。这意味着，当从非主键索引页读取数据时，如果有相关的更改操作被暂存在Change Buffer中，这些更改会立即被应用到该页上。这样，读取的数据就包含了最新的更改，确保了数据的一致性。

**3. 刷新到磁盘：**

虽然Change Buffer中的更改操作是暂存的，但它们最终还是需要被刷新到磁盘上以保持数据的一致性。在合适的时机，InnoDB会将Change Buffer中的更改操作写入到磁盘上的重做日志中。这一步是必要的，因为如果突然的系统故障或崩溃发生，这些未写回磁盘的更改可能会丢失。

**4. 清理过程：**

随着时间的推移，Change Buffer中的数据可能会老化或不再需要。为了保持Change Buffer的使用效率，InnoDB会定期执行清理过程，移除那些已经过时或不再需要的更改操作信息。

**当我们要更新一条普通索引记录的时候：**

1. 如果这条记录在内存中，那么直接更新内存
2. 如果该记录没有在内存中，那么就需要更新change buffer
3. 更新完 change buffer 之后，MySQL会在redo log中记录下change buffer 的修改
4. 事务就算完成了，后续binlog落盘，redo log commit
5. 当需要读取不在内存中的记录时，会将该数据页从磁盘加载到内存，然后应用change buffer中的修改，也就是merge操作


# 自适应哈希索引 <a href="#ahi" id="ahi"></a>

InnoDB 根据重复访问模式为缓存中的索引页建立键前缀到记录的哈希路径，命中时减少树查找。

建表、维护和并发保护都有成本，失配或不适用的访问仍走 B+ Tree。

# Doublewrite <a href="#doublewrite" id="doublewrite"></a>


## 为什么需要Doublewrite

1. 部分页写入问题，MySQL一般每页大小16KB，操作系统一般

Doublewrite Buffer 的设计目标可以总结为以下几点：

1. **保证数据完整性**：确保即使发生部分写问题，数据库也能恢复到一个一致的状态。
2. **支持崩溃恢复**：在数据库重启时，能够检测并修复损坏的页面。
3. **最小化性能开销**：在保证可靠性的同时，尽量减少对写性能的影响。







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
