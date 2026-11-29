# Redis 性能治理：从用户超时追到节点证据

> 适用：Redis Open Source 7.2.x，单机、主从、Sentinel 管理的数据节点及原生 Cluster。以下为方案设计与演练判据。
>
> 草稿 · 更新 2026-11-25 · 标签 监控、告警、容量

同一时段，应用报告请求超时，Redis 慢日志却没有新增记录。两者测量的区间不同：用户请求可能先在连接池等待，再经过网络、服务端排队、命令执行和响应解码。建立告警时要保留这些区间之间的区别。

## 为用户动作定义测量边界 <a href="#sec-1" id="sec-1"></a>

以“读取购物篮”为例，从应用发起调用到收到可用结果为一次请求。按成功、超时、重试后成功分组，记录请求数、失败数和延迟分布。把最终用户请求与底层尝试次数分开，否则重试既会抬高 Redis 流量，也会掩盖用户等待。超时请求不要从延迟统计和失败分母中悄悄剔除。

阈值取自业务可接受的延迟和错误预算。低流量窗口里，单个超时就可能大幅改变百分比，要同时看请求量。集群入口看整体用户体验，排因时保留分片、节点角色和命令类别，避免一个繁忙分片被平均掉。多个节点的 p99 不能取平均得到全局 p99；应合并可兼容的直方图或请求样本后再计算。

## 用相同时间窗口配对证据 <a href="#sec-2" id="sec-2"></a>

| 现象 | 对照什么 | 下一步判断 |
| --- | --- | --- |
| 应用尾延迟升高，命令执行耗时也变长 | 节点 SLOWLOG、命令类别、每次返回量 | 核对慢命令访问多少元素、返回多少字节，以及是否集中在一个分片。 |
| 应用变慢，服务端命令耗时平稳 | 连接池等待、重连次数、网络往返、后台 fork | 从相同网络路径测量并与节点侧时间对齐；其他命令造成的排队也算在应用等待中。 |
| miss 和源库压力同步上升 | 应用回源量、命中/未命中计数增量、过期与淘汰增量 | 核对是正常 TTL 到期、重启冷缓存，还是内存压力触发提前淘汰。 |
| 节点接近内存限制 | 容器实际用量、进程 RSS、写时复制峰值 | 给主进程、子进程、缓冲和其他占用分别留空间，再评估扩容或数据治理。 |

## 从节点读取证据 <a href="#sec-3" id="sec-3"></a>

在管理机执行。变量指向怀疑的数据节点，Cluster 按节点分别采集。保存同一实例相邻两个采样时刻并记录实例运行标识。慢日志可能含命令参数，记录时只保留脱敏后的命令类型、耗时和时间。

```bash
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" INFO server stats commandstats memory persistence
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" SLOWLOG GET 10
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" CONFIG GET slowlog-log-slower-than slowlog-max-len
```

`INFO commandstats` 中对同一命令计算 `Δusec / Δcalls`，得到该窗口每次执行的平均微秒数。只有 `Δcalls > 0` 才计算。慢日志的耗时也只覆盖命令执行，且有记录门槛和长度上限。没有样本时先核对配置和采集窗口，再判断下一步应去连接池、网络还是其他节点找证据。

以命中率为例，同一窗口使用 `Δkeyspace_hits / (Δkeyspace_hits + Δkeyspace_misses)`。分母为零时标为无样本。重启或计数重置后要重新建立基线。该比例度量 Redis 字典查找，业务一次读取可能发出多个命令，应另采业务缓存命中率。内存看 `used_memory_rss - used_memory` 的字节差和趋势，再结合分配器指标；单个差值不足以判断泄漏。

## 把告警交给能处理的人 <a href="#sec-4" id="sec-4"></a>

用户失败率或延迟超预算时，通知负责该调用链的人，附窗口、样本量、最差分片和发布变更。资源趋势在还留有处置时间时交给容量负责人。若复制中断同时只剩一个可服务节点，即使前台尚未超时，也要按失去冗余的风险单独处理。

验收时分别制造可控的客户端等待和节点慢请求，检查告警是否能指向不同的证据，并检查限流、重试或扩容后用户端指标是否恢复。只看到 Redis QPS 回落，无法区分用户恢复和请求被入口拒绝。

## 知识点详解 <a href="#detail-reading" id="detail-reading"></a>

用收发速率差和每条连接的 omem 区分短时积压与持续慢消费。 [慢订阅者怎样推高 Redis 客户端输出缓冲](client-output-buffers.md)

## 延伸阅读 <a href="#sec-5" id="sec-5"></a>

* [指标字典与告警的基础读法](../../monitoring/metrics-and-alerts.md) 和 [延迟分段诊断](../../performance/latency-diagnosis.md)
* [Redis INFO 的计数口径](https://redis.io/docs/latest/commands/info/) 与 [SLOWLOG GET](https://redis.io/docs/latest/commands/slowlog-get/)
* [Redis 延迟诊断与 fork、磁盘、网络的关系](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)
