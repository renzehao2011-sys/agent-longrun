# CAND-2026-12-27-planner-next-limit：planner next 列出全部任务导致 prepare 失败（next 最多 2 个）

- **状态**：candidate
- **级别**：S1
- **模块**：pap-longrun / T15 planner
- **作者**：agent
- **来源错误**：
- **数据集版本**：fa6a18919a6b8384484b5eeba122b639adea71ae

## 现象
T15-LONG-AC1 第一次真实运行：questioner/clarify 已写 A1，真实 planner 为 6 个任务输出了 next 列表；prepare 阶段被 validate_plan 拒绝，报“next 最多 2 个”，CLI exit=2，未进入执行。

## 复现
acceptance/t15-long-ac1/attempts/attempt1-next-limit/ws/ 与 cli.log：prepare failed: next 最多 2 个；plan_state.validate_plan 在 len(next)>2 时抛 PlanValidationError。

## 根因
初始/短程 planner prompt 只给了 next 字段示例但未说明最多 2 个；parse_initial_plan/parse_short_plan 未做上限校验，错误直到 validate_plan 才出现，且无法带反馈重试。

## 解决
planner prompt 明确 next 最多 2 个任务 id；parse_initial_plan/parse_short_plan 超限抛 PlannerOutputError，初始 planner 用已有错误反馈重试；commit 3ad26dd，新增回归测试。

commit `3ad26dd`

## 预防
tests/test_planner_adapter.py::test_planner_rejects_next_over_two；prompt 回归 test_planner_prompts_avoid_validation_only_done_when。

## 测试/门禁候选
- 测试：tests/test_planner_adapter.py
- 门禁：./run.sh
