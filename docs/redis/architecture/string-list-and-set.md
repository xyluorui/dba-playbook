# String、List 与 Set 的逻辑类型和物理编码

> 适用 Redis 7.2.x · 单机、主从与 Cluster 单键操作，配置与实现以 Redis 7.2 为准
>
> 草稿 · 更新 2026-11-28 · 标签 架构、内存

相关术语：sds、embstr、quicklist、listpack、intset、hashtable、对象编码、object encoding、类型

## String、List、Set 与对象编码 <a href="#concept-redis-encodings" id="concept-redis-encodings"></a>

**概念** String 是字节串，List 是可重复的有序序列，Set 是去重集合。每种逻辑类型可以有多种内部编码。

**设计原理**

* **String** 整数用 int 编码。短字符串可把对象和 SDS 放进一次分配，较长的 raw 编码将两者分开。SDS 显式保存长度。
* **List** 小列表可用紧凑的 listpack。quicklist 用链连接成组的节点，让两端增删集中在端部。
* **Set** 小整数集合可用 intset，小集合也可满足 listpack 条件。规模或内容超出紧凑编码的条件时用字典，换取更快的成员查找。

**编码对照图**

```mermaid
flowchart TB
  accTitle: String、List、Set 与对象编码
  accDescr: 三类 value 对应不同的操作语义，具体编码由内容和规模决定。
  A["逻辑类型"] --> B["String：字节串或整数"]
  A --> C["List：保序、可重复"]
  A --> D["Set：去重"]
  B --> E["int / embstr / raw"]
  C --> F["listpack / quicklist"]
  D --> G["intset / listpack / 字典"]
```

三类 value 对应不同的操作语义，具体编码由内容和规模决定。

**详解与参考**

Redis 的逻辑类型规定可以对 value 做什么，内部编码决定实际怎样存。相同的 String 或 Set 可采用多种编码。使用 `TYPE` 看接口，用 `OBJECT ENCODING` 看实例中的布局。

## String 值与 SDS <a href="#string" id="string"></a>

String 是长度明确的字节序列，整数计数值也经由这个类型表示。7.2 的内部对象可使用 int、embstr、raw。满足条件的整数可以紧凑保存。短字符串的 embstr 将对象和 SDS 放在一次分配中，较长的 raw 将内容与对象分开。SDS 记录长度和已分配大小，可以保存含零字节的任意数据，查询长度无需扫描到字符串结尾。APPEND 等修改可能触发扩容或切换编码。

`INCR` 只对可表示为有符号 64 位整数的字符串做运算，超出范围或格式不合会报错。读取整段 String 的成本还包含真正返回的字节数。保存 1 MiB 内容和 1 KiB 内容时，即使都是一次 `GET`，字节传输和客户端解析量也相差 1,024 倍。

## List 维护可重复、有方向的值序列 <a href="#list" id="list"></a>

List 可以从两端推入和弹出，保留顺序，允许重复。7.2 的实现使用 listpack 或 quicklist，quicklist 用链接节点分组存储元素，小元素通常紧凑打包在节点中。分组把逐元素指针开销压低，也让端部操作通常只触碰端部少量节点。`LPOP` key count 的工作量随弹出数量增长。深位置的 `LINDEX` 和 `LRANGE` 要找起点再访问对应元素，不能按数组随机访问估算。

弹出会移除值，后续处理失败不会自动放回。若用两条 List 建模待办与处理中，`LMOVE` 可原子移动一项，确认和超时重领则由应用负责。原生消费组另见 [Stream 与 Pub/Sub](stream-and-pubsub.md)。

## Set 去重，编码会随成员变化 <a href="#set" id="set"></a>

Set 用成员字节值判等，不承诺迭代顺序。小的纯整数集合可使用有序的 intset。Redis 7.2 开始也可用 listpack 编码满足条件的小集合。更大的集合或不满足压缩条件的值可转为哈希表。intset 减少指针，插入时仍可能移动元素或为更宽的整数升级存储。哈希表通常让单成员查询保持常数级平均成本，同时消耗更多元数据。

交、并、差集要访问不止一个成员集合。若只检查是否有交集或只需基数，可考虑具备对应语义的命令，少传输成员。Cluster 中原生多 key 集合运算要求相关 key 同槽。

## 逻辑大小与字节大小 <a href="#observe" id="observe"></a>

个人实验验证（Redis 7.2.17 空白单机）。整数 42、短字符串 hello 与 256 字节 String 分别使用 int、embstr 与 raw。包含三个短元素的 List 使用 listpack，重复加入整数 1 的 Set 使用 intset，两个非整数成员的短 Set 使用 listpack。

对同一测试节点、同一类 key，可用 redis-cli `OBJECT ENCODING` 查看实际编码，分别用 `STRLEN`、`LLEN`、`SCARD` 查逻辑大小，最后用 `MEMORY USAGE` 检查估算字节。值长度、分配器对齐和容器元数据共同影响读数。包含嵌套元素时默认采样少量元素，换算容量应用代表性值并记录样本规模，详见 [大 key、热 key 与异步释放](../memory-analysis/key-size-and-lazyfree.md)。

## 官方参考 <a href="#references" id="references"></a>

* [Redis 数据类型](https://redis.io/docs/latest/develop/data-types/)
* [OBJECT ENCODING](https://redis.io/docs/latest/commands/object-encoding/)
* [Redis 7.2.17 字符串与 SDS](https://github.com/redis/redis/blob/7.2.17/src/sds.h)
* [Redis 7.2.17 List 实现](https://github.com/redis/redis/blob/7.2.17/src/t_list.c)
* [Redis 7.2.17 Set 实现](https://github.com/redis/redis/blob/7.2.17/src/t_set.c)
* [MEMORY USAGE](https://redis.io/docs/latest/commands/memory-usage/)

返回 [本章导读](request-execution.md) · [知识地图](../overview.md)
