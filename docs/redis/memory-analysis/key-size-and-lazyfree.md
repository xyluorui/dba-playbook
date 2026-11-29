# 大 key、热 key 与异步释放的内存路径

> 适用 Redis 7.2.x · 单机、主从与 Cluster 数据节点，扫描和计量均按节点
>
> 草稿 · 更新 2026-11-28 · 标签 内存、容量、慢查询

相关术语：bigkey、hotkey、大键、热点key、热点键、lazyfree、unlink、DEL、内存碎片、rss

## 大 Key、热 Key 与异步释放 <a href="#concept-redis-bigkey" id="concept-redis-bigkey"></a>

**概念** 大 Key 衡量单对象的字节或元素数。热 Key 衡量访问频率与负载集中度。异步释放处理的是对象删除开销。

**设计原理**

* **成本** 大对象使遍历、传输或释放变重。高频访问同一个 key 会集中消耗它所在节点的资源。
* **生命周期** UNLINK 先从键字典摘除对象，释放较贵的对象由后台线程处理。对象释放后内存页可能继续留在分配器中。

**流程图**

```mermaid
flowchart TB
  accTitle: 大 Key、热 Key 与异步释放
  accDescr: 大 Key 看字节和元素数，热 Key 看访问频率。异步释放先摘除 key，再处理内存。
  A["观察一个 key"] --> B["大：字节数、元素数"]
  A --> C["热：频率与集中度"]
  B -->|UNLINK 大对象| D["主线程先从键字典移除"]
  D --> E["后台释放对象资源"]
```

大 Key 看字节和元素数，热 Key 看访问频率。异步释放先摘除 key，再处理内存。

**详解与参考**

大 key 衡量一个对象保存和传输多少内容，热 key 衡量访问有多集中。删除了多少字节、分配器释放了多少字节、RSS 又降了多少，是同一作用链上的不同观测点。

## 大小至少要记录两个量 <a href="#size" id="size"></a>

String 的 `STRLEN` 为内容字节数，Hash 的 `HLEN` 为字段数，集合长度也只是元素个数。相同字段数可有不同值长度和编码。`MEMORY USAGE` 估算 key 及其 value 的内存字节，包括部分管理开销。嵌套值默认抽取 5 个样本。SAMPLES 0 遍历全部元素，可能增加大容器的主线程开销。容量归因应同时记录 key 数量、代表性分位的占用及总增量，例如新增 1000 个各约 20 KiB 的 key 约增加 19.5 MiB，尚需核对进程其他开销。

## 频率与大小独立 <a href="#heat" id="heat"></a>

一个 60 字节的值如果吸收大部分访问，仍可能打满一个节点的网络或处理能力。可先用客户端按 key 或业务维度采样。redis-cli --hotkeys 依赖 LFU 淘汰策略维护的近似频率计数，不能直接换算成精确 QPS。也不宜只为扫描修改生产的 `maxmemory-policy`，因为策略本身会改变内存压力下的行为。一个占 50 MiB 但很少访问的 key，则更可能在全量读取、释放或后台复制时带来开销。

## 扫描如何控制成本 <a href="#sampling" id="sampling"></a>

在目标数据节点上可用 redis-cli --bigkeys 检查各类型的候选。它基于 `SCAN`，对容器主要看元素数量，对 String 看长度。不同类型的“最大”取的是不同单位。抽到候选再用 `MEMORY USAGE` 验证字节，并为扫描安排速率、节点范围和可退出的窗口。`SCAN` 渐进遍历，迭代结果可能有重复，数据变化期间也不是全库快照。详见 [SCAN 的一致性边界](../solutions/migration-governance/scan-consistency.md)。Cluster 需对相应节点分别采集。

## 从键字典摘除与后台释放是两步 <a href="#lazyfree" id="lazyfree"></a>

`DEL` 默认同步释放对象的资源。`UNLINK` 首先让 key 从键字典消失，再将需要较多释放工作的对象交给后台线程，便宜的小对象仍可能同步释放。Redis 7.2 的 `lazyfree-lazy-user-del` 默认 no，显式改为 yes 会改变普通 `DEL` 的释放方式。可用 redis-cli `CONFIG GET` `lazyfree-lazy-user-del` 核对。异步释放能减轻命令阻塞，却可能让待释放对象暂时堆积。可用 `INFO memory` 看 `lazyfree_pending_objects`、`used_memory` 与 `used_memory_rss`。RSS 保留情况还取决于 [分配器与碎片](allocator-fragmentation.md)。

## 官方参考 <a href="#references" id="references"></a>

* [redis-cli 扫描大 key 与热 key](https://redis.io/docs/latest/develop/tools/cli/)
* [MEMORY USAGE](https://redis.io/docs/latest/commands/memory-usage/)
* [SCAN](https://redis.io/docs/latest/commands/scan/)
* [UNLINK](https://redis.io/docs/latest/commands/unlink/)
* [Redis 7.2.17 异步释放实现](https://github.com/redis/redis/blob/7.2.17/src/lazyfree.c)
* [Redis 7.2.17 配置](https://github.com/redis/redis/blob/7.2.17/redis.conf)

返回 [本章导读](memory-attribution.md) · [知识地图](../overview.md)
