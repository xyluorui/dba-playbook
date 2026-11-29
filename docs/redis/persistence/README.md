# 持久化

RDB、AOF、混合持久化。

## 索引

| 文档 | 说明 | 更新时间 |
|------|------|----------|
| [RDB 与 AOF 各能恢复到哪一次写入](recovery-boundaries.md) | 跟踪快照、fsync 和多文件 AOF，按实际恢复材料验收恢复点。 | 2026-11-25 |
| [一次后台 RDB 快照怎样固定读取时点](rdb-copy-on-write.md) | 以父子进程共享页推演写时复制、快照边界和内存余量。 | 2026-11-25 |
| [多段 AOF 重写与崩溃后重放顺序](aof-manifest-recovery.md) | 逐步跟踪 BASE、INCR 和 manifest，按清单切换前后推演恢复结果。 | 2026-11-25 |
| [RDB 快照、AOF 追加与 fsync 的持久性边界](snapshot-and-fsync.md) | 区分快照时点、AOF 追加、系统缓冲、设备同步及恢复目标。 | 2026-11-28 |

> 写作规范见仓库根目录 `AGENTS.md` 与 `CONTRIBUTING.md`。
