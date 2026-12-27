# ASK QUEUE

## A1
- 问题：src/shipping.py 的 shipping_fee(weight_g) 传入负重量（weight_g < 0）时应如何处理？
- 默认：返回 0（视为不超过 1000g 的免运费区间）
- 来源：ASSUME
- 影响：决定 shipping_fee 对负重量的分支实现与对应验证用例的期望值；仓库与测试均未约定，若选错会导致验收行为不一致。
