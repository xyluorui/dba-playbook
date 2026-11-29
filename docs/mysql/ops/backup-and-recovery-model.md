# 逻辑备份、物理备份与恢复目标 <a href="#concept-mysql-recovery" id="concept-mysql-recovery"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 备份恢复

相关术语：备份恢复、恢复演练、逻辑备份、物理备份、时间点恢复、recovery point、recovery time

备份是一个可重新加载的历史状态。恢复既需要完整材料，也需要明确它对应的数据时点。

## 逻辑备份 <a href="#logical" id="logical"></a>

逻辑备份保存对象定义与行的可重建表示。恢复由服务器重新解析、写入并建立索引，移植性受 SQL、字符集、对象和版本兼容约束。

## 物理备份 <a href="#physical" id="physical"></a>

物理备份保存引擎文件。热备期间不同文件可在不同时间复制，需用匹配日志准备到一致状态。

恢复可避免逐行重建，但对页格式、版本、工具和加密材料有更紧的依赖。

## 全量、增量与 PITR <a href="#chains" id="chains"></a>

全量建立基线，物理增量按工具约定记录之后的页变化，binlog 以完整事务向前推进。

PITR 需把备份位置和连续日志配对，缺失中间材料会中断恢复链。

## RPO 与 RTO <a href="#objectives" id="objectives"></a>

RPO 衡量允许丢失的历史时间跨度，RTO 衡量允许恢复到可服务所需的时长。

读取材料、加载、回放、校验与重新接入共同组成恢复时间。

```mermaid
flowchart TB
  accTitle: 备份、PITR、RPO 与 RTO
  accDescr: 以快照坐标开始，只回放完整事务，并在不应包含的事务前停下。
  A["恢复快照（含 T1）"] --> B["从配对坐标开始回放"]
  B --> C["应用 T2、T3"]
  C --> D["在误操作 T4 前停下"]
  D --> E["校验数据，再恢复服务"]
```

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 备份类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/backup-types.html)
* [mysqldump](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysqldump.html)
* [使用二进制日志进行时间点恢复](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/point-in-time-recovery.html)
* [文件位置和事件位置](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/point-in-time-recovery-positions.html)
