# 企业级解决方案

面向 Redis 生产场景，梳理架构选择、故障边界与验收证据。先读[企业级方案概览](overview.md)确定约束，再进入相应场景。

## 生产场景

| 场景正文 | 重点问题 |
|------|------|
| [01 · 高可用与容灾](high-availability/failover-objectives.md) | 主节点故障后，客户端何时恢复写入，哪些成功请求可能丢失？。[复制确认与刷盘确认](high-availability/write-acknowledgments.md) |
| [02 · 扩展与流量接入](scaling-routing/sharding-and-routing.md) | 扩容能否分散这个热点，迁槽时客户端如何处理请求？。[Hash tag 的取值边界](scaling-routing/hash-tag-boundaries.md) |
| [03 · 备份与恢复](backup-recovery/restore-rehearsal.md) | 误删已经同步到副本，哪份独立备份仍能恢复正确状态？。[恢复后如何判断过期](backup-recovery/expiry-after-restore.md) |
| [04 · 监控与性能治理](observability/latency-service-objectives.md) | 应用超时但慢日志平静，应该对齐哪段时间和哪组指标？。[慢消费者与输出缓冲](observability/client-output-buffers.md) |
| [05 · 迁移、变更与治理](migration-governance/migration-cutover.md) | 目标追平了吗？放开写入后，怎样回退才能保住新数据？。[SCAN 遍历的一致性](migration-governance/scan-consistency.md) |

> 场景正文为设计参考。操作手册和真实事件分别收录在 runbooks 与 cases。
