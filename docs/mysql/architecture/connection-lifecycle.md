# 连接器、认证与权限

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

连接器负责建立和管理客户端会话，将网络请求交给 SQL 处理流程，并把执行结果返回客户端。

## 建立连接 <a href="#establish" id="establish"></a>

客户端和服务端完成协议握手，协商连接能力。采用 TLS 时先建立加密通道，再按账号配置的认证插件验证身份。

认证成功后，会话保存当前用户、默认数据库、字符集、系统变量和事务状态。连接 ID 标识会话，事务 ID 标识引擎中的事务，两者用途不同。

## 账号与认证 <a href="#authentication" id="authentication"></a>

MySQL 账号由用户名和 Host 共同定位。认证确认连接属于哪个账号，授权检查该账号能对哪些对象执行哪些操作。

MySQL 8.0 的默认认证插件是 caching\_sha2\_password。客户端需要支持相应协议，并满足加密连接或密码交换的要求。

## 权限检查 <a href="#privileges" id="privileges"></a>

权限按全局、库、表、列等层级定义，角色将多项权限组合授予用户，实际可用权限还取决于激活的角色。

权限检查与打开对象、准备和执行语句等路径有关，不能将一次登录成功理解为后续语句都已获准。

## 连接与线程 <a href="#thread" id="thread"></a>

MySQL Community Server 的常规模型是一个连接对应一个连接处理线程，线程可以在连接结束后进入线程缓存等待复用。

已经建立但空闲的连接仍占用会话和网络资源。连接数、正在执行的线程数以及引擎内部并发量是不同指标。

## 官方参考 <a href="#references" id="references"></a>

* [MySQL 8.0.46 连接认证实现](https://github.com/mysql/mysql-server/blob/mysql-8.0.46/sql/auth/sql_authentication.cc)
* [连接线程与缓存](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/connection-interfaces.html)
* [Performance Schema threads 表](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-threads-table.html)
