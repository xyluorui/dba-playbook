# DECIMAL、浮点与精确计算

> 适用 MySQL 8.0.x · 默认存储引擎 InnoDB
>
> 草稿 · 更新 2026-11-29 · 标签 架构

DECIMAL 按规定精度保存十进制数，FLOAT 与 DOUBLE 用二进制近似表示数值。

## 精度与标度 <a href="#precision" id="precision"></a>

DECIMAL(p,s) 中 p 是总有效位数，s 是小数位数，整数部分可用位数为 p-s。

列定义约束存储结果，计算中间值有各自的类型与精度推导。

## 运算与舍入 <a href="#arithmetic" id="arithmetic"></a>

表达式求值和写入目标列是两个步骤。中间计算可能保留更多小数，写入时再按目标列处理。

先逐行舍入再求和，与先求和再舍入可以得到不同结果。

## 二进制近似 <a href="#floating" id="floating"></a>

有限二进制位无法精确表示多数十进制小数，浮点计算会存在近似误差。适合科学量或允许误差的计算时，还要定义比较容差。

## 范围与 SQL 模式 <a href="#overflow" id="overflow"></a>

超出范围、截断和隐式转换的结果受类型与 SQL 模式影响。严格模式可将部分越界写入变为错误。

业务精度应涵盖最大值、单位转换和中间计算，再确定最终保存规则。

## 官方参考 <a href="#references" id="references"></a>

* [精确值与近似值的舍入](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/precision-math-rounding.html)
* [DECIMAL 的精度与存储](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/precision-math-decimal-characteristics.html)
* [数值越界处理](https://docs.oracle.com/cd/E17952_01/mysql-8.0-en/out-of-range-and-overflow.html)
