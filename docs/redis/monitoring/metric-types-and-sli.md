# 计数器、瞬时值、分位数与服务指标

> 适用 Redis 7.2.x · 单机、主从和 Cluster 数据节点，另区分客户端的端到端指标
>
> 草稿 · 更新 2026-11-28 · 标签 监控、告警、方法论

相关术语：info命令、监控指标、命中率、cache hit、ops、QPS、计数器、gauge、slislo、告警、latencystats

## INFO 指标、命中率与分位数 <a href="#concept-redis-monitoring" id="concept-redis-monitoring"></a>

**概念** 计数器记录累计事件，瞬时值记录当前状态，分位数描述一组观测的分布。

**设计原理**

* **计数窗口** 用同节点、同生命周期的两次采样求差。区间命中率等于命中增量除以命中与未命中之和。多节点应分别汇总分子、分母。
* **指标边界** 内存等瞬时量看当前值或窗口峰值。命令执行分位与客户端端到端分位算的是不同耗时范围。

**流程图**

```mermaid
flowchart TB
  accTitle: INFO 指标、命中率与分位数
  accDescr: 命中率使用同窗增量。合并节点时先加总计数，再计算比例。
  A["同一节点采样 t1 与 t2"] --> B["命中增量 Δhits"]
  A --> C["未命中增量 Δmisses"]
  B --> D["分别汇总同窗各节点增量"]
  C --> D
  D --> E["命中率 = Σ hits / Σ 查找次数"]
```

命中率使用同窗增量。合并节点时先加总计数，再计算比例。

**详解与参考**

同一个 Redis 面板可能混合统计总量、此刻的大小、分布和服务目标。先核对单位、时间窗口与观测位置，再决定对序列求差、取最大值、合并样本还是计算比例。

## 计数器、瞬时值和命令统计 <a href="#instrument" id="instrument"></a>

`total_commands_processed` 是累计计数，求单位时间增量时用同一节点、同一连续生命周期的两次采样。`used_memory` 是采样时刻的字节值，可取窗口最大值观察峰值。`commandstats` 的 calls 和 usec 为累计值。窗口内的平均命令耗时宜用 Δusec / Δcalls，避免把进程启动以来的 usec\_per\_call 当作最近 5 分钟的平均值。拒绝和执行失败可以从 rejected\_calls、failed\_calls 分开观察。指标受重启、管理操作或身份变化影响时，要切开时间序列。

## 百分位表示分布里的位置 <a href="#distributions" id="distributions"></a>

P99 约表示至少 99% 的观测值在该位置以内，余下少数请求可能更慢。两个节点各自的 P99 无法直接相加或平均得到整体 P99，必须取得可合并的时延桶或原始样本，并按样本量汇总。Redis 的 `latencystats` 是服务端按命令统计的执行时延分布。目标节点可用 redis-cli INFO `latencystats` 核对。`LATENCY HISTOGRAM` 可观察累计分布，对窗口分布的求法见 [延迟直方图](latency-histograms.md)。

## 全局命中率要合并分子与分母 <a href="#hit-rate" id="hit-rate"></a>

在同一采样窗内以 Δ`keyspace_hits` / (Δ`keyspace_hits` + Δ`keyspace_misses`) 估计 key 查找的命中率。假设节点 A 9 次命中、1 次未命中，节点 B 命中 10 次、未命中 90 次。整体命中率是 19/110，约 17.3%，不是两个比例 90% 与 10% 的简单平均。分母为零时，该窗口无可定义的命中比例。还要确认客户端请求是否走本地缓存、重试或执行多 key 操作，Redis 的查找次数未必等于业务请求数。

## SLI、SLO 与告警证据 <a href="#service" id="service"></a>

SLI 是测得的服务指标，例如业务入口在 20 ms 内成功完成的请求比例。SLO 为该指标指定目标和周期。例如以一周为窗口，希望该比例达到 99.9%。计算时要先定义哪些请求属于边界、失败和超时是否都进入分母，以及重试按哪一次统计。服务端的 INFO 可解释指标变化，客户端的超时和可用性应从业务流量自己的观测验证。

## 官方参考 <a href="#references" id="references"></a>

* [INFO 字段定义](https://redis.io/docs/latest/commands/info/)
* [LATENCY HISTOGRAM](https://redis.io/docs/latest/commands/latency-histogram/)
* [Redis 延迟诊断](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)
* [Google SRE Workbook 对 SLI 与 SLO 的定义](https://sre.google/workbook/implementing-slos/)

返回 [本章导读](metrics-and-alerts.md) · [知识地图](../overview.md)
