# ASK QUEUE

## A1
- 问题：当 plan.now 为空且存在多个 active 任务时，_effective_task 应选择哪一个？
- 默认：按 plan 中任务顺序的第一个 active 任务
- 来源：ASSUME
- 影响：决定 _effective_task 的返回值和 _map_now 的任务映射，直接影响 now 为空时 observe 的漂移判定及相应用例。
