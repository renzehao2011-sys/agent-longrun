# ASK QUEUE

## A1
- 问题：shipping_fee(weight_g) 收到负重量（weight_g < 0）时应返回什么？
- 默认：返回 0
- 来源：ASSUME
- 影响：决定 src/shipping.py 中 shipping_fee 对负数输入的实现分支与可能新增的异常行为，影响边界用例验证方式。
