# InnoDB 崩溃恢复机制 <a href="#concept-crash-recovery" id="concept-crash-recovery"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 备份恢复

相关术语：crash recovery、崩溃重启、宕机、重放、checkpoint、实例重启、redo undo

崩溃恢复利用持久化页、redo 和 undo 重建一致的引擎状态，再完成事务提交或撤销。

## 恢复起点 <a href="#starting" id="starting"></a>

启动时读取检查点及日志元信息，确定有效的 redo 范围。内存中未刷出的页面已丢失，磁盘页可能处于不同 LSN。

恢复要使这些页重新满足日志记录的变化顺序。

## 完整页与部分写 <a href="#pages" id="pages"></a>

一页可能跨多个底层写单元，崩溃可产生新旧内容混合。存在可恢复 Doublewrite 副本时，可用完整页替换破损页作为重做基础。

正常完整页按其已应用进度参与恢复。

## Redo 重放 <a href="#redo" id="redo"></a>

恢复扫描有效 redo，将尚未反映到相应页的变化应用到页上。页 LSN 与日志位置帮助避免把已经包含的修改重复应用。

Redo 可能包含未提交事务的页变化，因为页写出与事务提交是不同进度。

## 未完成事务 <a href="#undo" id="undo"></a>

重做恢复页和事务元信息后，对应回滚的活动事务用 undo 撤销。回滚可能继续生成受恢复保护的页修改。

内部 prepared 事务结合 binlog 的完整提交记录裁决，外部 XA 分支需要其全局协议的最终决定。

## 恢复阶段与持久性 <a href="#availability" id="availability"></a>

部分恢复和回滚可以在引擎允许的阶段继续进行，相关行仍可能受锁与事务状态限制。

恢复能保留多少提交，取决于故障前实际持久化的材料，弱刷盘策略会缩小可恢复窗口。

```mermaid
flowchart TB
  accTitle: InnoDB 崩溃恢复
  accDescr: 页的恢复和事务的最终裁决是两个步骤。完整页副本只在检测到部分写等条件下使用。
  A["找到检查点与有效 redo"] --> B["必要时修复部分写的数据页"]
  B --> C["按页 LSN 重做缺失修改"]
  C --> D{"恢复出什么事务状态？"}
  D -->|已提交| E["保留写入"]
  D -->|仍活跃| F["用 undo 撤销"]
  D -->|已准备| G["按完整提交记录裁决"]
```

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 的异常启动与后台回滚过程](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-recovery.html)
* [InnoDB 检查点](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-checkpoints.html)
* [Doublewrite Buffer 模式](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-doublewrite-buffer.html)
* [MySQL 8.0.46 页恢复实现：读取页 LSN 并选择需要应用的 redo](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/storage/innobase/log/log0recv.cc#L2644-L2742)
