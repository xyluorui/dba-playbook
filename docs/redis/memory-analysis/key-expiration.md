# Redis 键的惰性过期、主动回收与主从传播

> 适用：Redis Open Source 7.2.x，64 位单机、主从、Sentinel 数据节点及原生 Cluster；逐节点观察。
>
> 草稿 · 更新 2026-11-25 · 标签 内存、复制

相关术语：ttl、过期删除、定期删除、惰性删除、过期策略、expire、active expiration、lazy expiration

## TTL、惰性过期与主动过期 <a href="#concept-redis-expiration" id="concept-redis-expiration"></a>

**概念** TTL 定义 key 的到期时刻。到期键在读取时按不存在处理，实际清理由访问和后台周期推进。

**设计原理**

* **惰性过期** 请求访问一个 key 时检查到期时间，主节点发现过期就处理这个 key。
* **主动过期** 周期性从设置了 TTL 的键中取样，清理无人访问的过期键。Redis 7.2 的 TTL 作用在整个 key。

**流程图**

```mermaid
flowchart TB
  accTitle: TTL、惰性过期与主动过期
  accDescr: 主节点通过访问路径和主动采样发现已经到期的键。
  A["到达 TTL 截止时间"] --> B["有请求访问这个 key"]
  A --> C["主动采样命中该 key"]
  B --> D["发现过期，按不存在处理"]
  C --> E["删除过期 key"]
  D --> E
```

主节点通过访问路径和主动采样发现已经到期的键。

**详解与参考**

一个会话键的 TTL 刚到零，GET 已返回空值，进程内存却没有立刻下降。这涉及三个不同的时刻：绝对到期时刻、Redis 从键空间摘除对象的时刻、分配器把页交还操作系统的时刻。另有副本时，还要记录删除事件在复制流中的位置。

## 先存一个截止时间，再在读路径判定 <a href="#sec-1" id="sec-1"></a>

Redis 7.2 将 key 的到期时间以绝对毫秒时间戳保存在当前逻辑库的过期字典中。假定主节点给 `demo:ticket` 设置期限，且随后没有续期或覆盖。客户端访问时，Redis 在查找 key 的过程中检查期限。若当前命令使用的时间快照已越过截止点，正常主节点按键不存在处理，同时清理过期记录并传播删除。没有到期时间的 key 不进入这部分比较。

教学时序：假定截止时间为 t=1000 毫秒，在 t=990 做普通 GET 仍可看到值；在 t=1010 做 GET，即使后台刚才没扫到这个 key，也应按不存在返回。这叫访问触发的惰性过期。它与“过了多久才有人访问”有关，因此不能单独承担所有过期对象的回收。

## 没有读请求时怎样回收 <a href="#sec-2" id="sec-2"></a>

主节点还会周期运行主动过期循环，在有期限的键集合中增量检查一部分条目。7.2.17 使用过期字典的扫描游标分批推进，而非每次完整遍历所有 key。它记录抽查中已过期的比例：比例高时继续处理更多，接近时间预算就退出，后续循环接着扫描。除了常规周期，在满足条件时还可用较短的快速周期追赶积压。

因此冷 key 可能已不可见、却尚未实际摘除。集中设置同一截止时间会让应回收键在一个窗口内突增，主动检查和删除都要消耗 CPU。`active-expire-effort` 在 7.2 默认为 1、可到 10；提高力度会增加每轮目标工作量和可用预算，可能压低积压，也可能抬高前台尾延迟。`lazyfree-lazy-expire` 默认 no；启用后，具备异步释放条件的大对象可在摘除后把实际释放放到后台。分配器保留页供复用仍可能使 RSS 没有同步下降。

## 主节点怎样让副本遵守相同的删除顺序 <a href="#sec-3" id="sec-3"></a>

普通只读副本保留期限元数据，向本地客户端提供会检查过期的普通读命令时，可以把已经逻辑过期的 key 视为不存在。它通常等待主节点在复制流里发来删除，再从自己的数据结构中移除；在应用来自主节点的复制命令时须遵守主节点给出的先后顺序。副本提升为主后，便能依据保留的绝对期限自行处理过期。

主节点惰性或主动删除时都会产生用于复制的 DEL，开启异步过期释放时可传播 UNLINK；若 `appendonly yes` 则还会写入 AOF。`save` 控制 RDB 自动快照，本身不控制在线 TTL 检查。时钟明显偏移会影响绝对期限的判断，且从副本观察到一次空值并不能证明删除已经复制。

## 用实验证明可见性，再用计数查回收成本 <a href="#sec-4" id="sec-4"></a>

在独占单机运行以下命令，在两段查询之间等待明显超过一秒。若有隔离只读副本，可对同一 key 在副本上再做 GET；Cluster 应查询该 key 的槽主。

```bash
redis-cli -p 6379 SET demo:ticket valid PX 1000
redis-cli -p 6379 PEXPIRETIME demo:ticket
sleep 2
redis-cli -p 6379 GET demo:ticket
redis-cli -p 6379 PTTL demo:ticket
redis-cli -p 6379 INFO stats
```

两秒后 PTTL 应为 −2。单凭该结果分不清“本次 GET 清掉了它”还是“主动周期先清掉了它”。对照相同实例的 `expired_keys` 增量、`expired_time_cap_reached_count` 增量和 `expire_cycle_cpu_milliseconds` 增量，分别观察实际删除数、触及预算的次数和主动循环的 CPU 耗时。另看 used\_memory 与 RSS 的字节差、同窗请求尾延迟。若要验证后台清理，请在隔离实例写入带短 TTL 的一批教学键，随后只查询 INFO，不读取这些键，记录 expired\_keys 是否自行增长。

**个人实验验证（Redis 7.2.17）。** 在隔离主从上给同一教学键设置短 TTL，期限过后主、副本的 PTTL 均为 −2。另写入 12 个短 TTL 键，随后只读取 INFO，主节点的 expired\_keys 仍然增加了 12，验证了无需再次访问这些键即可主动清理。

## 官方依据与延伸阅读 <a href="#sec-5" id="sec-5"></a>

本章导读见[Redis 内存增长来自数据、缓冲还是分配器](memory-attribution.md)。

* [EXPIRE 的绝对期限、惰性与主动过期、复制语义](https://redis.io/docs/latest/commands/expire/)
* [Redis 7.2.17 的主动周期与扫描预算](https://github.com/redis/redis/blob/7.2.17/src/expire.c) 和 [读路径检查与删除传播](https://github.com/redis/redis/blob/7.2.17/src/db.c)
* [INFO 的过期统计字段](https://redis.io/docs/latest/commands/info/)
