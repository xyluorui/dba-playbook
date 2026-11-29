# 数据类型、键与关系设计

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

表设计把实体、属性和约束转化为列、键与关系。类型决定表示范围和计算规则，约束决定可写入状态。

## 基本类型 <a href="#types" id="types"></a>

整数适合离散计数，DECIMAL 适合规定精度的十进制值，FLOAT 和 DOUBLE 采用近似二进制表示。

字符串需要区分字符与字节、变长与定长以及比较规则，时间类型需先明确日历值或绝对时刻。

## 主键与候选键 <a href="#keys" id="keys"></a>

主键标识行，唯一键表达其他候选身份，外键维护引用关系。业务唯一标识同时需要非空时应声明 NOT NULL。

主键宽度影响聚簇组织及全部二级索引的定位开销。

## 范式与冗余 <a href="#normalization" id="normalization"></a>

把一个事实集中存放可减少插入、删除和更新异常。冗余能够减少某些读取连接，同时需要维护多个副本的一致性。

## 约束与事务 <a href="#constraints" id="constraints"></a>

CHECK 约束同一行内可表达的条件，跨行汇总和业务流程依赖事务与正确并发控制。

## 其他数据库对象 <a href="#objects" id="objects"></a>

视图保存查询定义，生成列把表达式映射为列，存储过程、函数、触发器与事件封装不同触发方式的逻辑。它们的权限与事务边界同样属于模型。

## 官方参考 <a href="#references" id="references"></a>

* [CHECK 的检查语义与引入版本](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-table-check-constraints.html)
* [服务器字符集和排序规则的继承](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/charset-server.html)
* [时间类型的范围和时区转换](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/datetime.html)
* [长列与页外存储](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/innodb-row-format.html)
