# NULL、时间类型、JSON 与约束 <a href="#concept-null-semantics" id="concept-null-semantics"></a>

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

相关术语：三值逻辑、唯一约束、check约束、not in、unknown、COUNT、not null

这些类型和规则分别表达缺失、时间含义、半结构化值及数据合法性。

## NULL 与三值逻辑 <a href="#null" id="null"></a>

普通比较涉及 NULL 时通常得到 UNKNOWN，WHERE 只保留 TRUE。IS NULL 判断缺失，COUNT(col) 不计 NULL。

UNIQUE 一般允许多个 NULL，CHECK 只拒绝 FALSE，因此需要强制提供值时还要 NOT NULL。

## DATETIME 与 TIMESTAMP <a href="#time" id="time"></a>

DATETIME 保存日历字段，TIMESTAMP 写入和读取时按会话时区在内部 UTC 表示间转换，支持范围也不同。

绝对时刻、当地营业时间与时区标识应按业务含义建模，夏令时可能使当地时刻重复或不存在。

## JSON 与生成列 <a href="#json" id="json"></a>

JSON 保存验证后的结构化值。路径不存在产生的 SQL NULL 与 JSON null 有不同语义。

高频检索路径可用明确类型的生成列或表达式键建立索引。虚拟列主要在读取时计算，存储列在写入时保存结果。

## 完整性约束 <a href="#integrity" id="integrity"></a>

外键检查引用存在并定义更新删除动作，CHECK 自 8.0.16 起真正执行。跨行不变量依赖事务和相应同步，不能仅靠单行表达式约束。

```mermaid
flowchart TB
  accTitle: NULL、唯一键和三值逻辑
  accDescr: 同一个 UNKNOWN 在 WHERE 与 CHECK 中得到不同的处理。
  A["amount 为 NULL"] --> B["amount > 0 得到 UNKNOWN"]
  B --> C["WHERE 只保留 TRUE"]
  B --> D["CHECK 只拒绝 FALSE"]
  C --> E["这行不进入结果"]
  D --> F["这行可通过检查"]
```

## 官方参考 <a href="#references" id="references"></a>

* [NULL 的比较与算术](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/working-with-null.html)
* [DATETIME 与 TIMESTAMP](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/datetime.html)
* [JSON 类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/json.html)
* [生成列](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/create-table-generated-columns.html)
