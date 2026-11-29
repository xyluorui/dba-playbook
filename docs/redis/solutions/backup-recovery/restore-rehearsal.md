# Redis 备份恢复：选定恢复点并核对业务数据

> 适用：Redis Open Source 7.2.x，单机、主从及原生 Cluster 的分片备份。以下为方案设计与演练判据。
>
> 草稿 · 更新 2026-11-25 · 标签 备份恢复、持久化、集群

如果误删操作已复制到全部副本，自动切主只会让另一个节点提供同样缺少数据的视图。恢复设计要先确认正确状态保存在哪里、它对应什么时刻，以及把它送回应用需要多久。

## 用恢复目标反推要保留的材料 <a href="#sec-1" id="sec-1"></a>

| 希望应对的情况 | 应保留什么 | 能恢复到哪里 |
| --- | --- | --- |
| 可从源库重建的缓存整组丢失 | 重建输入、限流策略、热门数据的预热方式 | 由源库状态重建，是否达标取决于源库余量和回填耗时。 |
| 误写需要回到之前的状态 | 按时间保留的独立 RDB 快照、时间戳和校验摘要 | 恢复到选中快照的取样时点。两个快照之间的修改需要从业务记录补回。 |
| 进程或盘故障，希望保留最近写入 | 可独立取回的 AOF 文件集、加载配置和版本信息 | 加载到文件集中可重放的末尾，取决于归档时机、刷盘策略和文件完整性。 |

RPO 表示业务可接受的最大数据损失窗口。计算时要用故障域之外**最新可用**的备份时点，不能只看本机最近保存时间。RTO 包含取回文件、准备环境、加载、核验以及客户端恢复服务的全程。

## 一份可以加载的备份包含哪些文件 <a href="#sec-2" id="sec-2"></a>

RDB 在快照开始时取得数据视图，完成后用临时文件替换最终文件。可复制已经完成的 RDB，并记录产生时间、来源节点及其角色。Redis 7.2 的 `save` 控制定时快照触发条件；设为空时还可以显式生成快照。若备份取自副本，还需把复制延迟计入恢复点。

`appendonly yes` 才会持续写 AOF。7.0 起，多段 AOF 在 `appenddirname` 指定的目录中，用 manifest 指定基础文件和增量文件。重写可能更换这组文件；备份应使用一致的存储快照，或按官方流程保证复制整个目录期间不会发生重写。只复制一个当前增量文件缺少初始状态。若同时启用 RDB 与 AOF，正常启动优先加载 AOF，恢复测试应明确本次实际加载哪一份材料。

Cluster 应保留各主分片、对应槽范围和快照时点。不同分片各自拍快照不保证跨分片在同一时刻。存在跨分片业务约束时，需约定可重放的业务边界、协调写入，或设计恢复后的对账方法。重写压缩历史，任意时间点回退不能单凭一份当前 AOF 来承诺。

## 检查备份产生条件 <a href="#sec-3" id="sec-3"></a>

在有授权的管理机执行；变量指向实际出备份的数据节点。Cluster 按分片分别采集。以下均为只读，文件和摘要另由备份系统核对。

```bash
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" CONFIG GET save appendonly appendfsync appenddirname dbfilename
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" INFO persistence
redis-cli -h "$DATA_HOST" -p "$DATA_PORT" INFO replication
```

`rdb_last_bgsave_status` 表示上次后台保存结果，`rdb_bgsave_in_progress` 表示此刻是否仍在保存。若 AOF 已启用，再核对 `aof_last_write_status` 和 `aof_rewrite_in_progress`。这些字段说明节点本地状态；异地仓库的对象是否存在、校验摘要是否匹配，需要独立检查。

**隔离验证（Redis 7.2.17）。** 先写入一个标记并生成 RDB，再写入第二个标记，同时开启 AOF 且逐次刷盘。将 RDB 和完整的多段 AOF 目录分别加载到两个独立空实例。前者只读到第一个标记，后者读到两个。这验证了两份材料的恢复终点，异地归档时差和恢复耗时需要在实际部署中测量。

## 在恢复副本上验证业务含义 <a href="#sec-4" id="sec-4"></a>

1. 选择一个目标时刻，列出应有的分片和文件。核对版本、模块依赖、摘要和时区；把文件加载到与生产流量、复制组隔离的环境。
2. 检查启动日志和各分片可服务状态。对照已知样本核对类型、值或集合成员数；对会过期的 key 用绝对过期时点解释差异，加载时已到期的 key 可以消失。
3. 对误删场景，分别验证删除前应存在的对象和此后合法新增的对象。直接用旧快照替换当前库会撤销其他合法修改；若要回补少数对象，需要单独处理冲突和剩余 TTL。
4. 记录取回、加载、核验、应用恢复各阶段耗时，以及最后能确认的数据时刻。验收证据应包含实际文件和业务核验结果，这些只能由对应环境的演练给出。

## 知识点详解 <a href="#detail-reading" id="detail-reading"></a>

按保存、到期和加载三个时刻核对缺失键、绝对时刻与永久键。 [RDB 恢复后，key 的 TTL 从哪里继续](expiry-after-restore.md)

## 延伸阅读 <a href="#sec-5" id="sec-5"></a>

* [RDB 与 AOF 的恢复边界](../../persistence/recovery-boundaries.md)
* [Redis 持久化与多段 AOF 备份要求](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
* [Redis 7.2 配置示例](https://raw.githubusercontent.com/redis/redis/7.2/redis.conf) 和 [INFO persistence 字段](https://redis.io/docs/latest/commands/info/)
