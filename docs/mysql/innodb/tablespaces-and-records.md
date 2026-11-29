# 表空间、页结构与行格式

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

InnoDB 将表记录存入索引页，页由表空间分配。行格式决定字段长度、NULL 信息和溢出数据如何编码。

## 表空间、段、区、页 <a href="#allocation" id="allocation"></a>

表空间以 space ID 区分，其中页号定位单页。段按用途持有页与区，索引通常分别管理叶子和非叶子段。

默认 16 KiB 页下，一个 extent 为 1 MiB、含 64 页。独立表空间通常以 .ibd 存表及其索引，共享表空间可容纳多个对象。

## 数据页结构 <a href="#page-structure" id="page-structure"></a>

数据页有页头、记录区、空闲空间、页目录和校验信息。记录按键顺序组织为链，页目录按记录组提供定位槽。

页内查找先借助目录缩小范围，再在组内顺序比较。页分裂与合并维持树的空间分配和顺序。

## 行格式 <a href="#row-format" id="row-format"></a>

记录额外信息包括变长列长度、NULL 位图和记录头。聚簇记录还包含事务 ID、undo 指针，必要时有隐藏行 ID。

DYNAMIC 是 MySQL 8.0 默认行格式。行过宽时可将适用长字段完整外置并保留指针，COMPACT 对外置长字段还保留行内前缀。

## 溢出与空间复用 <a href="#overflow" id="overflow"></a>

实际是否外置取决于列内容、整行大小和页尺寸。读取外置字段需要额外页访问。

删除记录后，空间可以在页或表空间内部复用，文件长度是否缩小由表空间类型和重建等操作决定。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 文件空间管理](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-file-space.html)
* [InnoDB 表空间类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-tablespace.html)
* [InnoDB 行格式](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-row-format.html)
* [排序构建索引](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sorted-index-builds.html)
