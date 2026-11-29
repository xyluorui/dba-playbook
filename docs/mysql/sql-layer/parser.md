# 解析器与语法树

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

解析器把 SQL 字符串转换成具有层次结构的内部表示，使后续阶段能够处理语句中的表、表达式、条件和查询块。

## 词法分析 <a href="#lexical" id="lexical"></a>

词法分析识别 SELECT 等关键字、表列标识符、字符串和数值常量、运算符与分隔符。引号、转义、字符集与 SQL 模式会影响字符怎样被识别。

词法阶段关心字符代表哪一类符号。标识符是否对应真实存在的列，要在名称解析阶段确认。

## 语法分析 <a href="#grammar" id="grammar"></a>

语法分析按规则组合 token，识别投影列表、FROM、WHERE、连接、子查询以及语句结束位置，并处理表达式优先级。

例如 AND 的优先级高于 OR，内部结构必须表达这种结合关系。缺少操作数、错误的关键字位置会使结构无法成立。

## 语法树与查询块 <a href="#tree" id="tree"></a>

语法树用父子关系表示表达式。连接条件、函数参数、子查询各有自己的节点或查询结构。

每个 SELECT 形成相应查询块。内外层查询之间的作用域需要在后续准备阶段解析。

## 设计原理 <a href="#design" id="design"></a>

将文本变成结构后，名称绑定、等价改写和成本比较都能针对明确的对象进行。后续阶段不必反复分析原始字符串。

MySQL 的解析树会进一步上下文化并构造 LEX、查询块与表达式对象，语法树只是其中一个内部表示阶段。

```mermaid
flowchart LR
  accTitle: SQL 解析器
  accDescr: 词法识别符号，语法建立表达式和查询块结构。
A["SQL 文本"] --> B["词法：token"]
B --> C["语法：语句与表达式"]
C --> D["内部结构 / 查询块"]
```

词法识别符号，语法建立表达式和查询块结构。

结构化表达把“写了哪些操作、操作怎样嵌套”保留下来，供预处理器建立对象关系。执行计划要到优化阶段才确定，因此语法树中的表引用还不代表已经选择索引或连接顺序。

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0.46 SQL 语法定义](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/sql/sql_yacc.yy)
* [MySQL 8.0.46 词法分析](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/sql/sql_lex.cc)
* [表达式优先级](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/operator-precedence.html)
