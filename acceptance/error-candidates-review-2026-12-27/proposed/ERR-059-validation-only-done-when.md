# ERR-059：planner 把 tests 未修改列成 done_when，任务全完成后 short planner 返回 gaps

- **日期**：2026-12-27 ｜ **级别**：S1 ｜ **状态**：Fixed（仅 prompt 约束，未加机制兜底）
- **模块**：T15 planner / short planner（`planner_adapter.py`）
- **分类**：pap-longrun / 规划与任务契约

## 现象

T15-LONG-AC1 第二次真实运行：6 个任务全部 `ok`、6 个测试通过、
O4 PROCEED，但 run 最终返回 `needs_clarification`；short planner 指出
`done_when` 中“tests/ 下所有测试文件未被修改”属于纯校验项、没有代码任务，
questioner 无问题可问（exit=3）。

## 根因

1. initial planner prompt 没有区分可由代码变更/测试验证的 `done_when` 与
   “不要修改测试”这类约束，模型两者都写入；
2. short planner prompt 未说明测试未修改由 executor 可写范围/门禁保证，
   于是对纯验证项返回 gaps；
3. driver 按 fail-closed 返回 `needs_clarification`。

## 解决

initial planner prompt 要求“不要修改测试”这类约束只放 `constraints`、不另列
`done_when`；short planner prompt 明确测试未修改等纯验证项由 executor/门禁
保证，不为纯验证项生成任务或 gaps。commit `3ad26dd`；第三次真实运行
completed（6 passed、O4 PROCEED）。测试：
`tests/test_planner_adapter.py::test_planner_prompts_avoid_validation_only_done_when`。

注意：本次只改 prompt，未改 short planner/driver 的 gaps 判定逻辑；
该测试只断言 prompt 文案，行为证据来自这一次真实运行。

## 预防

- `[x]` 区分代码验收判据与约束，避免纯验证项进入 `done_when`
- `[x]` short planner 对已由门禁/范围保证的约束不返回 gaps
- `[x]` 保留第二次失败尝试：`acceptance/t15-long-ac1/attempts/attempt2-validation-gap/`

## 现场

`planner_adapter.py` · commit `3ad26dd` ·
`acceptance/t15-long-ac1/README.md`
