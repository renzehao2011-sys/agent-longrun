# ASK QUEUE

## A1
- 问题：Counter.reset() 清空计数后应返回什么？
- 默认：返回 None（就地清空，不返回计数）
- 来源：ASSUME
- 影响：决定 reset() 的实现签名与行为，以及验收时对返回值的断言方式。

## A2
- 问题：后续 Counter.snapshot() 应返回什么格式？
- 默认：返回 dict（键为计数名称，值为当前计数）
- 来源：ASSUME
- 影响：决定 snapshot() 的返回类型以及后续 D1/D2 验收时对返回值的断言方式。
