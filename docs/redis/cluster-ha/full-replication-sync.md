# 全量同步、无盘复制与增量追平

> 适用 Redis 7.2.x · 主从、Sentinel 管理的数据节点与 Cluster 分片
>
> 草稿 · 更新 2026-11-28 · 标签 复制、内存、高可用

副本初次连接或无法从 backlog 续上时，通常需要先得到统一的基础数据集，再跟上生成快照期间发生的写入。全量同步不是传完一个文件就结束，还要处理随后的增量和对外服务状态。

## 为什么全量同步需要快照 <a href="#baseline" id="baseline"></a>

主节点在某个复制偏移建立数据快照，同时保留此后产生的写命令流。若某个 key 在快照中为 v1，快照生成期间被改为 v2，副本必须先加载 v1，再按照流中顺序应用 v2。只接收后续命令会漏掉从未再修改的旧 key。只加载快照又会漏掉生成期间的更新。能够直接从双方确认的偏移续传时，则使用 [PSYNC 与 backlog](psync-backlog.md) 避免重建基线。

## 有盘和无盘描述发送路径 <a href="#sender" id="sender"></a>

有盘模式由主节点后台生成 RDB，再从文件读取并发送。无盘模式由子进程直接向副本发 RDB 流，免去主节点的中转文件 I/O，仍要 fork、读内存并经网络传输。Redis 7.2 中 `repl-diskless-sync` 默认 yes，`repl-diskless-sync-delay` 默认 5 秒，延时可聚合同一批等待的副本，代价是首次连接多等一段时间。用 redis-cli `CONFIG GET` `repl-diskless-sync` `repl-diskless-sync-delay` 在主节点核对。

## 接收端加载是另一项选择 <a href="#receiver" id="receiver"></a>

`repl-diskless-load` 决定副本从 socket 加载，还是先写本地文件再读。Redis 7.2 默认 disabled。on-empty-db 只在相应空库条件下采用无盘加载，swapdb 模式可保留旧数据集并准备替代数据集，可能同时占用两套内存。主端无盘发送与副本无盘加载可以互相独立配置。加载大数据集时要为峰值内存与阻塞留空间。能否对外返回旧数据也受 `replica-serve-stale-data` 等设置和同步阶段影响。

## 用状态和差值读出进度 <a href="#catchup" id="catchup"></a>

在主与目标副本执行 redis-cli `INFO replication`，可按角色看 `master_sync_in_progress`、同步字节和相应复制偏移。假设一次采样主偏移 10 MiB、副本偏移 8 MiB，二者属于同一复制历史时差值约 2 MiB，衡量的是流字节而非 key 数或时间。连续采样才能判断差值在扩大还是收敛。主节点还需要容纳待发送的复制缓冲以及可能的 `COW` 增量，不能只按静态数据集字节配预算。

## 官方参考 <a href="#references" id="references"></a>

* [Redis 复制与无盘复制](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/)
* [Redis 7.2.17 复制选项](https://github.com/redis/redis/blob/7.2.17/redis.conf)
* [Redis 7.2.17 复制源代码](https://github.com/redis/redis/blob/7.2.17/src/replication.c)
* [INFO replication](https://redis.io/docs/latest/commands/info/)

返回 [本章导读](replication-and-routing.md) · [知识地图](../overview.md)
