---
plan_id: P1
goal: 完成三个 calc 修复，验证人工审查与恢复
done_when:
- D1
- D2
- D3
constraints: []
budget:
  rounds: 3
big_step: ''
now: ''
next:
- T2
blocked: []
parked: []
tasks:
- id: T1
  title: 'src/calc_a.py: 修改 f(x) 返回 x + 1'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_a.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_a.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: D1
- id: T2
  title: 'src/calc_b.py: 修改 g(x) 返回 x + 2'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_b.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_b.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: D2
- id: T3
  title: 'src/calc_c.py: 修改 h(x) 返回 x + 3'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_c.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_c.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: D3
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_calc_a.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_a.py, context:entries=0,compartments=0,pressure=defer |  | D1 | src/calc_a.py: 修改 f(x) 返回 x + 1 |
| T2 | done |  |  |  | pytest tests/test_calc_b.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_b.py, context:entries=0,compartments=0,pressure=defer |  | D2 | src/calc_b.py: 修改 g(x) 返回 x + 2 |
| T3 | done |  |  |  | pytest tests/test_calc_c.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_c.py, context:entries=0,compartments=0,pressure=defer |  | D3 | src/calc_c.py: 修改 h(x) 返回 x + 3 |
