# ERR-058：planner next 列出全部任务导致 prepare 失败（next 最多 2 个）

- **日期**：2026-12-27 ｜ **级别**：S1 ｜ **状态**：Fixed
- **模块**：T15 planner（`planner_adapter.py`、`plan_state.py`）
- **分类**：pap-longrun / 规划与任务契约

## 现象

T15-LONG-AC1 第一次真实运行：questioner/clarify 已写 A1，真实 planner 为
6 个任务输出的 `next` 列表；prepare 阶段被 `validate_plan` 拒绝，
`prepare failed: next 最多 2 个`（exit=2），未进入执行。

## 根因

1. initial/short planner prompt 只给了 `next` 字段示例，未说明最多 2 个；
2. `parse_initial_plan`/`parse_short_plan` 未在解析期检查上限，错误到
   `validate_plan` 才出现；
3. 解析期错误没有反馈重试机会。

## 解决

planner prompt 明确 `next` 最多 2 个任务 id；initial/short 解析超限抛
`PlannerOutputError`，初始 planner 用已有错误反馈机制重试。
commit `3ad26dd`。测试：
`tests/test_planner_adapter.py::test_planner_rejects_next_over_two`；
修复后同一长任务第三次运行 completed。

## 预防

- `[x]` 解析期对滚动窗口 `next` 上限 fail-closed
- `[x]` prompt 与 `plan_state` 校验口径一致
- `[x]` 真实失败尝试保留：`acceptance/t15-long-ac1/attempts/attempt1-next-limit/`

## 现场

`planner_adapter.py` · commit `3ad26dd` ·
`acceptance/t15-long-ac1/README.md`
