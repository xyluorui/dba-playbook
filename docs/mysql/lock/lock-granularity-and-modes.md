# 共享锁、排他锁、意向锁与自增锁

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 锁

锁模式决定访问兼容性，锁粒度决定保护对象。InnoDB 通过表级意向与行级锁配合完成多粒度协调。

## 记录上的 S/X <a href="#record" id="record"></a>

同一索引记录上的多个 S 可以共存，X 会与其他事务的 S、X 冲突。FOR SHARE 和 FOR UPDATE 分别请求适用的共享与排他保护。

## IS 与 IX <a href="#intention" id="intention"></a>

IS 表示打算取得行 S，IX 表示打算取得行 X。多个事务可共同持有同表 IX，再对各自行记录取锁。

整表 S 与 IX 冲突，整表 X 与 IS、IX 等冲突，整表锁无需逐行扫描就能知道存在冲突的行级意图。

## AUTO-INC <a href="#auto-inc" id="auto-inc"></a>

自增同步管理编号分配。MySQL 8.0 默认 innodb\_autoinc\_lock\_mode=2，允许并发语句的编号交错。

模式 1 对某些批量插入使用到语句结束的 AUTO-INC 表锁，已知行数的普通插入可以使用更短的同步。回滚可能消耗已分配编号。

## MDL 与数据锁 <a href="#metadata" id="metadata"></a>

MDL 保护表定义，行锁保护索引内容。一笔只执行 SELECT 的长事务也可能因持有 MDL 阻挡 DDL。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 锁类型与兼容性](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-locking.html)
* [自增锁模式](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-auto-increment-handling.html)
* [元数据锁](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/metadata-locking.html)
* [行锁与等待可观测表](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-data-locks-table.html)
