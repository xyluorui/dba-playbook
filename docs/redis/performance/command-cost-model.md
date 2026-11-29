# Redis 命令复杂度、返回字节与排队

> 适用 Redis 7.2.x · 单机、主从和 Cluster 数据节点
>
> 草稿 · 更新 2026-11-28 · 标签 性能、慢查询、容量

相关术语：slowlog、尾延迟、客户端超时、排队、RTT、latency histogram、p99、吞吐、红线指标

## 慢日志、排队和 P99 <a href="#concept-redis-latency" id="concept-redis-latency"></a>

**概念** 慢日志记录命令执行耗时。端到端 P99 是客户端请求延迟分布的第 99 百分位。

**设计原理**

* **耗时路径** 客户端延迟还经过取连接、请求传输、服务端排队和回包。快速命令自身执行很短，前面的等待仍能拉高端到端延迟。
* **分位汇总** 整体分位数应合并可比较的样本或分布桶。各节点的分位数本身无法反推出整体分位数。

**流程图**

```mermaid
flowchart TB
  accTitle: 慢日志、排队和 P99
  accDescr: 慢日志覆盖的是命令执行。前面的排队和后面的回包也计入客户端延迟。
  A["客户端获取连接并发请求"] --> B["在节点上等待执行"]
  B --> C["命令执行：慢日志计时"]
  C --> D["回复排队与传输"]
  D --> E["客户端解析得到结果"]
```

慢日志覆盖的是命令执行。前面的排队和后面的回包也计入客户端延迟。

**详解与参考**

“单次命令很快”可能只说了查找算法。请求真正用掉的时间还取决于扫描了多少元素、返回多少字节、客户端复用连接的方式，以及同一节点上的其他请求排了多久。

## O(1)、O(log N) 与 O(N) 计算的变量 <a href="#complexity" id="complexity"></a>

`GET` 的数据结构查找复杂度为 O(1)，仍要把实际值写入回复。`HGETALL` 要访问整个 Hash，N 是字段数。`ZRANGE` 典型复杂度 O(log N + M)，N 是集合总规模，M 是输出规模。读命令的复杂度时应先找 N/M 的定义，再测接口实际传入的范围。按单个命令的次数统计，会把一个字段查询和返回数千字段的请求当作同一个单位。

## 批量减少往返，扩大单次工作 <a href="#batch" id="batch"></a>

`MGET` 可将多个 String 的读取变成一条命令，时间与 key 数量和结果字节相关。Pipeline 把多个命令连续发送，节约往返，同时节点要积累尚未发送的响应。两者的批量上限应按未读响应字节估算。例如仅按值计算，200 条 4 KiB 回复约 800 KiB。还未计协议头和对象开销。即使平均吞吐增加，过大的批量也可放大其他连接的尾延迟。Cluster 的 `MGET` 需要同槽。客户端拆分后通常变成多个独立请求。

## 整个请求的延迟怎样累加 <a href="#queue" id="queue"></a>

客户端观测值包含连接获取、网络在途、服务端排队、命令执行、回复传输和客户端解析。Redis 慢日志主要覆盖命令执行这一段。单条命令阻塞主线程时，紧跟其后的快速 `GET` 本身仍很快执行，客户端却已在队列里等过。慢消费者还可使输出队列不断累积。可对齐同一节点的 `SLOWLOG`、CLIENT LIST、客户端端到端指标检查不同位置，详见 [慢日志的计时边界](slowlog-timing.md)。

## 用代表性分布做成本对照 <a href="#budget" id="budget"></a>

先固定样本中的 key 大小、访问偏斜和客户端并发，再对比单条、有限批量和重载试验。单节点每秒请求数相同并不表示压力相同：请求可能集中到一条超大数据结构或同一个热点槽。真实的限制应反映每批元素数、返回字节和可容忍的 P99，而非只记录峰值吞吐。

## 官方参考 <a href="#references" id="references"></a>

* [Redis GET](https://redis.io/docs/latest/commands/get/)
* [Redis HGETALL](https://redis.io/docs/latest/commands/hgetall/)
* [Redis ZRANGE](https://redis.io/docs/latest/commands/zrange/)
* [Redis Pipeline](https://redis.io/docs/latest/develop/using-commands/pipelining/)
* [Redis 延迟诊断](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)

返回 [本章导读](latency-diagnosis.md) · [知识地图](../overview.md)
