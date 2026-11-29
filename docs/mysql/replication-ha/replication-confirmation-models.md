# 异步、半同步与组复制 <a href="#concept-mysql-replication" id="concept-mysql-replication"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 高可用

相关术语：主从复制、relay log、复制延迟、半同步、异步、mysql sync、读写分离、主从延迟

复制模式决定一笔事务确认成功前需要哪些节点达到什么进度。本文以 InnoDB、ROW、GTID ON 为前提。

## 异步复制 <a href="#async" id="async"></a>

源端本地完成提交即可返回，副本接收和执行可以随后发生。优点是提交延迟较少依赖远端，故障时可能丢失未传到候选副本的写入。

## 半同步复制 <a href="#semisync" id="semisync"></a>

半同步等待规定数量副本将事件写入并刷出 relay log，再满足源端相应返回条件，仍不等副本执行。

默认 AFTER\_SYNC 在 binlog 同步并取得确认后再提交引擎。AFTER\_COMMIT 在引擎提交之后等待。超时可降级异步，确认数与运行状态需分开理解。

## 组复制 <a href="#group" id="group"></a>

Group Replication 通过组通信排序事务并认证写集合冲突，多数派约束组内推进。

事务已在组内取得顺序或通过认证，不保证所有成员此刻都完成应用；读取一致性还受相应配置约束。

## 单主与多主 <a href="#modes" id="modes"></a>

单主集中写入口，多主允许多个成员提交并发事务。认证冲突、约束限制和重试成本在多主下更突出。

InnoDB Cluster 管理复制组，Router 提供客户端路由，职责与复制协议分开。

```mermaid
flowchart TB
  accTitle: GTID、复制进度与半同步
  accDescr: 半同步确认可以发生在副本应用之前。副本的读取视图还要包含这笔事务。
  A["源端写 binlog"] --> B["副本写入并刷出 relay log"]
  B -->|半同步 ACK| C["源端收到确认"]
  B --> D["Applier 执行并提交"]
  D --> E["新视图可读该提交"]
```

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 半同步复制概念](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-semisync.html)
* [半同步安装与术语版本](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-semisync-installation.html)
* [半同步等待点与确认数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/replication-semisync-interface.html)
* [Group Replication 事务处理](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/group-replication-summary.html)
