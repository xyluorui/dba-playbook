# 系统变量、作用域与持久化

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 参数

系统变量规定服务器和会话的行为。作用域、是否动态以及是否持久化决定一次修改何时影响哪个执行上下文。

## GLOBAL 与 SESSION <a href="#scopes" id="scopes"></a>

仅全局变量影响服务器共享行为，仅会话变量限制在当前连接，两种作用域同时存在的变量通常在新会话创建时由全局取得初值。

旧连接可以继续保留旧会话值，连接池复用会延长这种状态。

## 动态与启动变量 <a href="#dynamic" id="dynamic"></a>

动态变量允许运行时设置，启动变量需重启读取。有些在线调整还需后台逐步完成，目标值与当前完成进度可能不同。

## 持久化设置 <a href="#persistence" id="persistence"></a>

SET GLOBAL 修改当前全局状态，SET PERSIST 同时修改并写入持久化文件，SET PERSIST\_ONLY 只保存下次启动使用的项。

mysqld-auto.cnf 由服务器维护，其加载规则使它可能覆盖普通配置文件中的同名项。

## 来源与权限 <a href="#visibility" id="visibility"></a>

variables\_info 可表示当前值来源，persisted\_variables 描述持久化项。改变全局和持久化只读变量各有对应管理权限。

状态变量描述活动或计数，与作为控制项的系统变量应分开解释。

## 官方参考 <a href="#references" id="references"></a>

* [使用系统变量](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/using-system-variables.html)
* [持久化系统变量](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/persisted-system-variables.html)
* [变量来源表](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/performance-schema-variables-info-table.html)
* [使用角色](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/roles.html)
