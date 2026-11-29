# WATCH 与 EXEC 怎样判断并发修改

> 适用：Redis Open Source 7.2.x，数据节点的单机、主从、Sentinel 和 Cluster。
>
> 草稿 · 更新 2026-11-25 · 标签 架构、事务

相关术语：MULTI EXEC、原子性、pipeline、批量、乐观锁、redis事务、watch、eval、函数、redis functions

## Pipeline、事务、WATCH 与 Lua <a href="#concept-redis-transaction" id="concept-redis-transaction"></a>

**概念** Pipeline 批量发送请求，MULTI / EXEC 连续执行入队命令，WATCH 做乐观并发检查，Lua 支持服务端条件分支。

**设计原理**

* **Pipeline** 连续发送，集中读取回复，减少网络往返。每条命令仍按独立操作执行。
* **MULTI / EXEC 与 WATCH** EXEC 连续执行已入队的命令。被 WATCH 的键发生修改时，EXEC 放弃整批。执行时某条命令出错，已完成的修改保留。
* **Lua** 脚本按读取结果判断并写入，普通命令在脚本期间等待。脚本中途报错也保留前面成功的写入。

**流程图**

```mermaid
flowchart TB
  accTitle: Pipeline、事务、WATCH 与 Lua
  accDescr: 按需要区分减少往返、连续执行、冲突判定和服务端分支。
  A["多步 Redis 操作"] --> B["Pipeline → 批量往返"]
  A --> C["MULTI / EXEC → 连续执行"]
  C --> D["WATCH → 冲突时放弃 EXEC"]
  A --> E["Lua → 读结果后条件分支"]
```

按需要区分减少往返、连续执行、冲突判定和服务端分支。

**详解与参考**

两个客户端都读到库存 1，随后各自减 1。两条单独执行的命令之间可以插进另一条写入。`WATCH` 让服务端记住客户端依赖了哪些键，到真正执行时再核对这段依赖是否仍然成立。

## 服务端何时检查被监视的键 <a href="#sec-1" id="sec-1"></a>

1. A 先在连接上发送 `WATCH demo:stock`，再读取库存。若先读再监视，中间已经存在无法察觉的并发修改窗口。
2. B 改写被监视键时，Redis 会让相关客户端的乐观事务失效。判定依据是键曾发生修改，即便 B 把值改回原值也不能恢复 A 的资格。7.2 中过期和淘汰同样可能触发失效。
3. A 发送 `MULTI` 后，普通命令先排入这条连接的事务队列。此时 A 收到的 QUEUED 只代表入队成功。
4. 收到 `EXEC` 时，如果监视已失效，返回空结果且队列中命令都不执行。若检查通过，服务端连续执行队列，返回每条命令各自的结果，最后撤销本次监视。

## 两个终端推演一次失败和一次成功 <a href="#sec-2" id="sec-2"></a>

在空的教学单机启动两个交互式客户端。下列每一列都要在**同一条连接**中依次输入；打开两个终端，各执行一次以下命令。Cluster 中应连接负责该槽的主节点，事务涉及的键须同槽。

```bash
redis-cli -p 6379
```

| 次序 | A 窗口 | B 窗口 | 要观察的状态 |
| --- | --- | --- | --- |
| 1 | `SET demo:stock 1`，然后 `WATCH demo:stock`、`GET demo:stock` | 等待 | 读取到基于当前值作决定的输入。 |
| 2 | 等待 | `SET demo:stock 2`，再 `SET demo:stock 1` | A 依赖的值发生过修改。 |
| 3 | `MULTI`、`DECR demo:stock`、`EXEC` | 等待 | EXEC 返回空结果。GET 仍应读到 1。 |
| 4 | 重新 `WATCH` 同一个键，重新 GET，确认大于零，再执行 MULTI、DECR、EXEC | 等待 | 没有新的竞争，队列返回一个整数，库存变成 0。 |

## 读懂三种失败 <a href="#sec-3" id="sec-3"></a>

入队时如果命令本身无法解析，例如参数数量错误，Redis 会标记事务有问题，EXEC 报 EXECABORT。监视失效返回空结果，业务应重新读取并计算，设置重试上限，避免高竞争时持续空转。还有一种情况只在执行时才知道：对一个 String 执行 HSET 会返回 WRONGTYPE；同一事务中其他有效命令仍会执行，已完成的修改没有自动回滚。

如果库存变更仅表达“无条件加一个整数”，一个 INCRBY 就足够；如果必须检查库存、余额或多字段约束，才需要上述条件提交或等价的服务端原子逻辑。客户端在发出 EXEC 后超时也会产生结果未知，简单重发可能重复扣减；业务唯一编号需与扣减放在同一原子边界内。

**个人实验验证（Redis 7.2.17）。** 两个独立连接实测 B 将 1 改成 2 再改回 1 后，A 的 EXEC 返回空结果。A 重新监视且没有竞争时返回 0。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[一条 Redis 命令怎样读取内存对象](request-execution.md)。

* [Redis 事务、错误处理与乐观并发控制](https://redis.io/docs/latest/develop/using-commands/transactions/)
* [WATCH 的连接生命周期](https://redis.io/docs/latest/commands/watch/) 与 [EXEC 返回值](https://redis.io/docs/latest/commands/exec/)
* [Redis 7.2.17 的事务与监视实现](https://github.com/redis/redis/blob/7.2.17/src/multi.c)
