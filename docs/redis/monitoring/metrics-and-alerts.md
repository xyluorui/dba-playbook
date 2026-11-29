# 怎样用 Redis 指标解释告警并确认恢复

> 适用 Redis Open Source 7.2.x。单机按实例采集，主从、Sentinel 与原生 Cluster 额外区分主副角色；Sentinel 自身与数据节点的健康分开观察。
>
> 草稿 · 更新 2026-11-25 · 标签 监控、告警、容量、复制

告警要能回答“谁受影响、在哪个节点、发生了什么变化”。应用超时和错误率描述影响，Redis 计数和主机指标帮助解释原因。同一业务路径上的监控需要使用相同的时间窗口和节点标签。

## 按知识点继续阅读 <a href="#topic-readings" id="topic-readings"></a>

* [计数器、瞬时值、分位数与服务指标](metric-types-and-sli.md)。拆解瞬时值、累计量、分位数、命中率与服务目标的读法。
* [怎样从两次 INFO 采样得到区间命中率](counter-windows.md)：对齐计数来源和时间窗，计算加权命中率、无请求与重置边界。
* [怎样从累计延迟直方图读出区间分位数](latency-histograms.md)：用两次累计桶做差，补齐稀疏桶并计算命令执行延迟的 p99 边界。

## 先弄清怎样对指标做差 <a href="#sample" id="sample"></a>

在目标数据节点管理终端执行，端口 6379 为示例。间隔一个已知时间再采一次，记录采样时刻、实例标识和角色。Cluster 请抓取各节点，先保留原始分片维度。

```bash
redis-cli -p 6379 INFO server
redis-cli -p 6379 INFO clients
redis-cli -p 6379 INFO stats
redis-cli -p 6379 INFO memory
redis-cli -p 6379 INFO replication
redis-cli -p 6379 INFO persistence
redis-cli -p 6379 INFO commandstats
```

`connected_clients` 和 `used_memory` 描述采样时刻；`instantaneous_ops_per_sec` 是近期速率；`total_commands_processed` 和 `rejected_connections` 等是可做差的累计计数。用 `Δtotal_commands_processed / Δ秒数` 得到窗口平均处理速率。同一窗口若 run\_id 变化、计数回退或统计被重置，应另起一段，不能将两个进程的值相减。

## 从业务信号选择第二条证据 <a href="#signals" id="signals"></a>

| 第一条信号 | 关联指标及读法 | 下一步核对 |
| --- | --- | --- |
| 请求 P99 或超时率升高 | 对齐分片 CPU、客户端连接池等待和 `INFO commandstats` 的区间命令耗时。`instantaneous_ops_per_sec` 下降也可能是排队后完成量减少。 | 看对应节点的慢日志、网络与 fork 时段。用客户端记录区分新建连接和已连接请求。 |
| 缓存命中率下降、回源流量上涨 | 窗口命中率 = Δkeyspace\_hits / (Δkeyspace\_hits + Δkeyspace\_misses)，分母为零时记为无样本。另看 `Δexpired_keys` 和 `Δevicted_keys`。 | 核对业务是否主动换 key、TTL 是否集中、流量是否切到冷节点。实例级 key 查找比例与应用缓存命中率的统计口径可能不同。 |
| 客户端报 OOM 或连接被拒绝 | 比较 `used_memory − mem_not_counted_for_evict` 与正数 maxmemory，再对照 RSS 和主机余量；连接侧查 `Δrejected_connections`、`connected_clients` 与 maxclients。 | 分别检查淘汰策略、连接池规模与连接错误类型。Redis 的连接拒绝计数表示达到连接数限制，网络层拒绝还需从应用和主机定位。 |
| 读取变旧或可切换的副本减少 | 在主节点看 `connected_slaves`，在副本看 `master_link_status` 与同步状态；同一复制历史下比较偏移量差（字节）。 | 检查失联持续多久、差值是否回落，再核对 Sentinel 多数或 Cluster 故障槽与副本分布。 |
| 恢复点持续变旧 | 按实际 `save`、`appendonly` 配置选择 `rdb_last_bgsave_status` 或 `aof_last_write_status`，结合失败时段和业务写入。 | 看磁盘空间和错误日志。无写入时，按变更数触发的 RDB 可能长时间无需生成新文件。 |

## 由业务目标推导触发与恢复条件 <a href="#thresholds" id="thresholds"></a>

先明确业务请求超时预算、可容忍错误率，以及故障响应所需提前量。用工作日高峰、低峰和例行持久化时段建立基线。仅当采样量足够且异常持续若干窗口时，再用客户端 P99 或错误率触发用户影响告警；立即出现的持久化写失败、无可用副本等保护能力退化也需要独立信号，等待用户报错可能太迟。

容量告警可估算“还剩多久触顶”：在 `maxmemory > 0` 且占用持续增长时，用**剩余计入淘汰的字节 / 同类负载下每秒净增字节**与处理所需时间比较。增长率为零、策略已在淘汰或刚重启时，这个外推失效。同时保留主机可用内存告警，覆盖 fork 和不计入淘汰的缓冲。

## 把一次告警变成可交接的巡检记录 <a href="#review" id="review"></a>

1. 记录发生窗口、受影响的调用、分片、节点角色，以及是用户影响还是冗余下降。多分片业务保留最慢节点，不用平均值掩盖局部异常。
2. 从上表挑一条可以验证的原因，保存窗口前后计数与相关事件。慢日志如需分享，先处理 key 名与参数中的敏感信息。
3. 以原信号恢复作为关闭条件。例如链路恢复后，副本偏移差还应持续收敛；延迟告警要看到相近流量下客户端 P99 和超时率回到目标范围。相关路径见[复制与故障转移](../cluster-ha/replication-and-routing.md)、[延迟诊断](../performance/latency-diagnosis.md)。

## 官方参考 <a href="#references" id="references"></a>

* [INFO 字段、单位与版本](https://redis.io/docs/latest/commands/info/)
* [命令执行、fork 与延迟](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)
* [maxmemory 与淘汰策略](https://redis.io/docs/latest/develop/reference/eviction/)
* [复制与部分重同步](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/)
* [RDB、AOF 与恢复过程](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
