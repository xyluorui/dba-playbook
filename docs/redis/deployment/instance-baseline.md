# 启动并验收一个 Redis 实例

> 适用 Redis Open Source 7.2.x、64 位 Linux 单机。读配置的方法也适用于主从、Sentinel 管理的数据节点和 Cluster 分片；这些形态还需分别核对发现地址、复制链路和分片归属。
>
> 草稿 · 更新 2026-11-25 · 标签 部署、架构、参数、安全、容量

新实例验收时，单靠一次 PING 只能证明当前连接收到了响应。还要能回答正在运行哪个版本、客户端连到了谁、配置从哪里加载、内存用尽时会发生什么，以及进程重启后如何恢复。

## 按知识点继续阅读 <a href="#topic-readings" id="topic-readings"></a>

* [连接地址、TLS、认证与 ACL 授权](connection-auth-and-tls.md)。说明监听、TLS 对端验证、用户认证与命令授权分别何时发生。
* [Redis 启动配置与运行值怎样覆盖](configuration-precedence.md)：追踪文件、include、命令行和动态参数在重启前后的取值。
* [Redis ACL 选择器如何判定命令与键权限](acl-selectors.md)：用读写角色逐条计算授权结果，验证权限为何不能跨选择器拼接。

## 先在隔离目录启动一个可重复的实例 <a href="#installation" id="installation"></a>

在测试主机准备已核验来源的 Redis 7.2.x 发行包。使用系统软件包时核对实际包版本；从官方源码构建时，在已解压的源码目录运行 `make`，产物在 `src/`。以下示例假定 7.2.x 的 redis-server 和 redis-cli 已在 PATH。使用普通用户，选择未占用的本地端口和独立数据目录。

```bash
redis-server --version
redis-cli --version
demo_dir=$(mktemp -d)
cat > "$demo_dir/redis.conf" <<EOF_CONF
bind 127.0.0.1
protected-mode yes
port 16379
dir "$demo_dir"
save ""
appendonly no
EOF_CONF
redis-server "$demo_dir/redis.conf"
```

该进程前台运行，在第二个终端执行下面的检查。示例主动关闭自动快照和 AOF，用于学习启动与检查，退出进程后没有自动持久化承诺。服务实例应由服务管理器明确指定配置文件、运行账户和持久卷，并核对目录所有者、可用空间及进程重启方式。

## 从实际进程建立配置基线 <a href="#identify" id="identify"></a>

```bash
redis-cli -h 127.0.0.1 -p 16379 PING
redis-cli -h 127.0.0.1 -p 16379 INFO server
redis-cli -h 127.0.0.1 -p 16379 INFO replication
redis-cli -h 127.0.0.1 -p 16379 CONFIG GET bind port protected-mode dir
redis-cli -h 127.0.0.1 -p 16379 CONFIG GET maxmemory maxmemory-policy save appendonly
```

在 INFO server 中核对 `redis_version`、`redis_mode`、`config_file` 和 `tcp_port`。在 INFO replication 中确认 `role`。命令查询的是连接节点此刻的有效值；启动参数可覆盖配置文件，运行时调整也可能尚未写入实际由服务管理器加载的文件。

## 把默认值换算成服务承诺 <a href="#choices" id="choices"></a>

| 项目与 7.2 基线 | 部署时要做的决定 | 配错时的表现 |
| --- | --- | --- |
| 上游样例监听回环、protected-mode yes、TCP 6379 | 远程访问按需放行来源和接口，使用 ACL 区分应用与管理身份；跨不可信网络使用 TLS。配置文件和凭据由受控服务账户读取。 | 监听或访问控制过宽扩大数据暴露范围。回环测试通过也不能说明远端有网络路由和正确身份。 |
| 64 位默认 maxmemory 0；默认策略 noeviction | 依据主机或容器限额扣除 OS、连接、复制缓冲和持久化写时复制余量，再给数据定预算。允许缓存丢弃时再选择淘汰策略。 | 默认 0 表示没有这层容量上限。配置有限上限后，noeviction 在超过限额时会拒绝需要增加内存的写入，读请求可继续。 |
| 上游默认 appendonly no；自动快照取决于实际 save 规则 | 写明允许丢失的时间区间、备份位置和恢复时限，并用独立目录验证恢复。隔离示例的空 save 与上游默认不同。 | 临时容器里的数据文件可随容器消失；成功重启空实例仍能返回 PONG。 |

容量验收记录 `used_memory`、`used_memory_rss` 和容器可用余量的峰值，持久化开启后再观察后台作业重叠时的占用。配置值相同的两台机器，在数据形状、写入速率和文件系统不同时，能够承担的负载也会不同。

## 交付前如何验收 <a href="#accept" id="accept"></a>

1. 从应用实际所在网络，以应用身份完成该身份需要的读写；管理身份单独核对配置。若 ACL 拒绝 CONFIG GET，应由管理身份完成检查。
2. 保存版本、角色、配置来源、内存策略、数据目录与启动方式。容器额外核对卷映射和进程的内存限制。
3. 若数据需要落盘，在隔离环境准备一条可识别的样本，经约定的持久化和重启后校验值与 TTL。结果解释见[持久化与恢复边界](../persistence/recovery-boundaries.md)。

**个人实验验证。** 在本机独立目录启动 Redis 7.2.17 单机，核对了实际版本、主节点角色，以及 bind、port、protected-mode、dir、maxmemory、save 和 appendonly 的运行值。

## 官方参考 <a href="#references" id="references"></a>

* [从官方源码构建](https://redis.io/docs/latest/operate/oss_and_stack/install/archive/install-redis/install-redis-from-source/)
* [配置文件与运行时配置](https://redis.io/docs/latest/operate/oss_and_stack/management/config/)
* [CONFIG GET 与多参数查询](https://redis.io/docs/latest/commands/config-get/)
* [ACL 身份与权限](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/)
* [maxmemory 与淘汰策略](https://redis.io/docs/latest/develop/reference/eviction/)
* [7.2 上游样例配置与默认参数](https://raw.githubusercontent.com/redis/redis/7.2/redis.conf)
