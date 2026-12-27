# CAND-2026-12-27-validation-only-done-when：planner 把“tests 未被修改”列成 done_when，任务全部完成后 short planner 返回 gaps，阻止 completed

- **状态**：candidate
- **级别**：S1
- **模块**：pap-longrun / T15 planner
- **作者**：agent
- **来源错误**：
- **数据集版本**：fa6a18919a6b8384484b5eeba122b639adea71ae

## 现象
T15-LONG-AC1 第二次真实运行：6 个任务全部 ok、6 个测试通过、O4 PROCEED，但 run 最终返回 needs_clarification；short planner 指出 done_when 中“tests/ 下所有测试文件未被修改”属于纯校验项，没有代码任务，questioner 无问题可问。

## 复现
acceptance/t15-long-ac1/attempts/attempt2-validation-gap/ws/plan.md 与 cli.log：run: needs_clarification — short planner reported gaps: tests/ 下所有测试文件未被修改；exit=3。

## 根因
initial planner prompt 没区分“可由代码变更/测试验证的 done_when”和“不要改测试”这类约束，模型两者都写入；short planner prompt 也未说明测试未修改由 executor 可写范围/门禁保证，于是对纯验证项返回 gaps，driver fail-closed。

## 解决
initial planner prompt 要求“不要修改测试”这类约束只放 constraints、不另列 done_when；short planner prompt 明确测试未修改等纯验证项由 executor/门禁保证、不出任务也不返回 gaps；commit 3ad26dd；第三次真实运行 completed（6 passed、O4 PROCEED）。

commit `3ad26dd`

## 预防
tests/test_planner_adapter.py::test_planner_prompts_avoid_validation_only_done_when；长期可用真实长任务回归。

## 测试/门禁候选
- 测试：tests/test_planner_adapter.py
- 门禁：./run.sh
