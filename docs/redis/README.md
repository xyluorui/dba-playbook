# Redis

Redis 体系化知识。从一条写命令出发，理解 key 的生命周期、命令执行、数据恢复与故障转移，再按七个章节查阅专题。

> 核心概念与机制总览见 [overview.html](overview.md)。

在站点目录按概念名称或术语查询。正文先讲定义和设计原理，图示与详解可按需展开。

## 基础原理与核心机制

| 章 | 章节导读 | 本章的问题 | 知识点详解 |
|------|------|------|------|
| 00 | [架构与原理](architecture/request-execution.md) | 一条命令怎样找到对象，为什么一次慢操作会影响其他连接？ | [Hash 与 listpack](architecture/hash-listpack.md) · [有序集合与跳表跨度](architecture/sorted-set-skiplist.md) · [WATCH 与 EXEC](architecture/watch-exec.md) · [RESP、I/O 多路复用与事件循环](architecture/resp-and-event-loop.md) · [String、List 与 Set 的内部结构](architecture/string-list-and-set.md) · [Bitmap、HyperLogLog 与 Geo](architecture/bitmap-hll-and-geo.md) · [Stream、消费组与 Pub/Sub](architecture/stream-and-pubsub.md) · [Lua 脚本与 Redis Functions](architecture/lua-and-functions.md) · [键字典与渐进式 Rehash](architecture/dictionary-incremental-rehash.md) |
| 01 | [安装部署与配置基线](deployment/instance-baseline.md) | 怎样检查正在运行的实例是否采用预期的端口、权限与配置？ | [配置的加载顺序](deployment/configuration-precedence.md) · [ACL 选择器](deployment/acl-selectors.md) · [TLS、认证和 ACL 的分工](deployment/connection-auth-and-tls.md) |
| 02 | [持久化](persistence/recovery-boundaries.md) | 写入返回成功后，RDB 和 AOF 分别能恢复到哪里？ | [RDB 与写时复制](persistence/rdb-copy-on-write.md) · [AOF 重写与崩溃恢复](persistence/aof-manifest-recovery.md) · [RDB、AOF 与刷盘策略](persistence/snapshot-and-fsync.md) |
| 03 | [集群与高可用](cluster-ha/replication-and-routing.md) | 谁决定新主，客户端怎样重新找到负责该 key 的节点？ | [PSYNC 与复制积压缓冲](cluster-ha/psync-backlog.md) · [Sentinel 的选举](cluster-ha/sentinel-election.md) · [MOVED 与 ASK](cluster-ha/slot-redirection.md) · [全量同步与无盘复制](cluster-ha/full-replication-sync.md) · [Cluster Gossip、故障判定与纪元](cluster-ha/cluster-epochs-and-quorum.md) |
| 04 | [性能优化](performance/latency-diagnosis.md) | 请求慢在网络、排队、命令执行，还是返回数据过多？ | [Pipeline 的批量大小](performance/pipeline-batching.md) · [慢日志的计时边界](performance/slowlog-timing.md) · [命令复杂度、返回字节与排队](performance/command-cost-model.md) · [Cache-Aside、一致性与回源](performance/cache-aside-semantics.md) |
| 05 | [内存与大 key 分析](memory-analysis/memory-attribution.md) | RSS 升高时，怎样区分数据增长、分配器开销和后台活动？ | [主动与按需过期](memory-analysis/key-expiration.md) · [淘汰的抽样算法](memory-analysis/eviction-sampling.md) · [分配器与碎片](memory-analysis/allocator-fragmentation.md) · [大 key、热 key 与异步释放](memory-analysis/key-size-and-lazyfree.md) |
| 06 | [监控与告警](monitoring/metrics-and-alerts.md) | 如何读计数器的增量，让告警反映用户实际受到的影响？ | [计数器的时间窗口](monitoring/counter-windows.md) · [延迟直方图](monitoring/latency-histograms.md) · [计数器、瞬时值与服务指标](monitoring/metric-types-and-sli.md) |

## 企业级解决方案

[五个生产场景的选型与验收](solutions/overview.md)涵盖高可用、流量接入、备份恢复、监控治理和迁移变更。各篇列出适用条件和演练判据。
