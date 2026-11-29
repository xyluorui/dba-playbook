# 一条请求的哪些时间会进入 SLOWLOG

> 适用：Redis Open Source 7.2.x，单机、主从、Sentinel 数据节点和原生 Cluster。
>
> 草稿 · 更新 2026-11-25 · 标签 性能、慢查询、监控

请求在应用侧花了 30 ms，而 SLOWLOG 找不到它。要判读这件事，先把一个普通非阻塞命令的路径画成时间线。慢日志只记录其中一段，即使阈值配置正确，其他段花掉的时间也不会出现在这条日志中。

## 哪两个时刻构成一次慢日志耗时 <a href="#sec-1" id="sec-1"></a>

应用等待连接池、把命令发往服务器、服务器等待轮到该命令、实际调用命令实现、向客户端传输响应、应用解码消费。这几段可以分别变慢。命令开始执行到命令处理完成的耗时由服务器记录，包含遍历数据结构、创建响应等执行工作。客户端网络往返和真正通过套接字发送回复的 I/O 都在这个计时范围之外。此处分段针对普通命令，不宜据此套用阻塞命令的等待时间。

假定同分片有 A、B 两个请求。A 遍历大集合，B 的 GET 在队列中等待。B 得到执行后仅访问一个小 String。即使 B 在应用端比平时多等了几十毫秒，服务端给 B 记录的执行时间仍可能很短；要在同一窗口检查 A 或其他占用主线程的工作。客户端自己的连接池排队也可能产生近似现象。

## 读取最近一条记录需要哪些条件 <a href="#sec-2" id="sec-2"></a>

一条记录至少要满足节点正确、阈值覆盖、记录仍在队列内。7.2 默认 `slowlog-log-slower-than 10000`，单位微秒，即 10 ms；设置为 0 可记录所有可记录命令，负值关闭记录。`slowlog-max-len` 默认 128，超过上限时旧条目被移出。调低门槛会增加记录开销并使有限的队列更快轮换，调大队列会增加内存和参数信息的保留范围。

在管理机只连接目标数据节点，Cluster 逐分片执行；可以先确认哪一段请求被路由到哪个节点。命令样本可能含业务参数，保存时应脱敏。

```bash
redis-cli -p 6379 CONFIG GET slowlog-log-slower-than slowlog-max-len
redis-cli -p 6379 SLOWLOG LEN
redis-cli -p 6379 SLOWLOG GET 5
redis-cli -p 6379 INFO commandstats
```

GET 返回记录 ID、时间戳、微秒耗时、命令参数等。按 ID 辨别是否看到了新记录，注意重启后进程身份可能改变；LEN 是当前保留条数，达到上限后即使一直新增长命令，长度也可保持不变。commandstats 的 calls、usec 做区间差分可以补充平均执行成本，但平均值看不到稀少的长尾。

## 用一个对照决定接下来测哪里 <a href="#sec-3" id="sec-3"></a>

若应用端延迟与相同分片、相近时刻的大量慢命令都升高，先检查命令的访问规模、集合元素数和返回字节。例如怀疑一个 Hash 时，可在已知槽主对目标键查询 HLEN 和 MEMORY USAGE；限速分批 SCAN 找同族候选，避免高峰全量扫描。若服务器执行分布稳定，连接池等待先增长，则从应用端取“开始借连接到借到连接”的分段时间。若只在跨机房客户端升高，比较不同访问路径的往返和传输量。每组推断都应拿另一端独立证据核对。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[把 Redis 慢请求定位到执行、排队或往返](latency-diagnosis.md)。

* [SLOWLOG GET 的时间边界与返回字段](https://redis.io/docs/latest/commands/slowlog-get/)
* [Redis 延迟诊断与多类等待](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)
* [Redis 7.2.17 慢日志实现](https://github.com/redis/redis/blob/7.2.17/src/slowlog.c)
