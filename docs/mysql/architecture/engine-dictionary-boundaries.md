# 存储引擎、数据字典与原子 DDL

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

存储引擎管理表的数据与访问方式，数据字典记录表、列、索引等对象的定义。二者通过 Server 的对象管理和引擎接口协作。

## 存储引擎 <a href="#engines" id="engines"></a>

InnoDB 支持事务、MVCC、行级锁和外键。MyISAM 采用表锁且数据修改不参与事务回滚。MEMORY 将行放在内存中，进程重启后行数据消失。

MySQL 以表为单位选择引擎。混合引擎事务的回滚效果由各表的能力决定。

## 事务数据字典 <a href="#dictionary" id="dictionary"></a>

MySQL 8.0 将字典信息放入由 InnoDB 管理的事务表，取代 5.7 中的 .frm 文件。字典描述对象，用户表的行由各自的引擎保存。

INFORMATION\_SCHEMA 提供字典和系统信息的查询视图，SHOW CREATE TABLE 提供可读的定义。

## 原子 DDL <a href="#atomic-ddl" id="atomic-ddl"></a>

支持原子 DDL 的操作把字典更改、引擎操作和 binlog 记录协调成一个整体。崩溃恢复时完成或清理相应操作，避免定义与引擎文件停在不一致状态。

## DDL 的提交语义 <a href="#commit" id="commit"></a>

原子 DDL 约束单条 DDL 的结果。大多数 DDL 仍会隐式提交当前事务，后续 ROLLBACK 无法撤销已完成的建表或改表。

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0 存储引擎](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/storage-engines.html)
* [MySQL 8.0 数据字典](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/data-dictionary.html)
* [原子 DDL](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/atomic-ddl.html)
* [隐式提交语句](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/implicit-commit.html)
