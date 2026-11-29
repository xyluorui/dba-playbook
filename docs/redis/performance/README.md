# 性能优化

慢查询、大 key、热 key、pipeline。

## 索引

| 文档 | 说明 | 更新时间 |
|------|------|----------|
| [把 Redis 慢请求定位到执行、排队或往返](latency-diagnosis.md) | 对照慢日志与端到端延迟，区分大 key、热 key 和串行往返。 | 2026-11-25 |
| [Pipeline 如何用批量请求摊薄网络往返](pipeline-batching.md) | 推算一批请求的往返与回复字节，并区分批处理、事务和超时重试。 | 2026-11-25 |
| [一条请求的哪些时间会进入 SLOWLOG](slowlog-timing.md) | 把池等待、排队、命令执行和回包与慢日志的记录区间逐段对齐。 | 2026-11-25 |
| [Redis 命令复杂度、返回字节与排队](command-cost-model.md) | 把元素数量、返回字节、批量开销和主线程排队分别计量。 | 2026-11-28 |
| [Cache-Aside、缓存一致性与回源放大](cache-aside-semantics.md) | 解释缓存读写顺序、陈旧值窗口与集中回源的三种机制。 | 2026-11-28 |

> 写作规范见仓库根目录 `AGENTS.md` 与 `CONTRIBUTING.md`。
