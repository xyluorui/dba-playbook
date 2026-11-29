# 账号、权限、监控与实例管理

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

实例管理围绕访问身份、配置状态、可观测性和数据生命周期组织。它们分别决定谁能操作、系统怎样运行以及状态如何解释。

## 账号与角色 <a href="#security" id="security"></a>

账号由用户名和 Host 定位，认证插件验证身份。权限定义允许的对象和操作，角色将权限组合，默认角色和当前激活角色影响实际授权。

最小权限使不同应用、复制和管理任务拥有明确边界。

## 参数与状态 <a href="#configuration" id="configuration"></a>

系统变量控制行为，状态变量记录计数或当前活动。GLOBAL 与 SESSION 是作用域，动态与启动生效是生效方式。

持久化参数还会参与下一次启动，配置文件内容和当前运行值可能不同。

## 可观测结构 <a href="#observation" id="observation"></a>

INFORMATION\_SCHEMA 描述对象与系统信息，Performance Schema 收集事件、等待及汇总，sys 提供便于理解的视图。

连接、执行线程、事务、锁与 I/O 表示不同层级的状态。

## 备份与升级 <a href="#lifecycle" id="lifecycle"></a>

备份提供可恢复的历史，复制保存并持续更新副本。升级同时涉及系统元数据、引擎格式、SQL 行为和客户端兼容。

切换流量之前，需要确认目标实例的复制历史、可写角色与访问身份。

## 容量 <a href="#capacity" id="capacity"></a>

数据与索引、日志保留、临时工作区和备份会分别增长。内存包括全局缓冲和会话级工作区，不能将某一个参数当作全部内存预算。

## 官方参考 <a href="#references" id="references"></a>

* [服务器参数和作用域](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/server-system-variables.html)
* [连接、线程和计数器含义](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/server-status-variables.html)
* [逻辑、物理及其他备份类型](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/backup-types.html)
* [账号匹配和连接验证](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/connection-access.html)
