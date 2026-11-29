# 架构与原理

单线程模型、IO 多路复用、数据结构实现。

## 索引

| 文档 | 说明 | 更新时间 |
|------|------|----------|
| [一条 Redis 命令怎样读取内存对象](request-execution.md) | 从事件循环、对象编码与命令范围理解请求如何执行。 | 2026-11-25 |
| [WATCH 与 EXEC 怎样判断并发修改](watch-exec.md) | 沿两个客户端的交错顺序区分监视失效、入队错误和执行错误。 | 2026-11-25 |
| [Hash 的 listpack 如何查找字段并转换编码](hash-listpack.md) | 拆解紧凑编码的查找代价，分别用字段数和单值长度触发转换。 | 2026-11-25 |
| [Sorted Set 怎样用字典与跳表同时支持查分和查排名](sorted-set-skiplist.md) | 用跨度计算同分成员的排名，跟踪改分后的索引更新。 | 2026-11-25 |
| [RESP、I/O 多路复用与命令执行](resp-and-event-loop.md) | 从一条 GET 的字节边界讲到就绪通知、主线程任务与异步回包。 | 2026-11-28 |
| [String、List 与 Set 的逻辑类型和物理编码](string-list-and-set.md) | 区分三个逻辑类型和 SDS、listpack、quicklist、intset 等表示。 | 2026-11-28 |
| [Bitmap、HyperLogLog 与 Geo 索引](bitmap-hll-and-geo.md) | 分别推导位偏移占用、估算去重的误差、地理范围的候选查找。 | 2026-11-28 |
| [Stream、消费组与 Pub/Sub 的消息语义](stream-and-pubsub.md) | 区分消息条目、消费组进度、未确认队列、保留与在线分发。 | 2026-11-28 |
| [Lua 脚本、Redis Functions 与原子执行](lua-and-functions.md) | 解释执行期间的原子性、错误影响、脚本缓存和函数库的生命周期。 | 2026-11-28 |
| [Redis 字典、哈希冲突与渐进式 Rehash](dictionary-incremental-rehash.md) | 按桶计算键的位置，追踪扩容期间的搬迁、访问和扫描。 | 2026-11-28 |

> 写作规范见仓库根目录 `AGENTS.md` 与 `CONTRIBUTING.md`。
