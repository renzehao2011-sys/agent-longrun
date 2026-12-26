---
plan_id: P1
goal: 修 f
done_when:
- D1
constraints: []
budget:
  rounds: 2
big_step: ''
now: ''
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 改 src/a.py 的 f 返回 2，使 tests/test_a.py 通过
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
  - context:entries=2,compartments=1,historian=1,pressure=defer
  requirement_refs:
  - A1
  done_when: D1
revision: 3
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_a.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_a.py, context:entries=2,compartments=1,historian=1,pressure=defer | A1 | D1 | 改 src/a.py 的 f 返回 2，使 tests/test_a.py 通过 |
