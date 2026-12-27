
## A1
- 字段：shipping_fee.negative_weight
- 问题：shipping_fee(weight_g) 收到负重量（weight_g < 0）时应返回什么？
- 选项：返回 0 | 抛出 ValueError | 按重量绝对值计算 | 按 0 处理并返回 0（与 0g 相同） | 都不对，我直接说
- 默认：返回 0
- 影响：决定 src/shipping.py 中 shipping_fee 对负数输入的实现分支与可能新增的异常行为，影响边界用例验证方式。
- 回答：返回 0
- 来源：ASSUME
