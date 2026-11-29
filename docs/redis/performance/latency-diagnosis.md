# 把 Redis 慢请求定位到执行、排队或往返

> 适用 Redis Open Source 7.2.x。单机、主从、Sentinel 均连接实际承载请求的数据节点；原生 Cluster 的慢日志和命令计数按分片采集。
>
> 草稿 · 更新 2026-11-25 · 标签 性能、慢查询、监控、内存

客户端的 P99 延迟指一批请求中约 99% 在该时间内返回。要解释尾部的慢请求，应先把端到端耗时拆成等连接、网络往返、服务端排队、命令执行和回包。不同环节可以用不同证据缩小范围。

## 按知识点继续阅读 <a href="#topic-readings" id="topic-readings"></a>

* [Redis 命令复杂度、返回字节与排队](command-cost-model.md)。把元素数量、返回字节、批量开销和主线程排队分别计量。
* [Cache-Aside、缓存一致性与回源放大](cache-aside-semantics.md)。解释缓存读写顺序、陈旧值窗口与集中回源的三种机制。
* [Pipeline 如何用批量请求摊薄网络往返](pipeline-batching.md)：推算一批请求的往返与回复字节，并区分批处理、事务和超时重试。
* [一条请求的哪些时间会进入 SLOWLOG](slowlog-timing.md)：把池等待、排队、命令执行和回包与慢日志的记录区间逐段对齐。

## 把客户端与节点证据放在同一时间窗口 <a href="#where" id="where"></a>

在靠近应用的测试客户端连接目标节点；示例假设节点映射到本机 6379。`--latency` 连续发送小 PING，在短时间采样后用 Ctrl-C 停止。其结果同时包含网络与节点响应，不覆盖应用连接池等待或真实大回复的传输成本。

```bash
redis-cli -p 6379 --latency
redis-cli -p 6379 CONFIG GET slowlog-log-slower-than slowlog-max-len
redis-cli -p 6379 SLOWLOG GET 10
redis-cli -p 6379 INFO commandstats
redis-cli -p 6379 INFO stats
```

7.2 上游慢日志阈值默认 10000 微秒，队列默认保留 128 条。它记录命令实际执行时间，排队、网络读写与客户端取结果的时间不计入。过高的阈值会漏掉大量略慢请求，过低会更快覆盖样本并增加记录开销。慢日志可能包含参数，展示前要脱敏。

| 同一时段看到什么 | 先验证哪条假设 |
| --- | --- |
| 慢日志出现全量集合读取，对应命令 usec 增长 | 取样检查集合有多少成员、一次返回多少字节，核对是否真的需要全量。服务端执行快也可能发出过大的回复。 |
| 单条命令很短，但调用多、客户端批量处理很慢 | 检查是否对每个 key 都串行等待一次往返；同时用连接池队列长度和获取连接耗时排除应用端拥塞。 |
| 多个命令类别同时抖动，慢日志很少 | 对齐 `latest_fork_usec`、后台快照或 AOF 重写开始时间，以及主机 CPU 调度、磁盘、网络。fork 耗时是最近一次事件值，要核对事发时间。 |

`INFO commandstats` 是累计值。同一节点取两个样本，某命令在窗口内平均执行微秒数约为 `Δusec / Δcalls`。分母为零时没有样本；平均值正常仍可能有少量极慢请求，需与慢日志、客户端分位数对照。

## 区分一个很大的 key 和一个很热的 key <a href="#keys" id="keys"></a>

大指占用或成员数，热指访问频率。一个很小的计数器也会因为集中到某个分片而耗尽该节点处理能力。对大对象优先缩小单次读写范围；对读热点可评估短期本地缓存，写热点则要核对能否按业务维度拆分，并处理合并结果的时效性。

```bash
redis-cli -p 6379 --bigkeys -i 0.1
redis-cli -p 6379 MEMORY USAGE demo:profile
redis-cli -p 6379 SCAN 0 MATCH 'demo:*' COUNT 100
```

以上连接目标数据节点；SCAN 继续传入返回游标直到 0，单次返回空集合也要继续。bigkeys 按类型找元素数或字符串长度较大的候选，再用 MEMORY USAGE 估算字节。在已有 LFU 策略的实例才可用 `redis-cli -p 6379 --hotkeys -i 0.1` 查看频率候选；其他策略可用客户端按 key 脱敏采样。扫描完整数据集会耗 CPU 和网络，要低峰限速并逐分片进行，避免同时扫描整个集群。

## 何时用 pipeline 缩短一批请求 <a href="#pipeline" id="pipeline"></a>

假设需要读取多个彼此独立的 key。串行模式每发一个 GET 就等待回复，往返延迟反复叠加。pipeline 在同一连接连续发送一批独立请求，然后按序收取回复，压缩的是往返与系统调用成本，每条命令仍按节点的执行规则运行。Cluster 客户端需要按节点分组。

按回复总字节和客户端可以接受的等待时间限制批量大小。批次太大时，服务器要在输出缓冲区暂存未发送回复，后排请求也会更久才拿到结果。若第二条命令必须先读取第一条回复才能构造，单纯 pipeline 无法消除这个依赖；可先检查能否用单个原子命令表达需求。

用相同请求量、键分布与回复大小比较两种实现，分别记录整批耗时、单请求 P99、错误率和输出缓冲占用。避免通过增加并发把压力转移到服务端队列。内存指标读法见[内存与大 key 分析](../memory-analysis/memory-attribution.md)。

## 官方参考 <a href="#references" id="references"></a>

* [命令执行、fork 与延迟](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)
* [SLOWLOG GET 与执行耗时口径](https://redis.io/docs/latest/commands/slowlog-get/)
* [Pipeline 的往返节省与批量边界](https://redis.io/docs/latest/develop/using-commands/pipelining/)
* [redis-cli 扫描、延迟采样及限速选项](https://redis.io/docs/latest/develop/tools/cli/)
* [INFO 字段、单位与版本](https://redis.io/docs/latest/commands/info/)
* [7.2 上游样例配置与默认参数](https://raw.githubusercontent.com/redis/redis/7.2/redis.conf)
