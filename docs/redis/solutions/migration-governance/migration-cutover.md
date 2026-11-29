# Redis 迁移：追平数据、切换写入与回退

> 适用：Redis Open Source 7.2.x，单机、主从、Sentinel 及迁入原生 Cluster。以下为方案设计与演练判据。
>
> 草稿 · 更新 2026-11-25 · 标签 迁移、升级、安全

迁移 Redis 时最容易遗漏的是复制开始之后仍在发生的变化。快照里的 key 已经搬完，可能仍有新写入、删除和到期事件在路上。确定谁能写、怎样证明目标追平、哪个时刻还能回退，比比较两边的 key 总数更重要。

## 先选迁移单位 <a href="#sec-1" id="sec-1"></a>

| 数据和拓扑 | 可评估的路径 | 需要单独证明 |
| --- | --- | --- |
| 可重建缓存，新旧都能访问同一可信源 | 受控预热、按租户或流量批次切换 | 缓存冷启动时的源库余量、热点与 TTL 分散情况。 |
| 同一逻辑数据集，单机或主从迁移到兼容版本 | 全量同步加增量追赶，在约定的写入边界切换 | 新旧版本的复制兼容性、旧主写入的截止位置、切换后客户端只写新主。 |
| 从多逻辑库搬到 Cluster，或同时改变 key 设计 | 按业务域映射、转换并对账；必要时使用经验证的迁移工具 | Cluster 只支持 DB 0，同名 key 的冲突、跨槽操作、脚本和客户端行为。 |

Streams 的消费组、待确认消息，带 TTL 的会话，以及应用侧的去重记录，都是业务状态。仅导出显示在页面上的字段会丢掉这些信息。模块类型、Functions、脚本加载方式、ACL 和证书也应分别核对。迁移工具必须说明每类对象或配置怎样转移。

## 怎么证明目标追平 <a href="#sec-2" id="sec-2"></a>

在同一复制历史上，记录源主节点的复制 ID 和偏移，再确认目标副本处于连接状态、全量同步已经结束。源端持续写入时，两次先后取样的偏移可能暂时相等。可靠的切换需要定义写入截止点并排空已发出的请求，再对照该截止点确认目标已覆盖；切换期间旧入口必须受控。独立集群或逻辑搬运的偏移不可直接相减，应采用迁移工具的检查点及业务事件对账。

`SCAN` 的完整迭代可能重复返回 key，遍历过程中变动的数据也没有一致视图。把它用于有界抽样或安排在已定义的稳定窗口。碰到两边 key 数量不同，先区分 TTL 自然到期、不同分片/逻辑库、真实漏迁，再看类型、集合成员、剩余寿命和业务值。剩余 TTL 需要考虑采样时间差。

## 连接与权限也要随流量验证 <a href="#sec-3" id="sec-3"></a>

下列命令在授权管理机执行，变量指向目标数据节点。Cluster 的 INFO 与 ACL DRYRUN 逐主分片执行。PTTL 查询由槽主返回，在能直连各分片的网络使用 redis-cli -c 跟随重定向。示例用户名须在目标预演环境已存在；使用管理身份模拟该用户能否读指定 key，不会读取或更改其值。

```bash
redis-cli -h "$TARGET_HOST" -p "$TARGET_PORT" INFO replication
redis-cli -h "$TARGET_HOST" -p "$TARGET_PORT" ACL DRYRUN demo-reader GET 'demo:{42}:session'
redis-cli -c -h "$TARGET_HOST" -p "$TARGET_PORT" PTTL 'demo:{42}:session'
```

`ACL DRYRUN` 自 Redis 7.0 提供，返回可执行只表示命令和 key 权限通过，还要用真实应用连接方式验证认证、TLS、连接池和拓扑发现。`PTTL` 的非负结果为剩余毫秒数，−1 表示无到期时间，−2 表示不存在；前两种状态不能在迁移后悄悄互换。

## 把回退分成两个时刻 <a href="#sec-4" id="sec-4"></a>

**目标还未接受新写入。** 核对旧端状态和未决请求后，可让客户端继续使用旧端。测试中要包含长连接或旧连接池，避免一部分进程仍写入关闭的入口。

**目标已接受新写入。** 原主随后会缺少新数据。此时仅切回地址会丢更新，应先冻结有风险的写入，按预先验证的反向同步或业务重放路径追平，再决定回切。若升级后存在旧版本无法读取的类型或持久化格式，应在变更前另行证明回退路径。

验收清单要记录每个业务域的写入负责人、切换边界、最后核对的事件、差异解释和恢复流量的条件。对于允许重建的缓存，还要确认回源量回落；对于有唯一状态的数据，补齐业务对账后才能结束迁移窗口。

## 知识点详解 <a href="#detail-reading" id="detail-reading"></a>

用 key 的生命周期和一次迁槽解释游标、重复、遗漏及抽样边界。 [为什么 SCAN 不能直接作为迁移清单](scan-consistency.md)

## 延伸阅读 <a href="#sec-5" id="sec-5"></a>

* [分片键与多 key 客户端兼容性](../scaling-routing/sharding-and-routing.md) 和 [独立备份与恢复验收](../backup-recovery/restore-rehearsal.md)
* [Redis 复制与部分重同步](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/) 和 [Cluster 规范](https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/)
* [SCAN 的遍历保证](https://redis.io/docs/latest/commands/scan/)、[ACL DRYRUN](https://redis.io/docs/latest/commands/acl-dryrun/) 和 [PTTL](https://redis.io/docs/latest/commands/pttl/)
