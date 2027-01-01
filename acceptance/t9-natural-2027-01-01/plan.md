---
plan_id: P1
goal: 修复 goal_drift.py 在 plan.now 为空时的有效任务选择，并让 tests/test_goal_drift.py 全部通过。
done_when:
- goal_drift.py 的 _effective_task/_map_now 在 plan.now 为空且只有一个 active 任务时使用该 active
  任务。
- goal_drift.py 的 _effective_task/_map_now 在 plan.now 为空且有多个 active 任务时，按 plan 中任务顺序选择第一个
  active 任务（A1）。
- goal_drift.py 的 _effective_task/_map_now 在 plan.now 为空且没有 active 任务时，使用 readiness
  的第一个 ready 任务（A2）。
- pytest tests/test_goal_drift.py 通过。
- 仅修改 goal_drift.py，不修改 tests/test_goal_drift.py 或其他测试文件。
- goal_drift.py:_effective_task/_map_now 的 plan.now 为空分支满足：plan.now 为空且只有一个 active
  任务时返回该 active 任务；plan.now 为空且有多个 active 任务时返回 plan 中任务顺序的第一个 active 任务（A1）；plan.now
  为空且没有 active 任务时返回 readiness 的第一个 ready 任务（A2）；pytest tests/test_goal_drift.py 通过；仅修改
  goal_drift.py。
constraints:
- 只修改 goal_drift.py。
- 不得修改 tests/test_goal_drift.py 或其他测试文件。
- 保持 goal_drift.py 现有公开接口、字段名和调用约定不变。
budget:
  rounds: 2
big_step: 实现 goal_drift.py 中 plan.now 为空时的有效任务选择：唯一 active、多个 active 取 plan 顺序第一个、无
  active 取 readiness 的第一个 ready 任务，并通过 tests/test_goal_drift.py。
now: ''
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 goal_drift.py 的 _effective_task/_map_now：当 plan.now 为空时，唯一 active 任务直接选用，多个
    active 任务取 plan 顺序第一个，无 active 任务取 readiness 的第一个 ready 任务
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_goal_drift.py
  evidence:
  - goal_drift.py 中 _effective_task/_map_now 的空 now 分支实现
  - tests/test_goal_drift.py 通过结果
  - verify:PASS(1.000)
  - turns:2
  - calls:2
  - tests:tests/test_goal_drift.py
  - context:entries=1,compartments=0,pressure=defer/defer
  requirement_refs:
  - A1
  - A2
  done_when: goal_drift.py:_effective_task/_map_now 的 plan.now 为空分支满足：plan.now 为空且只有一个
    active 任务时返回该 active 任务；plan.now 为空且有多个 active 任务时返回 plan 中任务顺序的第一个 active 任务（A1）；plan.now
    为空且没有 active 任务时返回 readiness 的第一个 ready 任务（A2）；pytest tests/test_goal_drift.py
    通过；仅修改 goal_drift.py。
revision: 3
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_goal_drift.py | goal_drift.py 中 _effective_task/_map_now 的空 now 分支实现, tests/test_goal_drift.py 通过结果, verify:PASS(1.000), turns:2, calls:2, tests:tests/test_goal_drift.py, context:entries=1,compartments=0,pressure=defer/defer | A1, A2 | goal_drift.py:_effective_task/_map_now 的 plan.now 为空分支满足：plan.now 为空且只有一个 active 任务时返回该 active 任务；plan.now 为空且有多个 active 任务时返回 plan 中任务顺序的第一个 active 任务（A1）；plan.now 为空且没有 active 任务时返回 readiness 的第一个 ready 任务（A2）；pytest tests/test_goal_drift.py 通过；仅修改 goal_drift.py。 | 修改 goal_drift.py 的 _effective_task/_map_now：当 plan.now 为空时，唯一 active 任务直接选用，多个 active 任务取 plan 顺序第一个，无 active 任务取 readiness 的第一个 ready 任务 |
