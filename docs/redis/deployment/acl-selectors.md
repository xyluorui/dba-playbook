# Redis ACL 选择器如何判定命令与键权限

> 适用：Redis Open Source 7.2.x，自建单机、主从、Sentinel 管理的数据节点和原生 Cluster 节点。
>
> 草稿 · 更新 2026-11-25 · 标签 配置、安全、参数

设一个教学账号可以读取任意商品缓存，却只允许写自己的草稿。单独给它 GET、SET 和两个 key 模式，容易意外形成“所有命令都能作用于两个前缀”的组合。Redis 7.0 起提供 selector，可把每组命令与它自己的键范围绑定。

## 判定一次请求要同时满足哪些条件 <a href="#sec-1" id="sec-1"></a>

完成身份认证后，Redis 对请求判断命令或子命令是否获准，再判断相关的每个 key 是否匹配该选择器允许的访问类型和模式；Pub/Sub 频道另有频道权限。根规则相当于一组权限，额外 selector 各自有独立规则。只要有**同一组**规则能允许整条命令，请求就通过。不同 selector 各满足一半不能凑成一次授权。

设有两个选择器：甲允许 GET 和 MGET 读取 `demo:catalog:*`；乙允许 SET 写入 `demo:draft:*`。GET 商品命中甲。SET 草稿命中乙。SET 商品在甲缺少命令权限，在乙缺少键权限，所以被拒。MGET 同时读取商品和草稿时，甲不能覆盖第二个 key，乙也无法允许这条 MGET。

## 用 DRYRUN 验证授权矩阵 <a href="#sec-2" id="sec-2"></a>

在仅回环监听、无其他用户数据的隔离单机，用有管理权限的 redis-cli 执行。示例用户保持 off，无需设置或传输密码。ACL DRYRUN 模拟权限判断，不登录这个账号，也不改动被模拟的 key。单引号用于让 shell 将括号、星号按字面量传给 Redis。

```bash
redis-cli -p 6379 ACL SETUSER demo-reader reset off '(+get +mget %R~demo:catalog:*)' '(+set %W~demo:draft:*)'
redis-cli -p 6379 ACL DRYRUN demo-reader GET demo:catalog:a
redis-cli -p 6379 ACL DRYRUN demo-reader SET demo:draft:a value
redis-cli -p 6379 ACL DRYRUN demo-reader SET demo:catalog:a value
redis-cli -p 6379 ACL DRYRUN demo-reader MGET demo:catalog:a demo:draft:a
```

前两项预期通过，后两项被拒。再改变一个变量：保持键不变，把 GET 换成未授权的 HGET，即可观察命令许可与前缀许可分别如何影响结果。读写键模式 `%R~`、`%W~` 自 7.0 起可用；如果命令根据参数需要读取并写回原值，应按完整参数另测。在 7.2.17 的隔离实例，SET demo:draft:a value GET 会因乙缺少该键的读取许可而被拒绝；普通 SET 仍能通过。

## 在真实客户端边界再查一次 <a href="#sec-3" id="sec-3"></a>

DRYRUN 通过后，仍需验证连接身份、TLS、握手命令、实际目标节点等条件。访问 Cluster 的客户端首次发现和 MOVED 后刷新拓扑可能还会发额外命令；只验证一条 GET 的权限无法覆盖完整连接过程。ACL 用户和权限应在可能接收连接的节点分别确认。

谨慎把新规则追加到已有用户上。ACL SETUSER 的规则按顺序应用，已有权限会保留，除非明确清除或重置相应部分。列出能通过的样例和必须拒绝的样例，两者共同构成权限验收。勿在已有业务用户上照搬实验的 reset。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[启动并验收一个 Redis 实例](instance-baseline.md)。

* [Redis ACL 的根规则、读写键权限与 selector](https://redis.io/docs/latest/operate/oss_and_stack/management/security/acl/)
* [ACL SETUSER 规则语法](https://redis.io/docs/latest/commands/acl-setuser/) 和 [ACL DRYRUN](https://redis.io/docs/latest/commands/acl-dryrun/)
* [Redis 7.2.17 的选择器检查](https://github.com/redis/redis/blob/7.2.17/src/acl.c)
