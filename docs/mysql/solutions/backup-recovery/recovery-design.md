# 恢复链、历史保留与容灾

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 备份恢复

恢复链由一个可用基础状态和其后连续变化组成。容灾同时考虑故障域与重新接入能力。

## 恢复材料 <a href="#materials" id="materials"></a>

逻辑备份保存对象与行表示，物理备份保存引擎文件及准备所需日志，binlog 补充之后的事务历史。

备份需要配对位置，工具、版本和加密材料须与恢复方式兼容。

## 历史保留 <a href="#history" id="history"></a>

副本可以提高节点故障时的可用性，也会传播删除和错误写入。独立保留历史支持回到过去的正确时点。

## RPO 与 RTO <a href="#targets" id="targets"></a>

最近可恢复状态与故障时刻的差距决定实际损失跨度，加载、回放、校验与接入决定实际耗时。

## 故障域 <a href="#domains" id="domains"></a>

同进程、同主机、同机房和跨地域材料可抵御的故障范围不同。持久性、可访问性和历史完整性必须同时满足。

本章涉及复制与回放时采用 InnoDB、ROW、GTID ON。

## 官方参考 <a href="#references" id="references"></a>

* [逻辑备份、物理备份和增量备份](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/backup-types.html)
* [一致性快照、对象范围与 GTID 选项](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/mysqldump.html)
* [时间点恢复所需的基线和日志](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/point-in-time-recovery.html)
* [按事件位置确定恢复边界](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/point-in-time-recovery-positions.html)
