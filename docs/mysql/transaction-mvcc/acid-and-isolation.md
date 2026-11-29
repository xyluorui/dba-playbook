# 隔离级别与并发异常 <a href="#concept-isolation" id="concept-isolation"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 事务

相关术语：ACID、事务隔离、脏读、幻读、不可重复读、RR、RC、读已提交、可重复读、串行化

隔离级别定义并发事务可观察到的数据以及访问需要的同步程度。InnoDB 结合 MVCC 和锁实现不同级别。

## 并发读写异常 <a href="#anomalies" id="anomalies"></a>

脏读读取另一个事务尚未提交的值，不可重复读在同一事务中重复读既有行得到变化，幻读强调同一谓词的匹配集合变化。

丢失更新与写偏斜涉及并发写入或跨行不变量，仅知道读异常列表无法推导所有业务规则是否安全。

## 读未提交与读已提交 <a href="#ru-rc" id="ru-rc"></a>

READ UNCOMMITTED 的普通读允许读取未提交修改，写入仍受锁协调。

READ COMMITTED 每次一致性读建立新视图，下一条语句可看见前一条开始后已提交的数据。一般记录访问较少用间隙锁，外键和重复键检查仍有例外。

## 可重复读 <a href="#rr" id="rr"></a>

REPEATABLE READ 是 MySQL 8.0 默认级别。普通一致性读通常复用第一次读取建立的视图。

锁定读与写入使用当前访问路径，范围锁定通常以 Next-Key 保护相关区间。混用两种读法可能看到不同版本。

## 串行化 <a href="#serializable" id="serializable"></a>

SERIALIZABLE 在显式事务或关闭自动提交时，通常将普通 SELECT 转为共享锁定读。单条自动提交只读语句可使用一致性读。

更强的访问同步会增加等待与冲突，应用仍需处理死锁和事务重试。

```mermaid
flowchart TB
  accTitle: 四种隔离级别与读异常
  accDescr: 两次读取使用哪份视图，取决于隔离级别和读法。
  A["A 普通读到 10"] --> B["B 把值改为 20 并提交"]
  B --> C["A 再次查询"]
  C -->|RC 普通读| D["新视图 → 20"]
  C -->|RR 普通读| E["原视图 → 10"]
  C -->|A 锁定读| F["取可锁定的新值 → 20"]
```

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 与 ACID](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysql-acid.html)
* [隔离级别](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-transaction-isolation-levels.html)
* [一致性非锁定读](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-consistent-read.html)
* [锁定读](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-locking-reads.html)
