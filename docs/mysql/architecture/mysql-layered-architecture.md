# MySQL 分层架构

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

MySQL 由 Server 层、存储引擎层与持久化文件组成。Server 统一处理连接、SQL 和访问控制，存储引擎负责数据的组织、访问与事务实现。

![MySQL 分层架构图](../../assets/mysql-layered-architecture.png)

*架构示意图。作者署名见图中水印，原文链接（待确认）。*

## 三层的职责 <a href="#layers" id="layers"></a>

Server 层包含连接管理、认证授权、SQL 解析、语义处理、查询优化和执行控制。不同存储引擎共用这些能力。

InnoDB 负责索引页、Buffer Pool、行版本、行锁、redo 和 undo。文件系统及存储设备承载表空间和日志，写入是否已经落到可靠介质由同步边界决定。

## Server 与引擎接口 <a href="#interfaces" id="interfaces"></a>

执行器按计划请求“读取某个索引范围”“取得下一条记录”或“修改一行”。引擎决定这些请求对应的页访问、锁和可见性检查。

同一条 SQL 可访问多张表，表可以采用不同引擎。事务能力取决于实际参与的引擎。

## 读取的处理链 <a href="#read" id="read"></a>

连接器接收请求，解析器建立语句结构，预处理完成名称绑定和语义检查，优化器选择访问路径，执行器驱动引擎并返回结果。

MySQL 8.0 已[移除旧查询缓存](https://dev.mysql.com/worklog/task/?id=10824)。Buffer Pool 缓存数据页，Prepared Statement 复用语句内部结构，二者各有独立生命周期。

## 写入的处理链 <a href="#write" id="write"></a>

Server 确定目标表和执行路径，InnoDB 按访问路径取锁、形成 undo、修改缓冲页并生成 redo。Server 的 binlog 与引擎提交协调，脏页随后可由后台写回。

## 架构中的三种完成 <a href="#boundaries" id="boundaries"></a>

语句执行完成、事务提交完成、数据页写回完成可以处于不同时间。复制接收与副本应用又增加了两个独立进度。

```mermaid
flowchart TD
          C["客户端 / 驱动 / 连接池"] --> CONN

          subgraph SERVER["Server 层（mysqld，与引擎无关）"]
              direction TB
              CONN["连接层<br/>连接管理 · 认证 · 线程 · SSL"]
              PARSER["解析器<br/>词法 / 语法分析 → AST"]
              RESOLVE["预处理<br/>名字解析 · 权限检查"]
              OPT["优化器<br/>基于成本选索引 / Join 顺序"]
              EXEC["执行器<br/>调用引擎接口 · 返回结果"]
              CONN --> PARSER --> RESOLVE --> OPT --> EXEC
          end

          EXEC -->|"Handler API"| ENGINE

          subgraph ENGINES["存储引擎层（插件式）"]
              ENGINE["InnoDB（默认）/ MyISAM / Memory …"]
          end

          ENGINE --> FILES["文件层<br/>表空间 · redo · undo · binlog · 日志"]
```

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0 可插拔存储引擎架构](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/pluggable-storage-overview.html)
* [客户端连接接口](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/connection-interfaces.html)
* [连接及线程状态变量](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/server-status-variables.html)
* [MySQL 的内存分配和释放](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/memory-use.html)
