# RDB 与 AOF 各能恢复到哪一次写入

> 适用 Redis Open Source 7.2.x。以下以单机为例，主从、Sentinel、Cluster 要分别检查每个数据节点的配置与文件。复制确认和本机落盘是两条不同路径。
>
> 草稿 · 更新 2026-11-25 · 标签 持久化、备份恢复、内存

写入会先修改内存。要推断故障后还剩哪些数据，先确定恢复源是一个时间点的快照，还是某份基线再加一段追加记录，然后确认存储系统实际保存到了哪里。

## 按知识点继续阅读 <a href="#topic-readings" id="topic-readings"></a>

* [RDB 快照、AOF 追加与 fsync 的持久性边界](snapshot-and-fsync.md)。区分快照时点、AOF 追加、系统缓冲、设备同步及恢复目标。
* [一次后台 RDB 快照怎样固定读取时点](rdb-copy-on-write.md)：以父子进程共享页推演写时复制、快照边界和内存余量。
* [多段 AOF 重写与崩溃后重放顺序](aof-manifest-recovery.md)：逐步跟踪 BASE、INCR 和 manifest，按清单切换前后推演恢复结果。

## RDB 保存的是哪一刻 <a href="#snapshot" id="snapshot"></a>

满足任一 `save 秒数 修改数` 组合条件时可触发后台快照。7.2 上游默认规则是 `3600 1 300 100 60 10000`；`save ""` 禁用这些自动触发条件。条件只决定是否发起，并不保证在某个整点已经有一份成功文件。

1. 父进程 fork 子进程。子进程读取创建时可见的数据，父进程继续服务；父进程修改共享内存页时产生写时复制（COW）。写入越密集，额外内存可能越大。
2. 子进程写临时 RDB，完成后替换先前的正式文件。最后成功快照代表 fork 时的数据视图，快照期间的新增写入要靠其他恢复来源。

例如快照开始后应用才写入一条新记录，即使这次快照最终成功，单独恢复该 RDB 也不会出现这条记录。观察 `rdb_last_bgsave_status`、`rdb_last_save_time` 与 `rdb_changes_since_last_save`，避免将文件修改时刻当作业务写入截止点。

## AOF 怎样从写命令变成可恢复的文件 <a href="#append" id="append"></a>

`appendonly yes` 开启 AOF，7.2 默认 `no`。写命令被编码追加，写入操作系统缓存与 fsync 到稳定存储是两件事。AOF 启用时默认 `appendfsync everysec`，后台按秒尝试同步；常见故障窗口约为最近一秒，磁盘阻塞等条件可能使窗口扩大。

| 同步策略 | 什么时候考虑 | 要观察的代价 |
| --- | --- | --- |
| always | 对本机持久化确认要求高，每批写入同步后才答复 | 磁盘同步延迟进入响应路径，同时仍需处理存储本身故障。 |
| everysec | 业务接受短时间写入缺口 | 关注 `aof_delayed_fsync` 的区间增量与磁盘延迟。 |
| no | 能接受操作系统决定刷新时机 | 最后成功落盘的时刻更不确定，恢复目标应与上游重建能力匹配。 |

## 重写与混合格式在恢复时怎样配合 <a href="#rewrite" id="rewrite"></a>

Redis 7.0 起使用多文件 AOF。重写子进程从当前数据生成新的基础文件，父进程把后续写入记入增量文件；成功后切换清单（manifest），旧文件随后清理。连续多次覆盖同一 key 的历史操作可折叠成重建当前状态的内容。

7.2 默认 `aof-use-rdb-preamble yes`，重写生成的基础部分可用 RDB 格式，后续增量仍按命令重放。它属于 AOF 文件集，和独立的 `dump.rdb` 是两种恢复材料。7.2 同时启用 RDB 与 AOF 时，正常启动优先加载 AOF；恢复材料应包括相互匹配的清单、基础和增量文件，不能只凭最新的文件名选择一个。

## 在目标数据节点确认实际恢复路径 <a href="#inspect" id="inspect"></a>

在目标节点本机经授权连接数据端口，以下以 6379 示意。

```bash
redis-cli -p 6379 CONFIG GET save appendonly appendfsync aof-use-rdb-preamble
redis-cli -p 6379 CONFIG GET dir dbfilename appenddirname
redis-cli -p 6379 INFO persistence
redis-cli -p 6379 INFO memory
```

先按配置确定预期的文件集合，再核对 `rdb_bgsave_in_progress`、`aof_rewrite_in_progress`、`aof_last_bgrewrite_status` 和 `aof_last_write_status`。重写失败与追加写失败需要分别处理。看 `current_cow_size` 或上一次的 `rdb_last_cow_size`、`aof_last_cow_size`（字节），与同一时段的主机可用内存对照；空闲时单看数据大小会低估峰值。

## 怎样判断备份能承担恢复目标 <a href="#restore" id="restore"></a>

从同一备份时点的一致副本恢复到独立、与复制网络隔离的测试实例，查启动日志确认实际加载的文件。抽查预先登记的样本值、集合成员和 TTL，用最后一条可确认的业务写入界定恢复点。带过期时间的 key 可能在恢复期间自然到期，单靠 DBSIZE 相等无法验收。最后记录从启动加载到应用能读写的耗时，与业务允许的停服时间比较。

**个人实验验证。** 在 Redis 7.2.17 隔离单机生成一份 RDB，成功后再覆盖教学 key；把快照复制到独立实例，仅恢复出覆盖前的值。另一单机开启 AOF、always 同步与 RDB preamble，完成重写后覆盖同一 key；停机复制完整 appendonlydir 并在独立实例加载，读到了重写后的最终值。

## 官方参考 <a href="#references" id="references"></a>

* [RDB、AOF 与恢复过程](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
* [7.2 上游样例配置与默认参数](https://raw.githubusercontent.com/redis/redis/7.2/redis.conf)
* [INFO 字段、单位与版本](https://redis.io/docs/latest/commands/info/)
