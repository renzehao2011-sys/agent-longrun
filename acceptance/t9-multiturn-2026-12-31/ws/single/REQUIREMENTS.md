
## A1
- 字段：Counter.reset.return_value
- 问题：Counter.reset() 清空计数后应返回什么？
- 选项：返回 None | 返回 self（支持链式调用） | 返回重置前的计数值 | 都不对，我直接说
- 默认：返回 None
- 影响：决定 reset() 的实现方式与返回值断言，影响本次改动及验收测试。
- 回答：返回 None
- 来源：ASSUME
