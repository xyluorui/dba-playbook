# 逻辑时点、数据校验与一致性

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 迁移

数据校验比较的是某个确定历史边界下的行与对象。时间不一致会让正常增量看起来像差异。

## 统一逻辑时点 <a href="#time" id="time"></a>

源端与目标端需要比较相同提交集合或明确的复制边界。仅在同一墙上时间发起查询，不能证明它们读到同一历史。

复制比较按 InnoDB、ROW、GTID ON 理解。

## 分层比较 <a href="#range" id="range"></a>

可按主键范围拆分比较，再细化到逐行与逐列。总行数只能描述数量，不能证明每个键对应相同内容。

## 汇总的局限 <a href="#digest" id="digest"></a>

求和与哈希便于快速筛选，但相反误差可能抵消，哈希也存在碰撞。摘要一致只提供相应方法强度下的证据。

## 比较语义 <a href="#semantics" id="semantics"></a>

NULL、字符集、排序规则、数值精度和时区影响值的解释。校验需明确按字节相同还是按业务语义相同。

## 官方参考 <a href="#references" id="references"></a>

* [InnoDB 一致性读的作用域](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-consistent-read.html)
* [用于比较 GTID 集合的函数](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/gtid-functions.html)
