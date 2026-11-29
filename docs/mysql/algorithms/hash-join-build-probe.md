# Hash Join 的构建与探测

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 性能

Hash Join 将一侧输入按连接键建哈希表，另一侧计算键并探测候选，避免逐个外表记录重复访问内表。

## 构建阶段 <a href="#build" id="build"></a>

读取构建侧并按哈希值分桶，保存后续输出和条件判断所需的列。相同键可对应多条记录。

构建侧规模和条目宽度决定主要内存开销。

## 探测阶段 <a href="#probe" id="probe"></a>

探测侧按键找到桶，检查实际相等性和剩余连接条件，再输出匹配对。哈希冲突不能代替真正的值相等判断。

外连接和半连接还要按其语义处理无匹配和重复匹配。

## 内存不足 <a href="#spill" id="spill"></a>

状态放不下时可分区并溢写，之后逐分区建立哈希表和匹配。数据倾斜可能造成部分桶或分区明显变大。

## 版本范围 <a href="#versions" id="versions"></a>

MySQL 8.0.18 引入 Hash Join，8.0.20 移除 Block Nested Loop 并扩展 Hash Join 适用场景。具体计划仍受连接类型、条件与成本影响。

## 官方参考 <a href="#references" id="references"></a>

* [Hash Join 的计划、版本范围及内存与溢盘](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/hash-joins.html)
* [TREE 计划与实际执行分析](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/explain.html)
