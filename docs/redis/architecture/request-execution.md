# 一条 Redis 命令怎样读取内存对象

> 适用 Redis Open Source 7.2.x。单机、主从和 Sentinel 的每个数据节点均适用，Cluster 需先定位 key 所在分片。
>
> 草稿 · 更新 2026-11-25 · 标签 架构、内存

同一个节点上，一次读整个集合的请求会让只读一个字段的请求也变慢。理解这个现象要回答三个问题：请求何时轮到执行，命令实际要访问多少元素，以及结果有多少字节要返回。

## 按知识点继续阅读 <a href="#topic-readings" id="topic-readings"></a>

* [RESP、I/O 多路复用与命令执行](resp-and-event-loop.md)。从一条 GET 的字节边界讲到就绪通知、主线程任务与异步回包。
* [String、List 与 Set 的逻辑类型和物理编码](string-list-and-set.md)。区分三个逻辑类型和 SDS、listpack、quicklist、intset 等表示。
* [Bitmap、HyperLogLog 与 Geo 索引](bitmap-hll-and-geo.md)。分别推导位偏移占用、估算去重的误差、地理范围的候选查找。
* [Stream、消费组与 Pub/Sub 的消息语义](stream-and-pubsub.md)。区分消息条目、消费组进度、未确认队列、保留与在线分发。
* [Lua 脚本、Redis Functions 与原子执行](lua-and-functions.md)。解释执行期间的原子性、错误影响、脚本缓存和函数库的生命周期。
* [Redis 字典、哈希冲突与渐进式 Rehash](dictionary-incremental-rehash.md)。按桶计算键的位置，追踪扩容期间的搬迁、访问和扫描。
* [WATCH 与 EXEC 怎样判断并发修改](watch-exec.md)：沿两个客户端的交错顺序区分监视失效、入队错误和执行错误。
* [Hash 的 listpack 如何查找字段并转换编码](hash-listpack.md)：拆解紧凑编码的查找代价，分别用字段数和单值长度触发转换。
* [Sorted Set 怎样用字典与跳表同时支持查分和查排名](sorted-set-skiplist.md)：用跨度计算同分成员的排名，跟踪改分后的索引更新。

## 跟着一次 HGET 走完请求 <a href="#execution" id="execution"></a>

1. **连接就绪。** 客户端发送命令和参数。事件循环借助操作系统的 I/O 多路复用同时关注多条连接，有数据可读的连接才进入处理流程。连接已建立、请求已到达和命令已执行是三个不同的时间点。
2. **执行查找。** 节点定位当前数据库的 key，检查过期状态和对象类型，再按 Hash 的内部编码查找字段。key 或字段不存在时返回空值；对 String 执行 HGET 会返回类型错误。
3. **排队回包。** 结果进入客户端输出缓冲区，套接字可写时再发送。普通命令主体在主线程串行执行。即使开启网络 I/O 线程，耗时的集合遍历仍占用这个节点的命令执行时间，其他连接会等。

一次 HGET 的执行具有原子性。客户端先 HGET 再 HSET 则跨越两个命令，期间其他连接可以改值。需要做数值增量时，用一次 HINCRBY 表达意图，可避免客户端读改写覆盖彼此的更新。

## 按要回答的问题选择数据结构 <a href="#structures" id="structures"></a>

| 业务要问什么 | 类型与命令 | 数据增长时关注什么 |
| --- | --- | --- |
| 某个对象的一项属性是什么 | Hash，HGET 按字段取，HMGET 取指定的几个字段 | HGETALL 会读取并返回全部字段和值，返回成本随对象增长。 |
| 某成员是否出现过 | Set，SISMEMBER 做成员判断 | SMEMBERS 将所有成员放进一次回复，集合相交的成本还受参与集合大小影响。 |
| 队列的头一个，或排名靠前的几个是谁 | 按插入顺序消费用 List；按分数排序、按排名取范围用 Sorted Set | 取完整范围会扩大遍历和回包。取前十用有限区间，区分 List 的位置和 Sorted Set 的分值。 |
| 单个计数或整块值是多少 | String，INCR 或 GET | GET 的查找复杂度不会反映值传输的字节数。只改对象中的一个字段时，整块重写还会增加流量。 |

类型是客户端的契约，编码是 Redis 节省内存或加速查找的实现。小 Hash 在 7.2 的常规配置下可用连续存放字段和值的 listpack；元素数量或单个值长度超过配置条件后可转为哈希表。紧凑编码减少指针开销，但字段查找可能要顺序遍历。删除一些字段后应重新观察编码，不能从当前大小反推编码。

## 在隔离实例对照类型、编码和读取范围 <a href="#observe" id="observe"></a>

在本机已启动的独占测试单机执行，端口 6379、DB 0。以下命令写入教学用 key，请使用空的演示命名空间。

```bash
redis-cli -p 6379 HSET demo:profile lang zh visits 1
redis-cli -p 6379 TYPE demo:profile
redis-cli -p 6379 OBJECT ENCODING demo:profile
redis-cli -p 6379 HINCRBY demo:profile visits 1
redis-cli -p 6379 HGET demo:profile visits
redis-cli -p 6379 HLEN demo:profile
redis-cli -p 6379 CONFIG GET hash-max-listpack-entries hash-max-listpack-value
```

先用 TYPE 决定可调用的命令，再读 OBJECT ENCODING。按上面顺序在空库运行，visits 应从 1 增至 2，HLEN 仍是 2。7.2 官方样例的两个阈值分别为 512 个字段和 64 字节；单个字段名或值过长也会触发转换。调大阈值会让更大的对象保留线性查找，应先对代表性字段数测延迟和字节占用。

## 为什么一个小请求也会慢 <a href="#followup" id="followup"></a>

假设 HGET 本身通常很快，恰好排在返回整个大集合的命令后面。客户端记录的耗时会包含等待，而该 HGET 自身的执行时间可能达不到慢日志阈值。要区分命令执行、排队与回包，请对照[命令延迟诊断](../performance/latency-diagnosis.md)。要比较键的元素数和实际分配字节，请看[内存归因](../memory-analysis/memory-attribution.md)。

**个人实验验证。** 在隔离的 Redis 7.2.17 单机空库验证上述 Hash 示例。TYPE 为 hash，OBJECT ENCODING 为 listpack，更新后 visits 和字段数均为 2。

## 官方参考 <a href="#references" id="references"></a>

* [数据类型与访问方式](https://redis.io/docs/latest/develop/data-types/)
* [OBJECT ENCODING 的返回值与编码](https://redis.io/docs/latest/commands/object-encoding/)
* [HINCRBY 的原子增量语义](https://redis.io/docs/latest/commands/hincrby/)
* [紧凑对象编码与内存优化](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/memory-optimization/)
* [命令执行、fork 与延迟](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/)
* [7.2 上游样例配置与默认参数](https://raw.githubusercontent.com/redis/redis/7.2/redis.conf)
