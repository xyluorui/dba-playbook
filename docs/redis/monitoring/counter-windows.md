# 怎样从两次 INFO 采样得到区间命中率

> 适用：Redis Open Source 7.2.x，单机、主从、Sentinel 数据节点和原生 Cluster；同一进程内做差分。
>
> 草稿 · 更新 2026-11-25 · 标签 监控、告警

INFO stats 里有 keyspace\_hits 和 keyspace\_misses。直接把两个当前值代入公式，得到的是整段计数历史的比例，不能回答“刚才五分钟回源为何增加”。要把累计量还原成一个具体时间窗内的查找次数。

## 先定义什么叫一次命中 <a href="#sec-1" id="sec-1"></a>

7.2 在参与统计的数据库读查找上计数：目标键存在时计 hit，不存在时计 miss。有些内部查找会跳过统计。一条 MGET 可以导致多次键查找；读取业务对象时还可能包括本地缓存、二级缓存、回源和重试。Redis 维度的分母是参与计数的键查找，业务维度的分母可是一笔完整请求，两者需要分别定义。

在本机专用测试单机先写入一个已知键，使用两个确定不存在的键作为对照。用 INFO server 记录 run\_id，前后两次 INFO stats 只摘取 hits、misses；测试期间不要让其他客户端访问数据。

```bash
redis-cli -p 6379 SET demo:kept yes
redis-cli -p 6379 INFO server
redis-cli -p 6379 INFO stats
redis-cli -p 6379 MGET demo:kept demo:absent-a demo:absent-b
redis-cli -p 6379 INFO stats
```

预期这一次 MGET 新增 1 次命中、2 次未命中，窗口命中率为 1/3。若直接用从启动以来的累计数做除法，结果可能非常接近 100%，完全掩盖本次窗口。真实线上其他客户端也会增加计数，因此无法从节点级统计单独重建某个请求。

## 做差、聚合、解释无效窗口 <a href="#sec-2" id="sec-2"></a>

令每节点在时刻 t0、t1 的累计值分别为 H0、M0 和 H1、M1。区间命中率为 `(H1 − H0) / ((H1 − H0) + (M1 − M0))`。若分母为零，就记录“无查找样本”。节点更换、计数清零、进程重启、采样缺失均应打断该序列；累计值倒退是明显信号，但计数重置后快速增长也可能不倒退，所以还要观察 run\_id、运行时长和运维事件。

假设同一分钟 A 分片命中 90 次、未命中 10 次，B 分片命中 1 次、未命中 9 次。全局参与查找共 110 次，命中 91 次，得到 82.7%。简单平均 90% 和 10% 得到 50%，会把查找量相差十倍的两个分片视为同等权重。按实际服务读取的节点汇总，记录副本读流量是否计入；只采主节点会遗漏去往读副本的流量。

## 区间未命中升高应该核对什么 <a href="#sec-3" id="sec-3"></a>

先看未命中次数和上游回源次数的增量能否对应。对照同窗口的 expired\_keys、evicted\_keys，以及应用发布、流量来源和新 key 比例。过期计数增长有可能是正常 TTL；淘汰增多则需继续检查 maxmemory 及节点计费量。上游未必每次都真的回源，因为应用可能合并同一 key 的并发请求、设有负缓存或在故障时拒绝请求。

设告警时保留分子、分母和时间窗，使收到告警的人知道这个百分比来自多少样本。把同一个移动窗口内的应用请求量、回源量、端到端延迟作为对照，才能判断是否已产生用户影响。

**个人实验验证（Redis 7.2.17）。** 对一个已有键和两个缺失键执行一次 MGET，在没有其他访问的隔离单机测得 hits 增 1、misses 增 2。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[怎样用 Redis 指标解释告警并确认恢复](metrics-and-alerts.md)。

* [Redis INFO 的 stats、uptime 与进程字段](https://redis.io/docs/latest/commands/info/)
* [Redis 7.2.17 键查找更新 hits 与 misses 的位置](https://github.com/redis/redis/blob/7.2.17/src/db.c)
* [MGET 的按键返回行为](https://redis.io/docs/latest/commands/mget/)
