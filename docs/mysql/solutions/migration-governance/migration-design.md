# 迁移、增量追平与写入归属

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 迁移

数据库迁移把完整数据和后续变更带到新端，再转移写入入口。正确性依赖连续历史和清晰的最终写入者。

## 全量基线 <a href="#baseline" id="baseline"></a>

一致快照给出起始数据集，配对的日志位置定义之后需要补上的事务。对象、权限和版本语义也属于迁移范围。

## 增量应用 <a href="#catchup" id="catchup"></a>

增量系统按事务顺序和依赖追平。接收完成与应用完成要区分，转换后的目标类型和约束可能拒绝原端允许的值。

本文以 InnoDB、ROW、GTID ON 为复制前提。

## 写入切换 <a href="#handoff" id="handoff"></a>

切换要明确旧端何时停止接收新写、目标追到哪个边界、客户端何时连接新写入者。

两个独立端同时继续写会形成分叉历史，回退需要处理已经进入新端的事务。

## 兼容性 <a href="#compatibility" id="compatibility"></a>

字符集、排序规则、SQL 模式、认证插件和 DDL 能力都可能随版本改变。兼容性是具体行为的集合，不能只看表结构相同。

## 官方参考 <a href="#references" id="references"></a>

* [支持的升级路径](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/upgrade-paths.html)
* [升级前的准备与兼容性检查](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/upgrade-prerequisites.html)
* [按操作和版本核对 DDL 算法](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-online-ddl-operations.html)
* [在线 DDL 的等待和限制](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-online-ddl-limitations.html)
