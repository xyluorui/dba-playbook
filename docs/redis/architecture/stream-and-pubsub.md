# Stream、消费组与 Pub/Sub 的消息语义

> 适用 Redis 7.2.x · 单机、主从和 Cluster 数据节点。分片 Pub/Sub 自 7.0 起
>
> 草稿 · 更新 2026-11-28 · 标签 架构、持久化

相关术语：消息队列、消息确认、XACK、XREADGROUP、待确认列表、pending、至少一次、重复消费、发布订阅、pubsub

## Stream、消费组、PEL 和 Pub/Sub <a href="#concept-redis-stream" id="concept-redis-stream"></a>

**概念** Stream 是有序消息日志。消费组管理投递进度与待确认队列（PEL）。Pub/Sub 将消息发送给当前在线的订阅者。

**设计原理**

* **投递** Stream 用递增 ID 标识条目。消费组投递新条目时，将 ID、拥有者和投递信息写入 PEL。
* **确认与重领** XACK 从 PEL 移除记录，条目按独立保留策略处理。未完成的待办可由其他消费者认领，因此业务处理可能重复。
* **Pub/Sub** 在线连接直接接收已发布的消息。断线期间没有保留日志可继续读取。

**流程图**

```mermaid
flowchart TB
  accTitle: Stream、消费组、PEL 和 Pub/Sub
  accDescr: 条目本身在 Stream 中。投递和确认改变的是消费组中的 PEL。
  A["XADD：向 Stream 写消息"] --> B["XREADGROUP：投递给消费者 A"]
  B --> C["记录到 PEL"]
  C -->|正常完成| D["XACK：从 PEL 移除"]
  C -->|A 失联| E["B XAUTOCLAIM 后重做"]
  E --> D
  D --> F["Stream 条目仍可保留"]
```

条目本身在 Stream 中。投递和确认改变的是消费组中的 PEL。

**详解与参考**

Stream 保存带 ID 的条目和消费进度，Pub/Sub 将消息直接分发给订阅连接。理解两者应分别问：条目在哪里、谁记录已投递、失败后从哪里继续。

## Stream ID 与有序日志 <a href="#stream-id" id="stream-id"></a>

Stream 的条目 ID 有毫秒部分和序号部分。`XADD` 使用 \* 时，Redis 生成递增 ID。同一毫秒多条记录借助序号区分。ID 是流内排序和查找的坐标，比较时按两个部分进行。Stream 用 radix tree 组织紧凑节点，每个节点中的 listpack 存一批条目。`XRANGE` 可在 ID 区间读记录。`XREAD` 由应用传入上次读到的 ID，围绕该坐标继续读。

## 消费组为何还需要 PEL <a href="#pending" id="pending"></a>

消费组的 last-delivered ID 表达已向该组分配到哪里。`XREADGROUP` 使用 &gt; 读取从未交付给本组的条目，分配成功后会将条目加到 Pending Entries List（PEL），记住拥有者、空闲时长和投递次数等信息。`XACK` 从该组待确认状态里移除条目，Stream 里的内容继续存在，其他组的记录也不受影响。

假设条目 1-0 被消费者 A 领取，写完外部结果后进程崩溃、未 `XACK`。B 用 `XAUTOCLAIM` 可领取满足最小空闲时间的待办，再次尝试处理同一 ID。确认能追踪已完成处理，业务仍需要用 ID 或业务键处理重复。只读 &gt; 会漏掉一直无人处理的待办。

个人实验验证（Redis 7.2.17 空白单机）。A 读取 1-0 后 `XPENDING` 报告一条待确认记录。B 领取并 `XACK` 之后，PEL 为空，`XLEN` 仍为 1。

## 保留长度与确认状态独立 <a href="#retention" id="retention"></a>

`XTRIM` 或带 MAXLEN / MINID 的 `XADD` 可以裁剪旧数据。7.2 中裁剪可能移除仍在 PEL 中的条目内容。消费组知道其 ID，但取不到原值。保留窗口要覆盖消费落后和重领时间。可在目标节点用 redis-cli `XINFO` GROUPS stream-key 查看组进度，并用 `XPENDING` stream-key group 查看未确认。服务进程重启或切主后能保留多少条目及消费状态，跟随持久化和复制的实际保证。

## 订阅者从连接接收即时消息 <a href="#pubsub" id="pubsub"></a>

PUBLISH 向当时订阅普通 channel 的连接分发消息。没有保存内容、离线补读或逐条确认，通常表述为最多投递一次。Cluster 中普通频道可跨节点传播。7.0 起提供分片 Pub/Sub，channel 按槽定位，`SPUBLISH` 和 `SSUBSCRIBE` 把转发范围约束在同一分片。应用需要临时通知时可据此比较成本。要支持断线后补读或消费重试，必须保留消息和进度。

## 官方参考 <a href="#references" id="references"></a>

* [Redis Streams](https://redis.io/docs/latest/develop/data-types/streams/)
* [XREADGROUP](https://redis.io/docs/latest/commands/xreadgroup/)
* [XAUTOCLAIM](https://redis.io/docs/latest/commands/xautoclaim/)
* [XTRIM](https://redis.io/docs/latest/commands/xtrim/)
* [Pub/Sub 投递语义与分片](https://redis.io/docs/latest/develop/interact/pubsub/)
* [Redis 7.2.17 Stream 实现](https://github.com/redis/redis/blob/7.2.17/src/t_stream.c)

返回 [本章导读](request-execution.md) · [知识地图](../overview.md)
