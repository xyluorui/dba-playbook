# Binlog 格式、事件与组提交

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 复制

Binlog 将 Server 执行的变更组织成有序事件和事务边界，用于副本重放及时间点恢复。

## 三种格式 <a href="#formats" id="formats"></a>

STATEMENT 记录 SQL 并让副本重新执行，ROW 记录实际变化行，MIXED 按规则在两者间选择。

MySQL 8.0 的默认格式是 ROW，binlog\_format 从 8.0.34 起弃用。复制章节以 ROW、GTID ON 为前提。

## 行镜像 <a href="#row-image" id="row-image"></a>

UPDATE 的前像帮助定位旧行，后像给出新值。binlog\_row\_image 的 FULL、MINIMAL、NOBLOB 决定适用行镜像包含哪些列。

默认 FULL 提供完整信息，减少镜像可能节省字节但会影响依赖完整前后像的消费方。

## 事件与事务 <a href="#events" id="events"></a>

GTID 标识事务，Table\_map 描述表与列编码，行事件记录插入、更新和删除，Xid 等事件表达相应提交边界。

一笔事务可以包含多表、多语句和多个行事件，事件位置不总是合法的事务停止点。

## 组提交 <a href="#group" id="group"></a>

Flush 写出各会话的 binlog 缓存，sync 按策略同步日志，commit 完成引擎提交。一组事务可共享一次同步，事务本身仍有独立边界。

sync\_binlog 默认 1。值 0 依赖操作系统同步，其他正整数按提交组次数控制同步间隔。

三阶段队列、leader/follower 协作、等待参数与观测边界见[MySQL 组提交：Flush、Sync 与 Commit](../transaction-mvcc/group-commit.md)。

## 官方参考 <a href="#references" id="references"></a>

* [二进制日志](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/binary-log.html)
* [二进制日志格式](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/binary-log-formats.html)
* [Binlog 变量与组提交参数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-options-binary-log.html)
* [mysqlbinlog 解读 ROW 事件](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysqlbinlog-row-events.html)
