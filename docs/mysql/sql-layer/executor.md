# 执行器与迭代器模型

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

执行器负责落实执行计划，驱动各算子读取与计算，组织结果集或写入结果，并向客户端返回。

## 迭代器接口 <a href="#iterators" id="iterators"></a>

迭代器为扫描、过滤、连接等算子提供统一的初始化与读取接口。父算子请求下一行，子算子返回一行、结束或错误。

把算子组合成树后，根节点逐步取得完整结果。重新初始化某个子算子会产生新的循环。

这种统一接口使扫描与过滤、连接能够组合。根节点只需要持续请求行，就能推动整棵树执行。排序等阻塞算子会先缓存输入；流式算子则能在输入到达时逐行返回。

## 算子的职责 <a href="#operators" id="operators"></a>

扫描算子产生候选记录，过滤算子检查谓词，连接算子组合输入，聚合算子维护分组状态，排序算子建立输出顺序。

部分算子可以边读边输出，排序或物化等阶段可能需要先消费较多输入。LIMIT 能否提前停止取决于上游是否已具备正确结果顺序。

## 执行器与存储引擎 <a href="#engine" id="engine"></a>

执行器通过 handler 等接口请求索引定位、读下一条记录或执行写入。InnoDB 在引擎内部检查版本、获取相应锁并管理页。

索引条件下推将适用的部分过滤交给引擎。覆盖访问可以直接取得索引中的列。

## 写入执行 <a href="#writes" id="writes"></a>

UPDATE、DELETE 按访问路径定位并检查目标行，再调用引擎修改数据。锁范围与实际扫描路径相关，影响行数按语句语义计算。

事务提交、日志同步和客户端回复还需要 Server 与引擎的提交流程协作。

```mermaid
flowchart TB
  accTitle: 执行器迭代器模型
  accDescr: 父算子向子算子请求下一行，由扫描算子调用引擎完成数据访问。
A["结果输出"] -->|请求下一行| B["过滤 / 连接 / 聚合"]
B -->|请求下一行| C["扫描算子"]
C -->|调用 handler| D["InnoDB 页与记录访问"]
```

父算子向子算子请求下一行，由扫描算子调用引擎完成数据访问。

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0.46 执行器](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/sql/sql_executor.cc)
* [迭代器执行信息](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/explain.html)
* [引擎与条件下推](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/index-condition-pushdown-optimization.html)
