# 死锁、锁等待与超时 <a href="#concept-deadlock" id="concept-deadlock"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 锁

相关术语：死锁检测、wait for graph、锁等待、deadlock、锁顺序、innodb lock wait timeout

普通锁等待是一笔事务等待持锁者释放资源。死锁是多笔事务的依赖形成环，等待本身无法解除。

## 形成条件 <a href="#conditions" id="conditions"></a>

资源互斥、持有资源同时请求新资源、资源不能随意抢占和循环等待共同构成经典死锁条件。

不同锁顺序使多个事务分别占有对方下一步需要的记录，容易形成循环。

## 等待图 <a href="#graph" id="graph"></a>

图的节点是事务，等待者到持有者是一条边。检测到环后，InnoDB 选择受害事务回滚，释放资源供其他事务继续。

## 超时与检测 <a href="#timeout" id="timeout"></a>

启用死锁检测时可以较快发现引擎能检测的环。锁等待超时对持续等待设上限，即使没有死锁也可能触发。

外部资源或跨引擎依赖未必全部在同一等待图中。

## 回滚与冲突控制 <a href="#handling" id="handling"></a>

死锁受害者按整笔事务重试，超时需要先判断当前事务剩余状态。稳定的资源访问顺序、短事务和有效索引能缩小冲突窗口。

```mermaid
flowchart LR
  accTitle: 死锁、锁超时与等待图
  accDescr: 看见两个方向的等待边，就能解释为什么单靠等待无法解除这个环。
  A["事务 A<br/>已持有记录 1"] -->|等待记录 2| B["事务 B<br/>已持有记录 2"]
  B -->|等待记录 1| A
```

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0 复现两个事务的死锁](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-deadlock-example.html)
* [InnoDB 死锁检测与牺牲者选择](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-deadlock-detection.html)
* [InnoDB 出错时的回滚范围](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-error-handling.html)
