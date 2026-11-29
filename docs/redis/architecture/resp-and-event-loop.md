# RESP、I/O 多路复用与命令执行

> 适用 Redis 7.2.x · 单机、主从和 Cluster 数据节点，线程细节按普通 TCP 连接
>
> 草稿 · 更新 2026-11-28 · 标签 架构、慢查询

相关术语：单线程模型、为什么快、事件循环、io多路复用、epoll、io threads、RESP、网络线程

## Redis 单线程与 I/O 多路复用 <a href="#concept-redis-execution" id="concept-redis-execution"></a>

**概念** I/O 多路复用让一个事件循环处理许多连接。Redis 7.2 的键空间命令主要在主线程串行执行。

**设计原理**

* **网络** 事件循环读取就绪 socket，按 RESP 拼成完整命令。可使用 I/O 线程分担部分普通 TCP 读写和解析。
* **执行** 主线程执行命令，再把结果放入连接的输出缓冲。长命令会占用主线程，让别的命令排队。

**流程图**

```mermaid
flowchart TB
  accTitle: Redis 单线程与 I/O 多路复用
  accDescr: 多路复用找出就绪连接。命令主体仍主要在主线程按序处理。
  A["多条连接的 socket"] --> B["事件循环取得就绪通知"]
  B --> C["读取字节并解析 RESP"]
  C --> D["主线程串行执行命令"]
  D --> E["输出缓冲等待写出"]
```

多路复用找出就绪连接。命令主体仍主要在主线程按序处理。

**详解与参考**

一条 Redis 请求既是 TCP 字节流，又是符合 RESP 格式的命令，还会成为主线程上的一个执行任务。拆开 framing、socket 就绪、命令执行三个概念，就能解释为何多连接不等于命令并行。

## RESP 怎样在字节流里划分消息 <a href="#framing" id="framing"></a>

TCP 可以把一条命令分成多次读取，也能把几条命令合到一次读取。RESP 用开头字符区分类型，以长度或元素数表达边界。比如 `GET` k 的编码可以写成 \*2、$3、`GET`、$1、k 五段，每段由 CRLF 分隔。二进制值里即使包含换行，长度声明也能确定值结束的位置。服务器积累到完整命令才分派，请求解析和命令执行是两个步骤。

## RESP2 与 RESP3 的返回类型 <a href="#response-types" id="response-types"></a>

普通连接默认用 `RESP2`。HELLO 3 可以协商 `RESP3`。`RESP2` 主要用数组表示复合结果，`RESP3` 增加 Map、Set、Null 和 Push 等类型。比如同一条命令的逻辑结果是字段到值的映射，客户端要按协商版本解析对应结构。常规请求和响应可按顺序配对，客户端收到 `RESP3` Push 时须作为服务器主动消息处理。RESP 负责表示消息，`TLS` 则负责保护传输通道。

## I/O 多路复用报告哪些 fd 就绪 <a href="#multiplex" id="multiplex"></a>

事件循环把许多 socket 注册到操作系统，在 Linux 通常使用 epoll。事件就绪后才尝试非阻塞读取或写入。可读表示当前有机会读取字节，可能还没有完整命令。可写表示有机会把输出缓冲中的一部分交给内核，客户端也可能尚未收到全部数据。

Redis 7.2 默认 `io-threads`=1，网络处理在主线程，`io-threads-do-reads` 默认关闭。增加 I/O 线程可分担普通 TCP 的部分读写工作，命令的键空间操作主要仍串行执行。网络成为瓶颈时才有压测价值，线程增加也带来调度与同步成本。可在目标数据节点用 redis-cli `CONFIG GET` `io-threads` `io-threads-do-reads` 确认。

## 请求在哪里等待 <a href="#phases" id="phases"></a>

连接数据已到达内核，也可能要等主线程结束上一条命令才被处理。长脚本或一次处理许多元素的命令会扩大这一等待。执行结束后，结果还要等缓冲写出、网络传输、客户端解析。Pipeline 缩短一组命令的往返等待，执行器仍按命令执行。阅读 [Pipeline 的批量大小](../performance/pipeline-batching.md) 与 [慢日志的计时边界](../performance/slowlog-timing.md)。

## 官方参考 <a href="#references" id="references"></a>

* [RESP 协议规范](https://redis.io/docs/latest/develop/reference/protocol-spec/)
* [HELLO](https://redis.io/docs/latest/commands/hello/)
* [Redis 7.2.17 事件循环实现](https://github.com/redis/redis/blob/7.2.17/src/ae.c)
* [Redis 7.2.17 网络读写实现](https://github.com/redis/redis/blob/7.2.17/src/networking.c)
* [Redis 7.2.17 默认配置](https://github.com/redis/redis/blob/7.2.17/redis.conf)

返回 [本章导读](request-execution.md) · [知识地图](../overview.md)
