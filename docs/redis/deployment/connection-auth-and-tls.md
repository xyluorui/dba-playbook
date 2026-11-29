# 连接地址、TLS、认证与 ACL 授权

> 适用 Redis 7.2.x · 单机、主从、Sentinel 与 Cluster。`TLS` 为构建时可选功能
>
> 草稿 · 更新 2026-11-28 · 标签 安全、参数、架构

相关术语：认证授权、redis安全、权限、证书、protected mode、NOAUTH、NOPERM、acl selector

## AUTH、TLS 与 ACL <a href="#concept-redis-acl" id="concept-redis-acl"></a>

**概念** TLS 保护通道并验证对端，AUTH 把连接绑定到用户，ACL 决定用户可以执行哪些命令、访问哪些资源。

**设计原理**

* **连接与身份** 连接到 TLS 监听端口时先完成握手，随后可通过 AUTH 建立 Redis 用户身份。
* **授权** 每条命令按用户的允许规则检查命令类别、相关 key 和 channel。ACL 选择器可提供另一组完整的允许条件。

**流程图**

```mermaid
flowchart TB
  accTitle: AUTH、TLS 与 ACL
  accDescr: 从链路到命令，检查在不同阶段发生，返回的错误也不同。
  A["连到监听地址和端口"] --> B["TLS 模式下验证对端"]
  B --> C["AUTH 建立用户身份"]
  C --> D["ACL 检查命令与目标"]
  D --> E["执行允许的操作"]
```

从链路到命令，检查在不同阶段发生，返回的错误也不同。

**详解与参考**

建立连接、验证对端、确认用户身份和允许某条命令是四道检查。它们失败时看起来都像“连不上”，但分别取决于监听地址、`TLS` 参数、凭证和 ACL 规则。

## 监听地址与 Protected Mode <a href="#network" id="network"></a>

bind 决定进程在哪些本地地址上接受连接，port 管理普通 TCP 端口。使用官方 7.2 示例配置时，通常绑定环回地址。实际暴露面由启动参数、网络命名空间和网络访问控制共同决定。Protected Mode 自 Redis 3.2 引入，默认开启，在没有为默认用户设置密码等特定条件下对远程访问施加限制。它是一道额外保护，计算可达性时要核对真实监听地址和连接路径。

## TLS 保护通道并验证对端 <a href="#tls" id="tls"></a>

`TLS` 握手发生在 Redis 命令之前，可利用证书验证身份并保护传输机密性。tls-port 和普通 port 可以分别配置，客户端需要连接正确端口和协议。Redis `TLS` 配置默认要求客户端证书，可通过 tls-auth-clients 改变。是否要求客户端证书会改变认证边界。主从、Sentinel 和 Cluster 内部也有节点间链路。仅给应用端口配置 `TLS` 不能证明其他链路采用相同保护。

## AUTH 将连接绑定到身份 <a href="#authentication" id="authentication"></a>

Redis 6 起 ACL 支持 `AUTH` username password。传统单参数 `AUTH` 以 default 用户认证。是否能执行 `PING`、读写 key 或发布消息，由认证身份对应的 ACL 决定。客户端连接成功但命令收到 `NOAUTH` 时，应先看该连接有无有效认证。收到 `NOPERM` 则应检查命令、key 或 channel 是否被授予。应用、持久化工具和复制链路不必共享同一权限集合。

## ACL 如何同时检查命令与资源 <a href="#authorization" id="authorization"></a>

允许 `GET` 只解决命令检查，还要通过 key 模式。发布和订阅则要通过 channel 模式。Redis 7 的选择器支持多套允许条件，单套规则需要覆盖整条命令涉及的对象，详见 [ACL 选择器](acl-selectors.md)。可在有诊断权限的目标节点用 `ACL WHOAMI` 确认当前连接身份，再针对待验证命令使用 `ACL DRYRUN`。后者自 7.0 起可模拟授权结果，无需真实执行该数据操作。验证时应从应用使用的协议、入口和身份出发。

## 官方参考 <a href="#references" id="references"></a>

* [Redis 安全模型](https://redis.io/docs/latest/operate/oss_and_stack/management/security/)
* [Redis TLS](https://redis.io/docs/latest/operate/oss_and_stack/management/security/encryption/)
* [Redis ACL](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/)
* [ACL DRYRUN](https://redis.io/docs/latest/commands/acl-dryrun/)
* [Redis 7.2.17 配置](https://github.com/redis/redis/blob/7.2.17/redis.conf)

返回 [本章导读](instance-baseline.md) · [知识地图](../overview.md)
