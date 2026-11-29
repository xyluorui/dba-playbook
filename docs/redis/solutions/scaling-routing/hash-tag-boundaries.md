# 从 key 的字节算出 Cluster 哈希槽

> 适用：Redis Open Source 7.2.x，原生 Cluster。
>
> 草稿 · 更新 2026-11-25 · 标签 集群、架构

两个购物篮 key 使用同一个租户字段，为什么 MGET 仍报 CROSSSLOT？Cluster 读取的是 key 的实际字节。先从字节串中取出参与哈希的部分，算出槽号，再查槽表找到节点。业务命名约定只有满足解析规则才会影响第一步。

## 手算参与哈希的字节 <a href="#sec-1" id="sec-1"></a>

在 Redis 7.2 原生 Cluster，先寻找第一个左花括号，再从它后面寻找第一个右花括号。两者之间至少有一个字节时，只对中间的字节计算 CRC16，并取模 16384。如果没有配对或第一对中间为空，就对整个 key 哈希；算法不会跳过空花括号去找下一对。它也不把花括号当成可递归嵌套的结构。

| key（教学输入） | 参与哈希的字节 | 推导 |
| --- | --- | --- |
| cart:{42}:summary 与 cart:{42}:items | 42 | 两者都落到槽 8000，可以一起做同槽多 key 操作。 |
| cart:{42}{99} | 42 | 在第一个右花括号处已经确定范围，后面的部分不参与。 |
| cart:{}:{42} | cart:{}:{42} | 第一对为空，整串参与哈希，槽号 9749。 |
| cart:{{42}} | {42 | 第一个右花括号就结束，从第一个左括号后开始取值，槽号 14265。 |

取模存在碰撞。因此，同一 tag 一定得到同一槽，不同 tag 却可能得到同一槽；设计时不能依赖偶然碰撞。能否把同一条命令发送成功，取决于涉及的槽是否相同，即使两个不同槽当前由同一个主节点负责也一样。

## 在建 key 前验证设计 <a href="#sec-2" id="sec-2"></a>

在管理机连接任一隔离 Cluster 数据节点。KEYSLOT 在本地计算槽号，输入的 key 可以不存在。

```bash
redis-cli -h "$NODE_HOST" -p "$NODE_PORT" CLUSTER KEYSLOT 'cart:{42}:items'
redis-cli -h "$NODE_HOST" -p "$NODE_PORT" CLUSTER KEYSLOT 'cart:{}:{42}'
redis-cli -h "$NODE_HOST" -p "$NODE_PORT" CLUSTER KEYSLOT 'cart:{{42}}'
```

**个人实验验证（Redis 7.2.17）。** 在启用 Cluster 的隔离节点上执行 CLUSTER KEYSLOT，上表四种输入依次得到 8000、8000、9749、14265。这个命令验证的是映射函数，不依赖槽是否已分配。

给 key 命名时先列出必须原子完成的那一次操作。例如一次修改同一购物篮的摘要和明细，以购物篮编号为 tag 可以满足条件。若把所有购物篮统一写成 {cart}，整套业务写入就集中在一个槽上，加分片也无法拆开这个槽。反过来，购物篮与全局库存若必须跨篮更新，不能仅靠给两个新前缀“碰巧同节点”来保证原子性，需要重新定义数据归属或事务边界。

## 客户端拆单会改变哪些含义 <a href="#sec-3" id="sec-3"></a>

有的客户端能把一次批量读拆成多个单槽请求，再按原顺序拼接结果。这样可减少调用方代码，但不同分片读到的时刻可能不同。对写入、事务和 Lua 脚本，拆单还可能出现部分成功；应用必须明确如何确认和补偿。迁槽期间即使同槽也可能临时分散在源和目的节点：槽号本身没变，变化的是服务位置和客户端的重试行为。

## 继续阅读 <a href="#sec-4" id="sec-4"></a>

* [扩容与热点如何影响分片设计](sharding-and-routing.md)
* [Cluster 规范中 hash tag 的完整解析规则](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)
* [CLUSTER KEYSLOT](https://redis.io/docs/latest/commands/cluster-keyslot/)
