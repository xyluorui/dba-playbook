# MVCC、Read View 与可见性算法 <a href="#concept-mvcc" id="concept-mvcc"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 字段名按 MySQL 8.0.46
>
> 草稿 · 更新 2026-11-29 · 标签 事务

相关术语：multiversion、多版本并发控制、可见性算法、快照读、一致性读、undo 版本链

MVCC 让一个逻辑记录保留可恢复的多个版本。Read View 记录一致性读的事务边界，使查询按同一套规则选择行版本。

## 行版本的组成 <a href="#versions" id="versions"></a>

聚簇记录的 DB\_TRX\_ID 表示最近写入它的事务，DB\_ROLL\_PTR 指向 undo。更新 undo 保存还原旧版本所需信息。

一致性读从当前记录开始，候选不可见时沿 undo 还原前一版，直到找到可见版本或确定当时不存在该行。

## Read View 的四个字段 <a href="#fields" id="fields"></a>

| 源码字段 | 含义 |
| --- | --- |
| m\_creator\_trx\_id | 创建视图的事务自身 ID |
| m\_ids | 建视图时活跃的其他读写事务 ID 集合 |
| m\_up\_limit\_id | 活跃 ID 的最小值，空集合时等于上界 |
| m\_low\_limit\_id | 建视图时下一个可分配 ID，对应较大的边界 |

较早获得 ID 的事务可以较晚提交，因此需要保存活跃集合补充上下界。

视图建立后保存这一组边界与集合。其他事务随后提交，不会把自己从这个已建立视图的集合里移除。RR 复用视图时因而保持同一可见性边界。源码的 m\_low\_limit\_no 另用于历史清理，与本算法使用的 m\_low\_limit\_id 作用不同。

## 可见性判断 <a href="#algorithm" id="algorithm"></a>

1. 候选 DB\_TRX\_ID 等于创建者时，自己的修改可见。
2. 候选 ID 小于 m\_up\_limit\_id 时可见。
3. 候选 ID 大于或等于 m\_low\_limit\_id 时不可见。
4. ID 落在中间区间时，在 m\_ids 中则不可见，否则可见。

找到可见版本后，若该版本带有对当前视图生效的删除标记，则不返回该行。沿链到头仍没有可见插入版本，说明该行对快照不存在。

## 建立与复用 <a href="#timing" id="timing"></a>

RC 每次一致性读建立新视图，RR 通常在第一次一致性读建立并复用，也可通过一致性快照启动方式提前建立。

视图固定的是可见性规则，旧版本仍需通过 undo 重建。自身写入可见性与锁定读需要单独考虑。

```mermaid
flowchart TB
  accTitle: MVCC 与 Read View
  accDescr: 找到第一个可见版本后，还要根据该版本是否有删除标记决定是否返回这一行。
  A["检查当前版本"] --> B{"Read View 可见？"}
  B -->|是| C["按该版本处理这行"]
  B -->|否| D{"还有 undo 版本？"}
  D -->|有| E["还原上一个版本"] --> B
  D -->|没有| F["当前视图没有这行"]
```

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0.46 源码：ReadView 字段与 changes\_visible 判定](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/storage/innobase/include/read0types.h#L163-L184)
* [MySQL 8.0.46 源码：构造快照、复制并整理活跃 ID](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/storage/innobase/read/read0read.cc#L447-L470)
* [InnoDB 多版本记录结构](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-multi-versioning.html)
* [一致性读与隔离级别](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-consistent-read.html)
