# 锁的分类与并发控制

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 锁

锁通过限制并发访问，保护记录、索引间隙、表结构和全局状态。理解锁需要同时确定对象、范围、模式与持有时间。

## 锁定对象 <a href="#levels" id="levels"></a>

Server 的 MDL 保护元数据，全局读锁协调全局写入边界，InnoDB 的表锁和索引记录锁保护引擎数据访问。

记录锁、间隙锁与 Next-Key 对应不同索引范围，意向锁在表级表达行级取锁意图。

## S 与 X <a href="#modes" id="modes"></a>

共享 S 允许其他相容共享访问，排他 X 与其他事务在同对象上的冲突访问互斥。

兼容性必须在同类对象和模式间比较。间隙锁的相容规则与普通记录 S/X 不同。

## 获取与释放 <a href="#duration" id="duration"></a>

锁定读和写入按执行路径获取需要的锁，通常持有到事务结束。部分语句或隔离级别会更早释放不需要的记录锁。

普通一致性读主要通过版本选择完成读取，仍需要取得表定义等元数据保护。

## 乐观与悲观并发控制 <a href="#optimistic" id="optimistic"></a>

悲观方式先锁定依赖数据再计算，乐观方式使用版本或条件更新检测冲突。

乐观方式落到数据库执行写入时仍要获取引擎锁，检查受影响行数是协议的一部分。

## 官方参考 <a href="#references" id="references"></a>

* [记录、间隙、next-key 和意向锁](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-locking.html)
* [不同语句的加锁规则](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-locks-set.html)
* [数据锁等待视图的字段](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sys-innodb-lock-waits.html)
* [表元数据锁等待视图](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sys-schema-table-lock-waits.html)
