# Lua 脚本、Redis Functions 与原子执行

> 适用 Redis 7.2.x · 单机、主从和 Cluster 数据节点。Functions 自 7.0 起
>
> 草稿 · 更新 2026-11-28 · 标签 事务、慢查询

脚本和函数允许代码读到 Redis 的值后立即计算下一步，整个执行期间不会插入其他客户端的普通命令。原子执行在这里描述并发可见性，错误处理和崩溃后的可恢复性有各自的边界。

## 服务端如何把判断和更新放在一起 <a href="#execution" id="execution"></a>

客户端先 `GET`、再决定是否 `SET` 时，两个请求间可能已经有人更新相同 key。脚本可将读取、比较和写入放进一次服务端执行，避免这段交叉。MULTI / `EXEC` 能把事先确定的一串命令连续执行，队列中的后续参数无法直接借用前一条执行结果。Lua 或 Function 可以按运行时结果分支。Pipeline 减少网络往返，仍由独立命令构成。

## 报错怎样影响已完成的写 <a href="#errors" id="errors"></a>

redis.call 将命令错误作为脚本错误传播。redis.pcall 允许代码获取并判断错误。假设脚本先 `INCR` 成功，随后把一个 String 当作 Hash 执行 `HSET`，后一步会出现类型错误，前一步已经应用。业务写入前可以先校验类型、参数和前置条件。需要补偿时，应设计能正确识别已完成动作的补偿路径。专用 [WATCH 与 EXEC](watch-exec.md) 介绍另一种乐观重试路径。

个人实验验证（Redis 7.2.17 空白单机）。先递增原本不存在的计数 key，再在同一脚本里对一个已有 String 执行 `HSET`。脚本返回 `WRONGTYPE`，重新 `GET` 计数值为 1。

## EVAL、EVALSHA 和 Functions 的生命周期 <a href="#lifecycle" id="lifecycle"></a>

`EVAL` 提供脚本文本。`SCRIPT LOAD` 将脚本放进缓存，`EVALSHA` 通过 hash 引用它。连接切到新主或进程重启后可能收到 `NOSCRIPT`，需要载入或按客户端库策略退回 `EVAL`。Functions 用 `FUNCTION LOAD` 载入命名库，`FCALL` 使用函数名调用。已加载函数作为数据库状态的一部分随持久化和复制传播，实际恢复依赖配置。Redis 7 使用脚本产生的写入效果做传播。

KEYS 参数声明脚本访问的 key，其他参数通过 ARGV 传递，应用不应按运行时字符串随意拼出未声明 key。Cluster 的正常多键脚本使用同一槽的键集合，连接路由依赖这些已声明键。

## 执行时间影响整个节点 <a href="#blocking" id="blocking"></a>

Redis 7.2 的 `busy-reply-threshold` 配置默认 5,000 ms。超过阈值后会进入忙处理路径，其他普通命令可能获得 `BUSY`。阈值本身不会取消脚本。允许 `SCRIPT KILL` 或 `FUNCTION KILL` 的条件包括尚未发生写入。可在目标节点使用 redis-cli `CONFIG GET` `busy-reply-threshold` 核查。盲目上调会延长故障感知。应首先限制单次循环、集合访问规模和返回的数据量。

## 官方参考 <a href="#references" id="references"></a>

* [Redis Lua 脚本](https://redis.io/docs/latest/develop/programmability/eval-intro/)
* [Redis Lua API](https://redis.io/docs/latest/develop/programmability/lua-api/)
* [Redis Functions](https://redis.io/docs/latest/develop/programmability/functions-intro/)
* [Redis 7.2.17 忙阈值配置](https://github.com/redis/redis/blob/7.2.17/redis.conf)

返回 [本章导读](request-execution.md) · [知识地图](../overview.md)
