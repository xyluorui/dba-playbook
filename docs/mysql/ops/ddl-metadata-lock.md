# MDL、在线 DDL 与变更算法 <a href="#concept-mdl" id="concept-mdl"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 锁

相关术语：MDL、online ddl、instant、inplace、copy、alter table、长事务

MDL 保证表定义在使用过程中有效。在线 DDL 允许某些改表阶段并行读写，切换元数据仍需要相应锁。

## 元数据锁 <a href="#mdl" id="mdl"></a>

查询和 DML 获取适用的 MDL，显式事务可持有到结束。DDL 申请的更强模式与已有使用者冲突，因而可能等待。

等待中的 DDL 还可能影响后续新请求的排队。

## COPY、INPLACE、INSTANT <a href="#algorithms" id="algorithms"></a>

COPY 建新表并拷贝数据。INPLACE 由引擎原位处理，但部分操作仍重建表。INSTANT 在支持条件下主要记录元数据变化，省去整行重写。

算法名称与是否允许并发 DML 是两个需要分别确认的属性。

## 版本能力 <a href="#versions" id="versions"></a>

8.0.12 起部分 ADD COLUMN 支持 INSTANT，8.0.29 扩展到更多列位置与操作，具体仍受表特征及小版本限制。

## 原子性与提交 <a href="#atomic" id="atomic"></a>

支持的 InnoDB DDL 可将引擎、字典和 binlog 变化作为一个原子操作。大多数 DDL 仍隐式提交，ROLLBACK 不能撤销已完成变更。

```mermaid
flowchart TB
  accTitle: 元数据锁和在线 DDL
  accDescr: 普通 SELECT 取得的元数据锁，可能比这条查询的执行时间长得多。
  A["A 在显式事务内 SELECT"] --> B["A 持有表的 MDL"]
  B --> C["B 执行 ALTER TABLE，等待更强 MDL"]
  C --> D["A 结束事务，释放 MDL"]
  D --> E["B 获取所需 MDL，继续变更"]
```

## 官方参考 <a href="#references" id="references"></a>

* [元数据锁的获取、优先级与释放](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/metadata-locking.html)
* [metadata\_locks 的状态字段](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-metadata-locks-table.html)
* [InnoDB 在线 DDL 的并发行为](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-online-ddl-performance.html)
