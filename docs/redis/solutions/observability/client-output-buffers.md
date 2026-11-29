# 慢订阅者怎样推高 Redis 客户端输出缓冲

> 适用：Redis Open Source 7.2.x，单机、主从或原生 Cluster 的数据节点，讨论 Pub/Sub 连接。
>
> 草稿 · 更新 2026-11-25 · 标签 监控、内存

订阅者的消息开始延迟，Redis 的 PUBLISH 看起来仍然很快。发出消息的进程结束一次命令时，慢客户端未必已经读走相应字节。它们会经过 Redis 的客户端输出缓冲和操作系统的 socket 缓冲，最后才到消费者。

## 从生产和消费的速率差推导问题 <a href="#sec-1" id="sec-1"></a>

假设某订阅连接每秒需要接收 6 MiB 的消息，应用连续一段时间只能读走 2 MiB/s。在忽略协议开销、TCP 缓冲和波动的教学模型中，每秒会产生约 4 MiB 的积压，10 秒约 40 MiB。实际 Redis 输出缓冲的增量不必等于这条直线：内核先接收了一部分字节，临时批次和分配器也会改变进程内统计。

同一频道上多个客户端以不同速度消费，积压按连接分别产生。一个实例的总出站流量看似平稳时，单个慢订阅者仍可能形成很大的缓冲。收命令的查询缓冲、等待发送的回复和 Redis 数据集中存放的 key 是不同的内存来源。

## 读懂一条连接的证据 <a href="#sec-2" id="sec-2"></a>

在管理机连接发布流量所在的授权数据节点。Cluster 应按数据节点检查。CLIENT LIST 会随连接数返回更多记录，在高连接数时控制频率并只保留脱敏后的类型、数量和字节字段。

```bash
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" CLIENT LIST TYPE pubsub
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" CONFIG GET client-output-buffer-limit
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" INFO clients
```

CLIENT LIST 中 obl 为输出缓冲长度，oll 为输出列表的对象数量，omem 为输出缓冲占用的内存。按同一连接 id 分时比较 omem，而非比较前后两次列表的第一行。持续增长且业务消费进度落后支持“生产快于消费”的假设。若 omem 平稳却用户延迟升高，再查内核、网络和应用自己的消费队列；Redis 侧字节数不覆盖这些等待。

## 硬上限、软上限如何触发 <a href="#sec-3" id="sec-3"></a>

Redis 7.2 上游样例中，Pub/Sub 类的输出缓冲硬上限为 32 MiB，软上限为 8 MiB、持续时间 60 秒，现场以 CONFIG GET 为准。超过硬上限可导致关闭连接；持续超过软上限达到指定时间也可导致关闭。短时越过软上限又回落和一直不回落，对应不同处理。普通客户端和副本有各自的默认配置，不能从订阅连接的值推断。

提高上限只能为突发流量争取时间，如果消费长期落后，增加的只是内存风险。降低上限则可能更频繁地断开短时变慢的订阅者。Redis Pub/Sub 是最多一次交付：连接断开期间错过的消息不会在重新订阅后自动补发。验收时要同时看服务端连接内存、应用消费速率和业务能否容许消息缺口。

## 继续阅读 <a href="#sec-4" id="sec-4"></a>

* [从客户端尾延迟到服务端证据](latency-service-objectives.md)
* [Redis 客户端输出缓冲限制](https://redis.io/docs/latest/develop/reference/clients/) 与 [CLIENT LIST 字段](https://redis.io/docs/latest/commands/client-list/)
* [Redis 7.2.17 默认配置](https://github.com/redis/redis/blob/7.2.17/redis.conf) 和 [Pub/Sub 交付语义](https://redis.io/docs/latest/develop/pubsub/)
