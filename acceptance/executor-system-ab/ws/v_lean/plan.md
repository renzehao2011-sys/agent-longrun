---
plan_id: P1
goal: 4 tasks
done_when:
- D1
- D2
- D3
- D4
- tests/test_lib_1.py 通过
- tests/test_lib_2.py 通过
- tests/test_lib_3.py 通过
- tests/test_lib_4.py 通过
constraints: []
budget:
  rounds: 4
big_step: ''
now: ''
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 'src/lib_1.py: 修改 calc_1(x) 返回 x + 1'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_lib_1.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_1.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_lib_1.py 通过
- id: T2
  title: 'src/lib_2.py: 修改 calc_2(x) 返回 x + 2'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_lib_2.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_2.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_lib_2.py 通过
- id: T3
  title: 'src/lib_3.py: 修改 calc_3(x) 返回 x + 3'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_lib_3.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_3.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_lib_3.py 通过
- id: T4
  title: 'src/lib_4.py: 修改 calc_4(x) 返回 x + 4'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_lib_4.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_4.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_lib_4.py 通过
revision: 9
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_lib_1.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_1.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_lib_1.py 通过 | src/lib_1.py: 修改 calc_1(x) 返回 x + 1 |
| T2 | done |  |  |  | pytest tests/test_lib_2.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_2.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_lib_2.py 通过 | src/lib_2.py: 修改 calc_2(x) 返回 x + 2 |
| T3 | done |  |  |  | pytest tests/test_lib_3.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_3.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_lib_3.py 通过 | src/lib_3.py: 修改 calc_3(x) 返回 x + 3 |
| T4 | done |  |  |  | pytest tests/test_lib_4.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_4.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_lib_4.py 通过 | src/lib_4.py: 修改 calc_4(x) 返回 x + 4 |
