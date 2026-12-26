# T15-F6 修复验证（2026-12-26）

修复：`planner_adapter.py`（commit `f569b23`）

- initial planner prompt 明确 `budget.rounds >= 本计划待执行任务数`；
- `parse_initial_plan()` 校验：`budget.rounds` 小于待执行任务数时抛
  `PlannerOutputError`；
- `make_initial_planner()` 重试时把上次错误（如
  `budget.rounds=1 小于待执行任务数 2`）反馈给模型；
- 不静默放宽 driver 的预算语义。

离线回归：`tests/test_planner_adapter.py` 新增“预算不足拒绝”和“带反馈重试”
两条；`./run.sh` 通过（269→271 passed）。

真实模型验证：修复后重跑 C（`tools/rerun_real.py --tasks c`，全新
`/tmp/t15-f6-c-smoke`）：

- prepare ready，plan `budget.rounds=3`（不再出现首轮的 2/3 不匹配）；
- T1/T2/T3 全部 ok，`tests` 6 passed，exit_code=0；
- 7 个模型调用（questioner/planner/executor×3/reviewer/short_planner），
  tokens in/out = 8737 / 3632；
- O4 审查 PROCEED，0 findings；
- 本次 planner 首次即给出 rounds=3，未触发重试；预算不足的重试路径由
  `test_initial_planner_retries_budget_mismatch_with_feedback` 覆盖。

证据：`c/ws/`、`c/cli.log`、`summary.json`、`MANIFEST.sha256`。
修复前 C 的失败记录仍保留在
`acceptance/t31d_wired_smoke/attempts/ab-run-summary.json`。
