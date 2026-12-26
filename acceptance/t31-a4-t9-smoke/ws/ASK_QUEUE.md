# ASK QUEUE

## A1
- 问题：Counter.reset() 清空计数后应返回什么？
- 默认：None（仅执行清空、不返回有效值，符合 Python 惯例）
- 来源：ASSUME
- 影响：决定 reset() 的返回语句实现；现有 tests/test_a.py 只断言 reset 可导入，不会验证返回值，因此返回值语义无法由测试或仓库推断，需你确认后实现。
