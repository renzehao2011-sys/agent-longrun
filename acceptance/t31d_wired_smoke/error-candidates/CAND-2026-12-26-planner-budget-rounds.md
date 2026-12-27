# CAND-2026-12-26-planner-budget-rounds：planner 给出的 budget.rounds 小于任务数，导致任务未完成就 budget_exhausted

- **状态**：candidate
- **级别**：S2
- **模块**：pap-longrun / T15 planner budget
- **作者**：agent
- **来源错误**：
- **数据集版本**：fa6a18919a6b8384484b5eeba122b639adea71ae

## 现象
T31-a/b 接线后第一次 A/B/C 真实 smoke 中，C 的 planner 输出 budget.rounds=2 但 tasks 有 3 个；driver 在 T3 前返回 budget_exhausted（按设计检查预算），exit_code=3；全新重跑 C planner 给出 rounds=3 并 6 passed。

## 复现
acceptance/t31d_wired_smoke/attempts/ab-run-summary.json 中 c exit_code=3；/tmp/t15-core-wired-smoke2/c/ws/plan.md budget.rounds=2；重跑 /tmp/t15-core-wired-c2 通过。

## 根因
planner 对预算字段无最低约束/未按任务数给轮次；driver 按 plan.budget 执行是预期行为，但 planner 输出与任务规模不一致会使任务提前停。

## 解决
已修（commit f569b23，2026-12-26）：planner initial prompt 明确 budget.rounds>=待执行任务数；parse_initial_plan 不足即报 PlannerOutputError；make_initial_planner 带错误反馈重试；不静默放宽 driver 预算语义。

commit `f569b23`

## 预防
回归测试：tests/test_planner_adapter.py::test_initial_plan_requires_budget_rounds_cover_tasks、test_initial_planner_retries_budget_mismatch_with_feedback；真实 C 重跑与强制重试证据 acceptance/t31-f6-fix/。

## 测试/门禁候选
- 测试：tests/test_rerun_real.py
- 测试：tests/test_planner_adapter.py
- 门禁：./run.sh
