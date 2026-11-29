# 写后读、GTID 等待与快照

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 事务

写后读要求后续读取包含指定写入，至少需要正确的目标节点、应用进度和读取视图。

## 写入凭据 <a href="#token" id="token"></a>

GTID 可标识刚提交的事务，应用或路由层可以携带该凭据，避免仅凭“延迟看起来很小”判断可见性。

本文使用 InnoDB、ROW、GTID ON。

## 应用完成 <a href="#wait" id="wait"></a>

在候选副本等待对应 GTID 已执行，可确认它已提交这段历史。等待需要检查成功、超时和错误状态。

## 读视图 <a href="#snapshot" id="snapshot"></a>

已建立的旧 RR 快照仍可能排除这笔提交。取得新的一致性读视图或使用满足语义的读取方式，才能看到相应值。

## 因果关系 <a href="#ordering" id="ordering"></a>

“写入确认先于读取”需要跨路由、事务和视图共同维持。复制确认只是其中一个进度条件。

## 官方参考 <a href="#references" id="references"></a>

* [GTID 等待函数的返回语义](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/gtid-functions.html)
* [MySQL 会话状态追踪](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/session-state-tracking.html)
* [一致性读如何创建视图](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-consistent-read.html)
