# 预处理语句与参数绑定

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

相关术语：server层、SQL执行流程、优化器、CBO、执行器、AST、预处理

Prepared Statement 将 SQL 的结构准备与参数值绑定分开，适合重复执行同一语句结构。

## 准备阶段 <a href="#prepare" id="prepare"></a>

服务端解析 SQL、绑定对象并保存可重用的内部结构，识别参数标记的位置和类型约束。

准备好的语句属于当前会话，其他连接不能直接复用该会话的语句句柄。

## 参数与标识符 <a href="#parameters" id="parameters"></a>

参数标记表示数据值，表名、列名和关键字属于 SQL 结构。执行时传入一个字符串值，不会把它重新解释为拼接进去的 SQL 语法。

参数类型还影响比较和转换。8.0.22 起对准备时参数类型推导和重新准备有更明确的规则。

## 执行与结果 <a href="#execute" id="execute"></a>

执行时绑定本次参数，按需要优化并执行，返回当前事务能够看到的数据。减少重复解析的收益与访问数据本身的工作量独立。

## 自动重新准备 <a href="#reprepare" id="reprepare"></a>

被引用对象的元数据变化或某些内部缓存失效时，MySQL 会在下次执行检测并重新准备，以避免继续使用失效的列布局和内部结构。

## 官方参考 <a href="#references" id="references"></a>

* [预处理语句](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/sql-prepared-statements.html)
* [语句缓存与自动准备](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/statement-caching.html)
* [参数类型与准备](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/prepare.html)
