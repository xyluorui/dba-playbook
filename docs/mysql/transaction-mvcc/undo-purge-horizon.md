# Undo、版本链与 Purge <a href="#concept-undo-purge" id="concept-undo-purge"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 事务

相关术语：history list length、历史版本、长快照、回滚段、undo purge、MVCC 版本回收

Undo 记录撤销修改及还原历史版本所需的信息。Purge 在事务和读视图不再依赖相应历史后清理它。

## 插入与更新 Undo <a href="#types" id="types"></a>

插入 undo 用于撤销新插入，事务结束后通常无需为旧快照保留它，旧快照可以判断这次插入不可见。

更新 undo 包含还原旧值等信息，提交后可能仍被一致性读使用。

## 版本链 <a href="#chain" id="chain"></a>

新版本通过回滚指针指向旧状态。普通一致性读按 Read View 检查写入事务，可逐级重建所需版本。

Undo 的组织与事务回滚、表记录本身相联系，它不是每次读取都预先复制一份整表快照。

## 清理边界 <a href="#purge" id="purge"></a>

事务提交后，其更新历史加入相关历史管理结构。Purge 根据仍活跃的视图所需边界，清理已无读取需求的旧版本、删除标记及索引相关历史。

长视图会延迟边界推进，提交较多也会增加等待清理的历史。

## 历史长度与空间 <a href="#measurement" id="measurement"></a>

History list length 描述历史列表长度，不能直接换算成修改行数或 undo 字节数。

历史清理、页内空间复用、undo 表空间截断和文件长度变化各有自己的条件。

```mermaid
flowchart TB
  accTitle: Undo 版本链、Purge 与长事务
  accDescr: 事务提交之后，仍要等依赖该历史版本的视图越过它。
  A["事务 T 更新并提交"] --> B{"旧视图仍可能读原值？"}
  B -->|是| C["保留更新 undo"]
  C -->|旧视图结束| B
  B -->|否| D["Purge 可清理历史"]
```

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB undo 日志的分配与用途](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-undo-logs.html)
* [多版本与 insert/update undo 的不同生命周期](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-multi-versioning.html)
* [Purge 线程与历史长度](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-purge-configuration.html)
* [MySQL 8.0.46 清理视图的事务序列化边界](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/storage/innobase/include/read0types.h#L291-L305)
