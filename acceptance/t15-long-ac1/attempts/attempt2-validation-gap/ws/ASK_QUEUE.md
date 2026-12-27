# ASK QUEUE

## A1
- 问题：shipping_fee(weight_g) 对负重量应返回什么？
- 默认：返回 0 分（与 <=1000g 免费一致）
- 来源：ASSUME
- 影响：决定 src/shipping.py 对 weight_g < 0 的分支实现及是否需要额外的异常测试/调用方错误处理。
