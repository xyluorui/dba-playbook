# 字符集、排序规则与字符串比较

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

字符集定义字符如何编码，排序规则定义字符串如何比较与排序。相同字节在不同规则下可能有不同相等关系。

## 字符与字节 <a href="#encoding" id="encoding"></a>

utf8mb4 可以表示完整 Unicode 码点范围，字符数与占用字节数分别影响列长度和索引字节限制。

客户端、连接和列的字符集不一致时，转换可能导致错误或不可表示字符。

## 比较权重 <a href="#collation" id="collation"></a>

排序规则为字符建立比较权重，可区分或忽略大小写、重音等差异。WHERE、ORDER BY、GROUP BY 和唯一键都使用适用的比较语义。

二进制字符串按字节比较，非二进制列使用其字符集与 collation。

## 尾随空格 <a href="#padding" id="padding"></a>

PAD SPACE 与 NO PAD 影响尾随空格是否参与某些比较。不能仅凭视觉上相同或长度不同推导唯一性。

## 版本与默认值 <a href="#defaults" id="defaults"></a>

MySQL 8.0 的默认服务器字符集是 utf8mb4，默认排序规则是 utf8mb4\_0900\_ai\_ci。已有对象保留创建时或显式指定的配置。

改变 collation 可能改变索引顺序与唯一键冲突关系。

## 官方参考 <a href="#references" id="references"></a>

* [二进制字符串、\_bin 排序规则与尾随空格](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/charset-binary-collations.html)
* [排序规则名称中 ai、as、ci、cs 的意义](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/charset-collation-names.html)
