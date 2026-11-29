# PSYNC 怎样判定能否部分重同步

> 适用：Redis Open Source 7.2.x，主从复制、Sentinel 与原生 Cluster 的主副本链路。
>
> 草稿 · 更新 2026-11-25 · 标签 高可用、复制、内存

相关术语：主从复制、全量同步、部分同步、增量同步、复制积压缓冲、offset、replid、无盘复制

## 主从复制、PSYNC 与 Backlog <a href="#concept-redis-psync" id="concept-redis-psync"></a>

**概念** PSYNC 用复制 ID 与偏移决定能否续传。Backlog 保存主节点最近一段复制流。

**设计原理**

* **部分同步** 复制 ID 对应的历史须仍被主节点认可，且所需偏移仍在可续传窗口，主节点才能发送缺失字节。
* **全量同步** 历史不匹配或缺口超出窗口时，先传快照，再应用快照之后积压的写入。

**流程图**

```mermaid
flowchart TB
  accTitle: 主从复制、PSYNC 与 Backlog
  accDescr: 复制 ID 决定是否是同一段历史，Backlog 决定缺失字节是否仍可续传。
  A["副本带复制 ID 和偏移重连"] --> B{"主节点识别这段历史？"}
  B -->|是| C{"Backlog 覆盖缺口？"}
  B -->|否| D["全量同步"]
  C -->|是| E["从所需偏移继续发送"]
  C -->|否| D
```

复制 ID 决定是否是同一段历史，Backlog 决定缺失字节是否仍可续传。

**详解与参考**

一个副本断线后重新连上主节点，有时只补几段流量，有时要接收整个数据集。主节点能否补传取决于两个条件：双方说的是同一段复制历史，而且副本要的下一字节仍在主节点可提供的区间内。

## 一个复制位置为什么由两部分构成 <a href="#sec-1" id="sec-1"></a>

offset 表示复制流中累计处理的字节位置。同一个数字在不同历史中可能对应不一样的写入，因而断线的副本要提交记忆的复制 ID 和希望继续接收的位置。首次连接时没有已有历史可复用，会走全量同步。复制 ID 与每次 Redis 进程的 run\_id 是不同概念。

在新主由副本提升等场景中，节点可保留上一个复制 ID 及其有效边界。主节点接受当前 ID；若请求命中保留的第二 ID，还必须满足旧历史可接受的截止位置，再检查 backlog。与任一可接受历史都不匹配时，即使两个节点当前的 offset 恰好相同，也不能续传。

## 用一个区间核对三个请求 <a href="#sec-2" id="sec-2"></a>

假设主节点保留的首字节位置为 1001，已保留 500 字节，最后一字节为 1500。副本已经处理到的最后字节记为 L，它请求的位置就是 L + 1。下面假定历史 ID 匹配，主节点 backlog 处于活动状态。

| 副本已处理到 | 请求的下一位置 | 判断 |
| --- | --- | --- |
| 999 | 1000 | 缺的第一字节已早于首字节，允许的历史长度不够，需要全量。 |
| 1000 | 1001 | 刚好卡在首字节，可以从 1001 开始补齐。 |
| 1499 | 1500 | 当前只需补最后一个字节，后续继续流式跟随。 |
| 1500 | 1501 | 已经追上，待补为零也可继续等待后续数据。 |

源码判断的上界允许“最后一字节 + 1”；再往后就没有相应的历史前缀可供确认。将副本已处理的最后字节直接与起点比较，容易产生一字节的边缘误判。

## 用观测值估算断线容忍时间 <a href="#sec-3" id="sec-3"></a>

在管理端连接同一复制组，以下端口分别代指主节点和它的一个副本。在 Cluster 中逐主分片操作。

```bash
redis-cli -p 6379 INFO replication
redis-cli -p 6379 CONFIG GET repl-backlog-size repl-backlog-ttl
redis-cli -p 6379 INFO stats
redis-cli -p 6380 INFO replication
```

在主端读 `master_replid`、`master_replid2`、`second_repl_offset` 和 `repl_backlog_first_byte_offset`、`repl_backlog_histlen`。在副本读链路状态和其已处理偏移。配置容量表示目标，当前可用历史应看实际 histlen。7.2 默认 backlog 大小为 1 MiB。仅提高该值会增加内存预算，无法挽回之前已丢弃的数据，也无法让不相关的历史兼容。

对同一主节点两次采样，用 `Δmaster_repl_offset / Δ秒` 估算该窗口每秒产生的复制字节数。假定历史已填满 60 MiB、写入峰值持续为 6 MiB/s，则覆盖约 10 秒。断线、重连建链和追赶都消耗窗口，预留突发余量；节点重启或复制 ID 发生变化时要重新取基线。对照主端 `sync_partial_ok`、`sync_partial_err` 和 `sync_full` 的区间增量，才能确认实际发生了哪种同步。部分同步失败后，正常全量重同步会传递一个基线数据集，再衔接期间新增的复制流。

**个人实验验证（Redis 7.2.17）。** 在隔离主从中主动中断复制连接，断线期间主节点对一个 key 连续写入 24 次。恢复连接后主节点的 sync\_partial\_ok 增加，副本读到最终值。表中的偏移边界另按源码推演，实验没有复现所有失配分支。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[从复制进度理解 Sentinel 切主与 Cluster 路由](replication-and-routing.md)。

* [Redis 复制 ID、部分重同步与全量重同步](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/)
* [Redis 7.2.17 对 PSYNC 历史与偏移的判断](https://github.com/redis/redis/blob/7.2.17/src/replication.c)
* [Redis INFO 字段](https://redis.io/docs/latest/commands/info/)
