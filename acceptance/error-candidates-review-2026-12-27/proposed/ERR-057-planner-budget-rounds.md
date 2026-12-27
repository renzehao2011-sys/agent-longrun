# ERR-057：planner 给出的 budget.rounds 小于任务数，导致任务未完成就 budget_exhausted

- **日期**：2026-12-26 ｜ **级别**：S2 ｜ **状态**：Fixed
- **模块**：T15 planner budget（`planner_adapter.py`）
- **分类**：pap-longrun / 规划与任务契约

## 现象

接线后 A/B/C 真实 smoke 中，C 的 planner 输出 `budget.rounds=2`，但 plan
有 3 个任务；driver 在 T3 前按设计返回 `budget_exhausted`（exit=3）。
全新重跑 C 时 planner 给出 `rounds=3` 并 6 passed。

## 根因

1. planner prompt 对 `budget.rounds` 没有覆盖任务数的最低要求；
2. `parse_initial_plan` 不在解析期校验预算与任务数，错误直到 driver 执行预算
   检查才表现为提前停止；
3. 模型重试没有反馈上一次的预算错误，格式/约束错误无法自修。

## 解决

initial planner prompt 要求 `budget.rounds >= 待执行任务数`；
`parse_initial_plan` 不足即抛 `PlannerOutputError`；
`make_initial_planner` 重试时把上次错误反馈给模型；不静默放宽 driver 预算
语义。commit `f569b23`。真实 C 重跑与强制预算不足重试证据
`acceptance/t31-f6-fix/`；测试：
`tests/test_planner_adapter.py::test_initial_plan_requires_budget_rounds_cover_tasks`、
`test_initial_planner_retries_budget_mismatch_with_feedback`。

## 预防

- `[x]` planner 输出预算与待执行任务数在解析期校验
- `[x]` 重试带错误反馈，不靠模型盲撞
- `[x]` driver 预算语义保持不变，不静默调大预算

## 现场

`planner_adapter.py` · commit `f569b23` ·
`acceptance/t31d_wired_smoke/attempts/ab-run-summary.json`、
`acceptance/t31-f6-fix/README.md`
