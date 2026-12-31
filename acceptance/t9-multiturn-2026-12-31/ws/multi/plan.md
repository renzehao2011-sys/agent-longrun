---
plan_id: P1
goal: 完善 Counter.reset()，并为后续 snapshot() 保留验收标准
done_when:
- D1
- D2
constraints: []
budget:
  rounds: 4
big_step: S2
now: ''
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 在 src/a.py 按已确认需求实现 Counter.reset()
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_a.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_a.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs:
  - A1
  done_when: D1
- id: T2
  title: 在 src/a.py 的 Counter 类中实现 snapshot()
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_snapshot.py
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_snapshot.py
  - context:entries=0,compartments=0,pressure=defer/defer/defer
  requirement_refs:
  - A2
  done_when: D2
revision: 6
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_a.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_a.py, context:entries=0,compartments=0,pressure=defer | A1 | D1 | 在 src/a.py 按已确认需求实现 Counter.reset() |
| T2 | done |  |  |  | pytest tests/test_snapshot.py | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_snapshot.py, context:entries=0,compartments=0,pressure=defer/defer/defer | A2 | D2 | 在 src/a.py 的 Counter 类中实现 snapshot() |
