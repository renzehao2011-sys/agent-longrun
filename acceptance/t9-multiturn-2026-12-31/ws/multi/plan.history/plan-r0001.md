---
plan_id: P1
goal: 完善 Counter.reset()，并为后续 snapshot() 保留验收标准
done_when:
- D1
- D2
constraints: []
budget:
  rounds: 4
big_step: S1
now: T1
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 在 src/a.py 按已确认需求实现 Counter.reset()
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_a.py
  evidence: []
  requirement_refs:
  - A1
  done_when: D1
revision: 1
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | pending |  |  |  | pytest tests/test_a.py |  | A1 | D1 | 在 src/a.py 按已确认需求实现 Counter.reset() |
