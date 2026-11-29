# Server 层的组成与执行流程 <a href="#concept-sql-layer" id="concept-sql-layer"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

相关术语：Server层、SQL执行流程、解析器、预处理器、优化器、执行器

Server 层把 SQL 的含义转换成存储引擎能执行的操作。它按连接管理、解析、预处理、优化、执行几个阶段组织工作。

```mermaid
flowchart LR
          SQL["SQL 文本"] --> LEX["词法分析<br/>切分 token"]
          LEX --> PARSE["语法分析<br/>生成语法树"]
          PARSE --> RES["预处理（Resolve）<br/>名字解析 · 权限 · 语义检查"]
          RES --> OPT["优化器<br/>逻辑改写 + 基于成本选计划"]
          OPT --> EXEC["执行器<br/>迭代器逐行取数"]
          EXEC --> ENG["存储引擎<br/>Handler API"]
          EXEC --> OUT["结果集 / 影响行数"]

          STAT[("统计信息<br/>直方图 · 成本常量")] -.-> OPT
          DD[("数据字典<br/>表 / 列 / 索引元数据")] -.-> RES
```

## 各阶段的输入与输出 <a href="#stages" id="stages"></a>

| 环节 | 输入 | 核心职责 | 输出 |
| --- | --- | --- | --- |
| 解析器 | SQL 文本 | 识别 token、语法与表达式层级 | 语句内部结构 |
| 预处理器 | 已解析的语句 | 绑定表列、确定类型、检查语义 | 可优化的查询块 |
| 优化器 | 查询块与统计信息 | 比较访问路径、连接顺序和算子成本 | 执行计划 |
| 执行器 | 执行计划 | 驱动算子、调用引擎、计算并返回结果 | 结果集或影响行数 |

这些是职责划分。实际源码中的准备、改写与权限检查会分布在多个函数中。

## 解析器 <a href="#parser" id="parser"></a>

词法分析识别关键字、标识符和字面量，语法分析确定它们组成 SELECT、表达式或子查询的方式。解析器解决语句能否按语法组成合法结构。

## 预处理器 <a href="#preparation" id="preparation"></a>

预处理把名称绑定到具体对象，按查询块解析别名与外层引用，展开需要的列，并确定表达式类型和聚合、分组等语义是否合法。

## 优化器 <a href="#optimizer" id="optimizer"></a>

优化器生成候选访问路径，估算扫描、过滤、连接、排序等成本，选择预计总代价较低的计划。统计信息为估算提供数据分布依据。

## 执行器 <a href="#executor" id="executor"></a>

执行器按计划请求数据，完成过滤、连接、聚合和结果输出。InnoDB 负责这些访问所需的页、锁和版本检查。

## 预处理语句 <a href="#prepared" id="prepared"></a>

Prepared Statement 把准备和多次执行分开，参数值在执行时绑定。表定义变化可能触发重新准备，结果按执行时数据与事务可见性计算。

```mermaid
flowchart TB
  accTitle: SQL 解析、优化与执行
  accDescr: 语法合法、对象能绑定和计划合适，分别由不同阶段判断。
  A["SQL 文本"] --> B["解析表达式"]
  B --> C["绑定表、列和别名"]
  C --> D["估算代价并选计划"]
  D --> E["执行器调用引擎并返回"]
```

## 官方参考 <a href="#references" id="references"></a>

* [EXPLAIN 与 EXPLAIN ANALYZE](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/explain.html)
* [计划字段和附加信息](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/explain-output.html)
* [会话内采集优化器 trace](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/optimizer-tracing-typical-usage.html)
* [Hint 的版本与适用范围](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/optimizer-hints.html)
