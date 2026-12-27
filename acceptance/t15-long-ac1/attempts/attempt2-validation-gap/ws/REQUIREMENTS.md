
## A1
- 字段：shipping_fee.negative_weight
- 问题：shipping_fee(weight_g) 对负重量应返回什么？
- 选项：返回 0 分（与 <=1000g 免费一致） | 抛出 ValueError 表示非法输入 | 按 0g 处理并返回 0 分 | 都不对，我直接说
- 默认：返回 0 分（与 <=1000g 免费一致）
- 影响：决定 src/shipping.py 对 weight_g < 0 的分支实现及是否需要额外的异常测试/调用方错误处理。
- 回答：返回 0 分（与 <=1000g 免费一致）
- 来源：ASSUME
