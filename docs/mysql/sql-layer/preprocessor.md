# 预处理器与名称解析

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

预处理阶段把已解析语句绑定到数据库对象，并完成语义、类型和查询块关系的准备工作，生成可以进入优化的结构。

## 表、列与作用域 <a href="#names" id="names"></a>

表名绑定到表或视图，列名按查询块的 FROM 范围与别名解析。多个输入表都有同名列时，需要通过限定名消除歧义。

相关子查询还会向外层查找引用。内外层列绑定到哪个对象，会影响后续是否能解除相关性或变换子查询。

## 表达式与类型 <a href="#expressions" id="expressions"></a>

展开需要的通配列，为列、函数和参数建立类型、长度及字符集等信息。表达式结果类型决定后续比较、计算和输出格式。

聚合函数、分组表达式、窗口函数和子查询所处的位置各有语义约束。

例如字符串与数值比较需要确定转换规则，聚合表达式需要确认所属查询块，SELECT \* 需要根据实际表定义展开。这些信息会成为优化器判断条件能否下推、索引能否利用和查询能否合并的前提。

## 别名的可见范围 <a href="#aliases" id="aliases"></a>

SELECT 列别名可以在 ORDER BY 等允许位置引用。同一查询块的 WHERE 通常不能用 SELECT 输出别名作为刚计算出来的值。

别名作用域由 SQL 语义规定，与 SQL 文本中声明的先后位置共同体现查询块关系。

## 元数据与访问检查 <a href="#metadata" id="metadata"></a>

准备语句需要取得可靠的表定义并进行适用的访问检查。权限检查分布于对象打开、准备和执行等路径，MDL 协调使用者与定义变更。

## 预处理阶段与 Prepared Statement <a href="#distinction" id="distinction"></a>

普通 SQL 也要经过语义准备。Prepared Statement 是暴露给客户端的一种准备后反复执行机制，它复用内部结构，并在元数据失效时重新准备。

```mermaid
flowchart TB
  accTitle: SQL 预处理
  accDescr: 从名称、类型和作用域建立可优化的语义结构。
A["已解析的查询块"] --> B["绑定表与列"]
B --> C["解析作用域与别名"]
C --> D["确定类型和语义约束"]
D --> E["可优化的查询结构"]
```

从名称、类型和作用域建立可优化的语义结构。

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0.46 查询解析与准备](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/sql/sql_resolver.cc)
* [别名作用域](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/problems-with-alias.html)
* [标识符限定](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/identifier-qualifiers.html)
