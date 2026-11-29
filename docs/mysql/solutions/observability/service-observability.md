# 监控指标、等待事件与服务质量

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB · 复制与回放按 binlog_format=ROW、gtid_mode=ON
>
> 草稿 · 更新 2026-11-29 · 标签 监控

数据库观测包括累计事件、当前状态、执行等待与请求分布。每种指标需要明确单位、时间窗和观测位置。

## 计数与状态 <a href="#counter" id="counter"></a>

累计计数通过同一生命周期内两次差分得到速率，瞬时值反映采样时刻状态，重启或重置会切断连续性。

连接总量、正在执行线程和活动事务分别描述不同层级。

## 执行与等待 <a href="#events" id="events"></a>

Performance Schema 把语句、阶段和等待组织为事件。锁等待、文件 I/O 和同步对象等待能解释时间花在哪里。

## 时延分布 <a href="#distributions" id="distributions"></a>

平均值反映总耗时与次数的比值，P99 表示尾部位置。跨节点分位不能简单平均，需要合并可比较的样本或桶。

## SLI 与 SLO <a href="#service" id="service"></a>

SLI 是具体观测指标，SLO 为它规定目标与窗口。客户端端到端延迟包含数据库执行以外的连接和网络阶段。

数据库内部指标帮助解释变化，业务请求指标定义实际服务体验。

## 官方参考 <a href="#references" id="references"></a>

* [全局状态变量的定义](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/server-status-variables.html)
* [采集对象、消费者与事件](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-quick-start.html)
* [语句指纹的计数与计时](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-statement-summary-tables.html)
* [锁等待双方的字段](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-data-lock-waits-table.html)
