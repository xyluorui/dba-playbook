# Redis 企业级方案概览

> 适用：Redis Open Source 7.2.x，主从 + Sentinel 或原生 Cluster；托管服务的引擎版本与部署形态需以服务商文档为准。
>
> 草稿 · 更新 2026-11-25 · 标签 架构、高可用

## 从机制到方案 <a href="#sec-1" id="sec-1"></a>

企业方案要同时考虑数据用途、可用性、容量、客户端接入和恢复。本文列出常见方案入口与核对问题，基于官方资料整理，尚未代表本仓库完成生产验证。

## 按业务问题选择场景 <a href="#sec-2" id="sec-2"></a>

| 场景 | 进入正文后要解决的问题 |
| --- | --- |
| [高可用与容灾](high-availability/failover-objectives.md) | 主节点故障后，客户端何时恢复写入，哪些成功请求可能丢失？ [复制确认与刷盘确认](high-availability/write-acknowledgments.md) |
| [扩展与流量接入](scaling-routing/sharding-and-routing.md) | 扩容能否分散这个热点，迁槽时客户端如何处理请求？ [Hash tag 的取值边界](scaling-routing/hash-tag-boundaries.md) |
| [备份与恢复](backup-recovery/restore-rehearsal.md) | 误删已经同步到副本，哪份独立备份仍能恢复正确状态？ [恢复后如何判断过期](backup-recovery/expiry-after-restore.md) |
| [监控与性能治理](observability/latency-service-objectives.md) | 应用超时但慢日志平静，应该对齐哪段时间和哪组指标？ [慢消费者与输出缓冲](observability/client-output-buffers.md) |
| [迁移、变更与治理](migration-governance/migration-cutover.md) | 目标追平了吗？放开写入后，怎样回退才能保住新数据？ [SCAN 遍历的一致性](migration-governance/scan-consistency.md) |

### 常见部署与组件 <a href="#platform-options" id="platform-options"></a>

| 方向 | 例子与作用 | 选型时重点核对 |
| --- | --- | --- |
| 主从高可用 | [Redis Sentinel](https://redis.io/docs/latest/operate/oss_and_stack/management/sentinel/)：监控非 Cluster 部署，并提供自动故障转移与客户端主节点发现。 | Sentinel 仲裁与独立故障域、客户端支持、切换时连接和写入丢失窗口。 |
| 分片与高可用 | [Redis Cluster](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)：使用哈希槽分布数据，客户端需要理解集群重定向。 | 多 key 操作的槽位限制、客户端兼容性、扩缩容及分区时的可用性和写入安全。 |
| 托管服务 | [Amazon ElastiCache](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/related-services-choose-between-memorydb-and-redis.html)：提供 Redis OSS 兼容的托管缓存选项。 | 实际引擎版本与模式、参数和权限、备份恢复、区域、成本及服务责任边界。 |

## 共同评估维度 <a href="#sec-3" id="sec-3"></a>

* 数据定位：缓存失效是否可接受，是否需要持久化和恢复，明确 RPO、RTO。
* 规模与流量：容量、热点和大 key、分片方式、扩缩容与迁移成本。
* 故障行为：复制延迟、故障转移、网络分区、客户端重试与幂等。
* 运维责任：监控、内存预留、备份演练、升级、安全、支持周期与成本。

## 与基础知识和实践的关系 <a href="#sec-4" id="sec-4"></a>

先读[Redis 核心概念与机制体系](../overview.md)中的复制、持久化与集群机制，再根据场景组合方案。选型结论需在具体版本和拓扑下通过故障与恢复演练验证。

## 参考 <a href="#sec-5" id="sec-5"></a>

* [Redis Sentinel 官方文档](https://redis.io/docs/latest/operate/oss_and_stack/management/sentinel/)
* [Redis Cluster 规范](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)
* [Amazon ElastiCache 服务文档](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/related-services-choose-between-memorydb-and-redis.html)
