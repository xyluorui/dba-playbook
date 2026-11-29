# 脏页、LSN 与检查点

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 持久化

脏页是内存内容领先于磁盘的页。检查点记录恢复所需 redo 的起点，并协调旧 redo 空间的复用。

## LSN <a href="#lsn" id="lsn"></a>

LSN 表示 redo 流中的逻辑字节位置。页面维护相关修改位置，用来描述已经应用哪些变化。

同一脏页可以反复修改。最老未写回修改影响检查点能推进到哪里，较新的页 LSN 描述当前页面版本。

## 预写日志约束 <a href="#wal" id="wal"></a>

数据页写出前，对应修改所需 redo 必须先持久化。这样即使整页写入不完整或尚未发生，也有恢复依据。

提交确认日志和后台刷出整页是两个可独立推进的过程。

## 模糊检查点 <a href="#checkpoint" id="checkpoint"></a>

InnoDB 采用持续推进的检查点。它无需在每次提交时写回全部脏页，而是根据刷页进度逐步缩小恢复所需日志范围。

不能仅凭最近刷出了一批较新的页，就越过仍未落盘的更早修改。

## 两类刷页需求 <a href="#pressure" id="pressure"></a>

LRU 刷页为前台缺页准备可复用页框，Flush List 刷页帮助推进检查点。

前者偏向空闲空间压力，后者偏向 redo 复用压力。同一页的写回可能同时缓解两种需求。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 检查点与模糊刷写](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-checkpoints.html)
* [Buffer Pool 刷脏的触发因素](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-buffer-pool-flushing.html)
* [MySQL 8.0 redo 日志结构和容量](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-redo-log.html)
* [InnoDB 状态指标](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/server-status-variables.html)
