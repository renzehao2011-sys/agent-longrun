# ASK QUEUE

## A1
- 问题：Counter.reset() 清空计数后应返回什么？
- 默认：返回 None
- 来源：ASSUME
- 影响：决定 reset() 的实现方式与返回值断言，影响本次改动及验收测试。
