# 多段 AOF 重写与崩溃后重放顺序

> 适用：Redis Open Source 7.2.x，单机；主从、Sentinel 与 Cluster 中每个数据节点分别适用。
>
> 草稿 · 更新 2026-11-25 · 标签 持久化、备份恢复

相关术语：bgrewriteaof、aof rewrite、多段aof、base aof、incr aof、manifest、日志压缩

## AOF 重写、Manifest 与恢复 <a href="#concept-redis-aof-rewrite" id="concept-redis-aof-rewrite"></a>

**概念** Redis 7.0 起使用多段 AOF。重写把旧操作历史压缩为等价基础状态，manifest 指定可用于恢复的文件及顺序。

**设计原理**

* **生成基线** 子进程根据 fork 时的数据生成新的 base。父进程把新变更记入 incr。
* **原子切换** 新文件组合就绪后切换 manifest。恢复按有效 manifest 加载 base，再顺序回放 incr。

**流程图**

```mermaid
flowchart TB
  accTitle: AOF 重写、Manifest 与恢复
  accDescr: 子进程产出基线，父进程留下期间的增量。两者准备好后再切换 manifest。
  A["重写开始"] --> B["子进程生成新 base"]
  A --> C["父进程继续写 incr"]
  B --> D["用新 manifest 关联文件"]
  C --> D
  D --> E["恢复时按顺序加载 base + incr"]
```

子进程产出基线，父进程留下期间的增量。两者准备好后再切换 manifest。

**详解与参考**

目录里同时看得见旧基础文件、新增量文件和刚写完的新基础文件。重启时把“看上去最新”的文件依次拼起来，可能少放或重复执行写命令。Redis 7.0 起的多段 AOF 用 manifest 描述当前可重放的文件集合；文件出现在目录中只证明它已经创建。

## 从三次加法看重写前后的两条恢复链 <a href="#sec-1" id="sec-1"></a>

假设 Redis 7.2 已稳定启用 `appendonly yes`，没有正在初始化 AOF。为便于演算，把基础文件叫 B1、增量文件叫 I1。B1 中计数器为 10，I1 包含加 2，当前内存值为 12。以下是文件角色的示意名，实际以本实例清单为准。

| 阶段 | 父进程与子进程在做什么 | 当前有效的加载顺序 |
| --- | --- | --- |
| 发起重写前 | B1 和 I1 已构成完整历史。 | B1 → I1，得到 12。 |
| 准备与 fork | 父进程冲出旧缓冲，打开新 I2 并持久化含 I2 的清单；随后 fork。子进程以值 12 为起点生成新基础 B2。 | B1 → I1 → I2。I2 接收重写期间的新写入。 |
| 子进程工作期间 | 应用又加 3，内存值为 15，该变化追加到 I2。 | 若相应记录已可靠落盘，仍可按旧基础加两段增量还原 15。 |
| 新基础就位并切换清单 | 父进程安装完成的 B2，把已被覆盖的旧增量转为历史文件，持久化新清单后再清理旧文件。 | B2 → I2，即 12 + 3。若再重放 I1 会多算 2。 |

`aof-use-rdb-preamble` 在 7.2 默认开启，重写后的 B2 可用 RDB 编码保存当前数据集，I2 记录命令。该基础文件属于 AOF 集合，与定时 `save` 产生的独立 RDB 分开管理。两种持久化都开启时，正常启动选择 AOF 加载路径。

## 按故障点选恢复材料 <a href="#sec-2" id="sec-2"></a>

子进程失败或新清单尚未切换时，应以仍有效的清单及其引用文件为准。新基础文件已经改成正式文件名，也不能据此忽略旧清单。清单成功切换、旧文件还在等待删除时，新清单的活动链已足够。恢复时先读取活动 BASE（如有），再按清单中的顺序重放活动 INCR，历史文件不属于当前重放链。

原子替换清单解决的是文件代际切换。能重放到哪条写入，还取决于增量末尾成功写出和 fsync 的位置。`appendfsync everysec` 是 7.2 开启 AOF 后的默认策略，在异常掉电或 I/O 阻塞时要考虑丢失窗口；`always` 更频繁同步，代价是写延迟。最后一个增量出现截断与中间一段缺失是不同故障；中间段缺失无法通过丢掉尾部来补全。不要在唯一备份上试修。

## 在隔离数据节点检查同一代文件 <a href="#sec-3" id="sec-3"></a>

```bash
redis-cli -p 6379 CONFIG GET appendonly appendfsync appenddirname aof-use-rdb-preamble save
redis-cli -p 6379 INFO persistence
```

`aof_last_bgrewrite_status` 描述上一次重写；`aof_last_write_status` 描述追加路径。先核实两项，按实际 dir 和 appenddirname 找到 manifest 并对照每个活动文件。练习时在空库写计数、发起 BGREWRITEAOF、再增加计数，将一份一致的完整目录放到隔离实例重放并核对计数。生产复制目录若跨越重写切换，可能得到不一致的清单与文件；应取得一致的存储快照，或使用官方避免重写交错的备份流程。

**个人实验验证（Redis 7.2.17）。** 在 appendfsync always 的测试实例写入 10 并累加到 12，再发起重写并累加到 15。完成后确认 manifest 含活动 BASE 与 INCR，把整套文件载入空实例，读到 15。该实验验证文件集重放，未模拟异常掉电。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[RDB 与 AOF 各能恢复到哪一次写入](recovery-boundaries.md)。

* [多段 AOF、重写、截断与备份](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)
* [Redis 7.2.17 清单、增量轮转与加载实现](https://github.com/redis/redis/blob/7.2.17/src/aof.c)
* [Redis 7.2.17 持久化参数定义](https://github.com/redis/redis/blob/7.2.17/redis.conf)
