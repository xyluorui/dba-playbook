# InnoDB 架构

内存、磁盘、后台线程及页的缓存、修改和恢复。

[查看 MySQL 8.0 官方 InnoDB 架构图](innodb-page-lifecycle.md#innodb-architecture)

## 概念目录

| 顺序 | 概念 | 内容 |
|------|------|------|
| 1 | [InnoDB 的内存、磁盘与后台线程](innodb-page-lifecycle.md) | InnoDB 是事务型存储引擎，以页为基本存储和缓存单位，以索引组织记录，通过日志、版本和锁维持事务语义。 |
| 2 | [Buffer Pool 与页面管理](buffer-pool-lru.md) | Buffer Pool 缓存 InnoDB 的数据页和索引页。它通过空闲、冷热与刷脏管理在有限内存中复用页框。 |
| 3 | [表空间、页结构与行格式](tablespaces-and-records.md) | InnoDB 将表记录存入索引页，页由表空间分配。行格式决定字段长度、NULL 信息和溢出数据如何编码。 |
| 4 | [脏页、LSN 与检查点](dirty-page-flushing.md) | 脏页是内存内容领先于磁盘的页。检查点记录恢复所需 redo 的起点，并协调旧 redo 空间的复用。 |
| 5 | [Change Buffer、自适应哈希与 Doublewrite](buffering-and-doublewrite.md) | 这三种 InnoDB 结构分别减少二级索引随机读取、加速热点查找，以及保护大页写入的完整性。 |
