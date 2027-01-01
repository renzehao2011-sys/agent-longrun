
## A1
- 字段：_effective_task.multiple_active
- 问题：当 plan.now 为空且存在多个 active 任务时，_effective_task 应选择哪一个？
- 选项：按 plan 中任务顺序的第一个 active 任务 | 按任务优先级字段最高的 active 任务 | 按最近更新/最近变更的第一个 active 任务 | 返回 None，视为无唯一有效任务 | 都不对，我直接说
- 默认：按 plan 中任务顺序的第一个 active 任务
- 影响：决定 _effective_task 的返回值和 _map_now 的任务映射，直接影响 now 为空时 observe 的漂移判定及相应用例。
- 回答：按 plan 中任务顺序的第一个 active 任务
- 来源：ASSUME

## A2
- 字段：_effective_task.no_active_readiness
- 问题：当 plan.now 为空且没有任何 active 任务时，_effective_task 是否应使用 readiness 的第一个 ready 任务？
- 选项：使用 readiness 的第一个 ready 任务 | 返回 None，不选任何任务 | 都不对，我直接说
- 默认：返回 None，不选任何任务
- 影响：决定 plan.now 为空且无 active 任务时 _effective_task 与 _map_now 的返回语义，影响 observe 的漂移判定以及 tests/test_goal_drift.py 中无 active 任务场景的预期结果。
- 回答：使用 readiness 的第一个 ready 任务
- 来源：user
