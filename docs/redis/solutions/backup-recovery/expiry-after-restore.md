# RDB 恢复后，key 的 TTL 从哪里继续

> 适用：Redis Open Source 7.2.x，单机或主从备份在隔离单机恢复，目标关闭 AOF，使用已完成的 RDB。
>
> 草稿 · 更新 2026-11-25 · 标签 备份恢复、持久化

一个带 60 秒 TTL 的会话被保存进 RDB。运维把文件保留一小时，再加载到空实例。这个会话会重新获得 60 秒寿命吗？需要区分文件保存的截止时刻、加载时机器的时钟，以及恢复后实际查询的时刻。

## 把剩余寿命改写成绝对时刻 <a href="#sec-1" id="sec-1"></a>

Redis 7.2 内部以绝对 Unix 时间（毫秒）记录 key 的过期边界，RDB 保存具有过期时间的 key 时也保存其绝对截止时间。下面用相对时间标签演算：在 t=0 给一个会话设 60 秒 TTL；t=10 拍摄包含它的快照。尽管当时剩 50 秒，文件保存的截止点仍是 t=60。若 t=30 在独立主实例加载，剩余约 30 秒；若 t=70 才加载，普通读取应看不到这个会话。停机的时段也消耗了生命周期。

备份的内容时点回答“哪些修改进入文件”，到期时刻回答“加载后哪些 key 仍应可见”。若在备份后应用为会话续期，旧 RDB 没有这次新截止时间。恢复旧文件得到的较早到期结果与原文件一致，不能仅凭它判为备份损坏。

## 设计能区分三种结果的对照 <a href="#sec-2" id="sec-2"></a>

在与原复制组隔离的测试主实例准备三个命名不同的样本：持久 key、很快过期的 key、恢复时仍应存活的长 TTL key。记录主机时钟、备份开始时点和每个样本的绝对截止时间。把一份已完成的 RDB 复制到独立目录；新实例关闭 AOF 并从该 RDB 加载，避免启动时优先选择另一份 AOF。

在管理机将变量指向**恢复目标**，用同一时段的 PTTL 和 PEXPIRETIME 核对。PEXPIRETIME 在 Redis 7.0 及以上可用。Cluster 逐槽路由到对应主节点，本实验用单机。

```bash
redis-cli -h "$RESTORED_HOST" -p "$RESTORED_PORT" PTTL demo:ttl:short
redis-cli -h "$RESTORED_HOST" -p "$RESTORED_PORT" PEXPIRETIME demo:ttl:long
redis-cli -h "$RESTORED_HOST" -p "$RESTORED_PORT" PTTL demo:ttl:persistent
```

PTTL 返回非负数时表示剩余毫秒，−1 表示存在但没有 TTL，−2 表示该 key 不存在。短 TTL 样本如果在取样前已经到期，−2 符合预期；持久样本若也返回 −2，则应检查加载了哪份文件、DB 编号和备份时点。长 TTL 样本两端比较绝对截止时刻更可靠，因为两次读取剩余寿命的时间天然不同。

**个人实验验证（Redis 7.2.17）。** 在隔离源节点同时创建无 TTL、短 TTL 和长 TTL 三个样本，生成 RDB，等短 TTL 到期后加载到新的空实例。短样本 PTTL 为 −2，长样本的 PEXPIRETIME 与源端记录完全相同，无 TTL 样本的 PTTL 为 −1。

## 时钟与恢复策略的两个边界 <a href="#sec-3" id="sec-3"></a>

过期判断依赖墙钟。源机与恢复机时钟偏差大时，同一绝对截止点在两台机器上对应的剩余寿命不同；恢复一整套旧数据到“今天”也会自然淘汰大量已过期会话。用于审计历史的方案若要求重建过去某一时刻的业务视图，需要保留事件历史或相应的离线分析材料。

若数据迁移改用逐 key 搬运，DUMP 的载荷不包含过期时间，调用方必须单独取得截止时刻；RESTORE 的 TTL 参数为 0 时会创建无过期时间的 key。并发续期、删除、两次采样之间的时间差都需要处理。不能把“逐 key 序列化”当成整份 RDB 对过期时间的承诺。

## 继续阅读 <a href="#sec-4" id="sec-4"></a>

* [如何选择并验证恢复材料](restore-rehearsal.md)
* [EXPIRE 的时钟与持久化语义](https://redis.io/docs/latest/commands/expire/) 和 [PEXPIRETIME](https://redis.io/docs/latest/commands/pexpiretime/)
* [DUMP](https://redis.io/docs/latest/commands/dump/) 与 [RESTORE 的 TTL 参数](https://redis.io/docs/latest/commands/restore/)
