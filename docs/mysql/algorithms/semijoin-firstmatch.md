# 半连接、反连接与 FirstMatch

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

半连接对每条外表行仅判断匹配是否存在，反连接判断匹配是否不存在。它们直接表达存在性语义。

## 重复行语义 <a href="#semantics" id="semantics"></a>

普通连接会为每个匹配对输出，半连接找到多个匹配也只保留该外表行一次。

EXISTS、IN 等满足条件的子查询可以被变换为相应半连接策略。

## FirstMatch <a href="#firstmatch" id="firstmatch"></a>

内表找到足以证明存在的匹配后，停止继续枚举相关匹配并回到下一外表候选。

适用条件取决于连接顺序、谓词及子查询能否合法转换。

## 其他策略 <a href="#strategies" id="strategies"></a>

Duplicate Weedout 记录已产生的外表组合以去重，LooseScan 借索引结构跳过等价组，物化可先生成便于查找的去重结果。

## 反连接与 NULL <a href="#null" id="null"></a>

NOT IN 遇到 NULL 时可能得到 UNKNOWN，与直觉上的“没有相等行”不同。反连接改写必须保留三值逻辑及可空列条件。

## 官方参考 <a href="#references" id="references"></a>

* [半连接变换的准入条件、FirstMatch 及替代策略](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/semijoins.html)
* [传统执行计划的 Extra 字段](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/explain-output.html)
* [半连接策略与查询块 Hint](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/optimizer-hints.html)
