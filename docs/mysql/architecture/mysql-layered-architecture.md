# MySQL 架构

> 适用：MySQL 8.0.x · 默认存储引擎 InnoDB · 草稿

![MySQL 分层架构图](../../assets/mysql-layered-architecture.png)

*架构示意图。作者署名见图中水印，原文链接（待确认）。*

可以按客户端、MySQL Server、存储引擎和系统文件四部分理解一次数据库请求。图中的 MySQL Connectors 对应客户端，Server 负责处理 SQL，存储引擎通过文件保存数据。

## 客户端层 <a href="#layers" id="layers"></a>

客户端可以是 `mysql` 命令行、图形工具，也可以是应用通过 Java、C、C++ 或 Python 使用的驱动。客户端建立连接，通过协议发送 SQL 或其他命令，再读取服务端返回的结果或错误。

连接接入、账号认证和语句权限检查都由 Server 处理。常见的服务端线程模型是一个连接关联一个处理线程，断开后线程可以回到线程缓存。使用线程池时，线程调度方式有所不同。详见[连接器、认证与权限](connection-lifecycle.md)。

## MySQL Server 层 <a href="#interfaces" id="interfaces"></a>

- **连接与访问控制**：管理会话状态、校验账号，并检查当前操作所需的权限。
- **解析器**：把 SQL 文本解析为语句结构。之后解析表名、列名等引用，供优化和执行使用。
- **优化器与执行器**：优化器决定访问路径、索引和连接顺序，执行器按计划调用存储引擎读取或修改记录。
- **表定义和打开表的缓存**：Server 可以复用已缓存的表定义和打开表的对象，减少反复打开表的成本。参见[表的打开与关闭](https://dev.mysql.com/doc/refman/8.0/en/table-cache.html)。

MySQL 5.7 的 Query Cache 能缓存查询结果。它在 5.7.20 被标记弃用，并于 [MySQL 8.0 移除](https://dev.mysql.com/worklog/task/?id=10824)。MySQL 8.0 中，InnoDB Buffer Pool 缓存数据页和索引页，[MyISAM Key Cache](https://dev.mysql.com/doc/refman/8.0/en/myisam-key-cache.html)缓存 MyISAM 的索引块。排查缓存时，先确认涉及哪种引擎和对象。

## 存储引擎层 <a href="#read" id="read"></a>

Server 通过存储引擎接口发出读取索引范围或更新记录等请求。每张表使用的引擎决定它如何组织数据，以及能提供哪些事务、锁和恢复能力。

### InnoDB 存储引擎

MySQL 8.0 默认使用 InnoDB，支持事务、行级锁和自动崩溃恢复。表数据保存在表空间内，记录由聚簇索引组织。二级索引记录也带有主键列，因此主键宽度会影响二级索引体积。读写路径详见 [InnoDB 的内存、磁盘与后台线程](../innodb/innodb-page-lifecycle.md)。

### MyISAM 存储引擎

MyISAM 使用表级锁，支持全文和空间索引，缺少事务回滚及 InnoDB 式的崩溃恢复能力。数据和索引通常分开保存在 `.MYD` 和 `.MYI` 文件里。维护旧库时，先确认哪些表仍在使用 MyISAM，再评估迁移的兼容性。

### 其他内置存储引擎

- **Archive** 适合压缩存放主要追加和读取的归档数据。
- **Blackhole** 接受写入，读取时返回空结果，可用于测试。
- **CSV** 用文本格式存放数据，适合交换数据，索引能力受限。
- **Federated** 通过本地表定义访问另一台 MySQL 上的表，可用性受远端连接影响。
- **Memory** 把表数据放到内存里，实例重启后表数据丢失。
- **Merge** 把结构相同的多张 MyISAM 表组织为一个逻辑入口。
- **NDB** 用于 MySQL NDB Cluster，需要相应的集群部署。

### 第三方存储引擎

可插拔接口允许加载额外的存储引擎。选用时需要核对部署包、授权及所需的事务和运维能力。参见 [MySQL 8.0 存储引擎清单](https://dev.mysql.com/doc/refman/8.0/en/storage-engines.html)。

## 系统文件层 <a href="#write" id="write"></a>

InnoDB 使用表空间保存表数据，常见的独立表空间文件扩展名为 `.ibd`。redo 和 undo 对应引擎的恢复与回滚，binlog 和错误日志由 Server 管理。MySQL 8.0 将表定义纳入[事务型数据字典](https://dev.mysql.com/doc/refman/8.0/en/data-dictionary-file-removal.html)，旧版本的 `.frm` 文件随之移除。配置文件、进程 ID 文件和本地套接字也位于文件系统中，具体位置由部署配置决定。

### 执行、提交与页写回 <a href="#boundaries" id="boundaries"></a>

语句执行、事务提交和脏页写回可以发生在不同时间。看一次写操作是否可恢复时，要结合引擎日志和提交配置判断。详见 [MySQL 两阶段提交](../transaction-mvcc/two-phase-commit.md)及 [InnoDB 崩溃恢复](../log/innodb-crash-recovery.md)。

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0 可插拔存储引擎架构](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/pluggable-storage-overview.html)
* [客户端连接接口](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/connection-interfaces.html)
* [连接及线程状态变量](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/server-status-variables.html)
* [MySQL 的内存分配和释放](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/memory-use.html)
