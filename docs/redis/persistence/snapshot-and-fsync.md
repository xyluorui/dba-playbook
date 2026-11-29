# RDB 快照、AOF 追加与 fsync 的持久性边界

> 适用 Redis 7.2.x · 单机、主从和 Cluster 数据节点。启用相应 save 计划或 `appendonly` 后才产生相关持久化数据
>
> 草稿 · 更新 2026-11-28 · 标签 持久化、备份恢复

相关术语：混合持久化、fsync、appendfsync、bgsave、快照、掉电丢数据、RDB AOF 区别

## RDB、AOF 与刷盘策略 <a href="#concept-redis-persistence" id="concept-redis-persistence"></a>

**概念** RDB 是某时点的数据快照。AOF 记录可重放的写入，启动时可用基础状态加增量重建数据。

**设计原理**

* **快照** 自动保存条件或 BGSAVE 可触发后台快照，子进程读取 fork 时的视图。恢复点取决于最近可用快照实际包含的数据。
* **追加与刷盘** 启用 appendonly 时记录后续变更。appendfsync 决定同步时机，可恢复边界取决于写入进度、同步策略和故障方式。两者都启用时，正常启动优先加载 AOF。

**流程图**

```mermaid
flowchart TB
  accTitle: RDB、AOF 与刷盘策略
  accDescr: 快照时点和 AOF 同步进度决定了两条恢复边界。
  A["最新写入内存的数据"] --> B["RDB：fork 时的快照"]
  A --> C["AOF：追加变更"]
  C --> D["按配置执行 fsync"]
  B --> E["恢复到可用快照"]
  D --> F["恢复到可重放的日志边界"]
```

快照时点和 AOF 同步进度决定了两条恢复边界。

**详解与参考**

一次写可以在四个时刻分别成立：值在内存可读、日志进入操作系统缓存、存储确认同步、备份在另一个故障域可用。在进程异常退出、主机故障和整盘损坏时，这四个时刻能提供的保证不同。

## 快照保存状态而非历史 <a href="#snapshot" id="snapshot"></a>

RDB 编码一个时间点的 keyspace，包括各对象类型和绝对过期时间等信息。后台快照由子进程读取 fork 时的内存视图，父进程继续服务。写临时文件并替换正式快照期间，最新可用状态和后台任务结束时间可能不同。假设 fork 在 12:00，12:02 文件完成，12:01 的写仍会落在快照边界之外。读 [RDB 与写时复制](rdb-copy-on-write.md) 可进一步区分页复制开销与 fork 暂停。

Redis 7.2 默认 save 条件为 3600 1、300 100、60 10000，表示三组时间和变更数阈值，满足其中一组才可触发定时保存。save 设为空仅关闭定时快照。可在目标节点用 redis-cli `CONFIG GET` save 核对。快照频率与 I/O、`COW` 高峰和恢复目标需要一起验证。

## AOF 如何记录后续变化 <a href="#append" id="append"></a>

`appendonly` 开启后，父进程把会改变状态的操作按 AOF 需要编码并写入。记录的是可重放的 Redis 操作和必要的状态，从 7.0 起基础文件和增量文件由 manifest 组织。重写生成等价的基础状态，之后的父进程变更仍由增量段承载。重写前后都需要完整的文件集合与 manifest 才能复原。详见 [AOF 重写与崩溃恢复](aof-manifest-recovery.md)。

## write 成功与 fsync 成功中间隔着什么 <a href="#durability" id="durability"></a>

write 把字节交给操作系统，仍可能只在页缓存里。Redis 7.2 默认 `appendonly`=no。启用后 `appendfsync` 默认 everysec，通常每秒安排同步，异常负载和磁盘延迟会拉长窗口。always 更频繁地在回复前同步这一批写，吞吐与尾延迟更依赖存储同步。no 把同步时机交给内核。用 redis-cli `CONFIG GET` `appendonly` `appendfsync` `no-appendfsync-on-rewrite` 核对。Redis 7.2 默认 `no-appendfsync-on-rewrite`=no，若显式打开，会在后台保存或重写期间推迟常规 AOF fsync，改变这段窗口。

终止进程通常不会同时清除操作系统页缓存，断电或主机损坏的结果可能更差。即使本机成功同步，也不能覆盖磁盘损坏、误删已写入日志和多个节点同时丢失。

## 可恢复点和恢复耗时 <a href="#availability" id="availability"></a>

当 RDB、AOF 均有效开启时，Redis 启动优先使用 AOF。不能依据文件修改时间假定会从更新的 RDB 启动。恢复点目标 RPO 描述最多能接受损失多久的数据，恢复时间目标 RTO 描述多久能重新承接业务。使用 AOF 评估时要测加载基础文件、重放增量、健康检查与重新接入总耗时。独立备份还应可验证完整性、保留对应配置并实际做恢复演练。

## 官方参考 <a href="#references" id="references"></a>

* [Redis 持久化](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
* [Redis 7.2.17 配置](https://github.com/redis/redis/blob/7.2.17/redis.conf)
* [Redis 7.2.17 AOF 实现](https://github.com/redis/redis/blob/7.2.17/src/aof.c)
* [INFO persistence 指标](https://redis.io/docs/latest/commands/info/)

返回 [本章导读](recovery-boundaries.md) · [知识地图](../overview.md)
