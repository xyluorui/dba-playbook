# 记录锁、间隙锁与 Next-Key Lock <a href="#concept-next-key" id="concept-next-key"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 锁

相关术语：行锁、临键锁、gap lock、record lock、插入意向、间隙锁、防幻读

记录锁保护已有索引条目，间隙锁约束向索引区间插入，Next-Key 是记录及其前一段间隙的组合。

## Record Lock <a href="#record" id="record"></a>

锁落在索引记录上。完整匹配已有唯一键时通常只需要记录锁，二级索引锁定还可能涉及对应聚簇记录。

## Gap Lock <a href="#gap" id="gap"></a>

两个相邻记录之间，以及边界记录之外，都可以形成间隙。间隙锁主要阻止新插入，多个事务的这类锁通常可以共存。

## Next-Key 区间 <a href="#next-key" id="next-key"></a>

键为 10、20 时，20 对应普通 Next-Key 区间为 (10,20\]。索引还有代表大于最大键边界的 supremum 伪记录。

范围锁定可保护扫描结果及潜在匹配位置，减少并发插入改变集合的机会。

## 插入意向与边界 <a href="#insertion" id="insertion"></a>

插入意向表示向某个间隙位置插入。不同插入位置之间可并行，与阻止该间隙插入的已有锁仍会冲突。

实际锁范围取决于隔离级别、索引唯一性、匹配是否存在、谓词边界和引擎扫描实现。

```mermaid
flowchart TB
  accTitle: 记录锁、间隙锁和 Next-Key
  accDescr: 相邻键是 10 和 20 时，20 对应的普通 Next-Key Lock 同时保护前一段间隙和右端记录。
  A["Next-Key Lock  (10, 20]"] --> B["Gap Lock  (10, 20)"]
  A --> C["Record Lock  {20}"]
  B --> D["阻止向间隙插入 15"]
  C --> E["保护已存在的键 20"]
```

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB record、gap、next-key 与插入意向锁](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-locking.html)
* [不同 SQL 与索引搜索的加锁方式](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-locks-set.html)
* [用 next-key 避免幻行](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-next-key-locking.html)
