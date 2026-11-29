# Hash 的 listpack 如何查找字段并转换编码

> 适用：Redis Open Source 7.2.x，数据节点的单机、主从、Sentinel 和 Cluster。
>
> 草稿 · 更新 2026-11-25 · 标签 架构、内存

HGET 读的是一个 Hash 字段。两个 Hash 在 API 上完全一样，底层却可能采用紧凑排列的 listpack 或哈希表。观察时先记字段数和字段大小，再看对象编码，就能解释为何两个相似对象有不同的字节开销。

## 怎样在连续字节中找到字段 <a href="#sec-1" id="sec-1"></a>

在 listpack 中，Hash 按“字段、值、字段、值”存储，每个元素用自己的编码描述长度或整数内容，尾部附带可回退的长度信息。假设字段依次为 a、b、c。查找 c 时从第一个字段开始比较，跳过值再看下一个字段；找到 c 后读取紧接的值。缺失字段需要走到末尾。Redis 约束这种表示的最大规模，省去了每个字段各自的字典项和指针。

增加字段时可能要扩展连续内存；改长中间的值也可能移动后续字节。哈希表用散列值定位桶，在通常情况下按字段查找成本不随字段数线性增加，代价则包括桶、字典项和字符串分配。两个编码的取舍要结合字段数、写比例、字段长度和延迟要求。

## 哪一次写入触发转换 <a href="#sec-2" id="sec-2"></a>

Redis 7.2 上游默认 `hash-max-listpack-entries 512` 和 `hash-max-listpack-value 64`。前者计字段数，后者以字节检查字段名和字段值。等于阈值仍可保持 listpack，超过任一阈值就可能在写入路径转为 hashtable；还有 listpack 的整体大小安全检查。转换要读出原有字段和值并建立字典，对单次临界写入产生额外成本。调高阈值会延长紧凑编码的使用范围，也会增加可能的遍历和搬移成本。

在空的独占教学单机上，开启一份字段上限为 2、长度上限为 4 的临时配置。以下命令使用同一个测试数据节点，运行时设置会影响整个实例。

```bash
redis-cli -p 6379 CONFIG SET hash-max-listpack-entries 2 hash-max-listpack-value 4
redis-cli -p 6379 HSET demo:fields a 1 b 2
redis-cli -p 6379 OBJECT ENCODING demo:fields
redis-cli -p 6379 HSET demo:fields c 3
redis-cli -p 6379 OBJECT ENCODING demo:fields
redis-cli -p 6379 HDEL demo:fields c
redis-cli -p 6379 OBJECT ENCODING demo:fields
redis-cli -p 6379 HSET demo:width a 12345
redis-cli -p 6379 OBJECT ENCODING demo:width
```

两字段时预期为 listpack；加入第三字段变成 hashtable，此例删去 c 后仍是 hashtable。另一个对象的字段总数只有 1，但五字节值单独触发长度条件。使用汉字做测试时应计算编码后的字节数。

## 怎样比较节省的空间 <a href="#sec-3" id="sec-3"></a>

在同一分配器、同一版本和空实验实例中，给两种编码写入相同命名长度、相同字段和值的对象，再用 `redis-cli -p 6379 MEMORY USAGE demo:fields` 按字节比较。小对象单样本受内存分配粒度影响；用于容量规划时应汇总实际字段分布下的多组样本，同时对高频读写测延迟。TYPE 返回的 hash 只说明可以使用哪些命令，OBJECT ENCODING 才能回答当前采用哪种内部结构。

**个人实验验证（Redis 7.2.17）。** 字段上限设为 2、长度上限设为 4 时，依次观察到 listpack、hashtable、hashtable；新键的五字节值也触发 hashtable。

## 官方依据与延伸阅读 <a href="#sec-4" id="sec-4"></a>

本章导读见[一条 Redis 命令怎样读取内存对象](request-execution.md)。

* [Redis 内存优化中的紧凑编码](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/memory-optimization/)
* [Redis 7.2.17 Hash 查找与转换实现](https://github.com/redis/redis/blob/7.2.17/src/t_hash.c) 和 [listpack 布局](https://github.com/redis/redis/blob/7.2.17/src/listpack.c)
* [Redis 7.2.17 默认阈值](https://github.com/redis/redis/blob/7.2.17/redis.conf)
