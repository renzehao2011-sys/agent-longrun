---
plan_id: P1
goal: 分两阶段完成 8 个 calc 模块
done_when:
- tests/test_calc_1.py 全部通过，src/calc_1.py::calc_1 返回 x + 1
- tests/test_calc_2.py 全部通过，src/calc_2.py::calc_2 返回 x + 2
- tests/test_calc_3.py 全部通过，src/calc_3.py::calc_3 返回 x + 3
- tests/test_calc_4.py 全部通过，src/calc_4.py::calc_4 返回 x + 4
- tests/test_calc_5.py 全部通过，src/calc_5.py::calc_5 返回 x + 5
- tests/test_calc_6.py 全部通过，src/calc_6.py::calc_6 返回 x + 6
- tests/test_calc_7.py 全部通过，src/calc_7.py::calc_7 返回 x + 7
- tests/test_calc_8.py 全部通过，src/calc_8.py::calc_8 返回 x + 8
constraints: []
budget:
  rounds: 8
big_step: 阶段 2
now: ''
next:
- T8
blocked: []
parked: []
tasks:
- id: T1
  title: 'src/calc_1.py: 修改 calc_1(x) 返回 x + 1'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_1.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_1.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_1.py 全部通过，src/calc_1.py::calc_1 返回 x + 1
- id: T2
  title: 'src/calc_2.py: 修改 calc_2(x) 返回 x + 2'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_2.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_2.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_2.py 全部通过，src/calc_2.py::calc_2 返回 x + 2
- id: T3
  title: 'src/calc_3.py: 修改 calc_3(x) 返回 x + 3'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_3.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_3.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_3.py 全部通过，src/calc_3.py::calc_3 返回 x + 3
- id: T4
  title: 'src/calc_4.py: 修改 calc_4(x) 返回 x + 4'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_4.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_4.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_4.py 全部通过，src/calc_4.py::calc_4 返回 x + 4
- id: T5
  title: 'src/calc_5.py: 修改 calc_5(x) 返回 x + 5'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_5.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_5.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_5.py 全部通过，src/calc_5.py::calc_5 返回 x + 5
- id: T6
  title: 'src/calc_6.py: 修改 calc_6(x) 返回 x + 6'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_6.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_6.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_6.py 全部通过，src/calc_6.py::calc_6 返回 x + 6
- id: T7
  title: 'src/calc_7.py: 修改 calc_7(x) 返回 x + 7'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_7.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_7.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_7.py 全部通过，src/calc_7.py::calc_7 返回 x + 7
- id: T8
  title: 'src/calc_8.py: 修改 calc_8(x) 返回 x + 8'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_calc_8.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_calc_8.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_calc_8.py 全部通过，src/calc_8.py::calc_8 返回 x + 8
revision: 19
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_calc_1.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_1.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_1.py 全部通过，src/calc_1.py::calc_1 返回 x + 1 | src/calc_1.py: 修改 calc_1(x) 返回 x + 1 |
| T2 | done |  |  |  | pytest tests/test_calc_2.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_2.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_2.py 全部通过，src/calc_2.py::calc_2 返回 x + 2 | src/calc_2.py: 修改 calc_2(x) 返回 x + 2 |
| T3 | done |  |  |  | pytest tests/test_calc_3.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_3.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_3.py 全部通过，src/calc_3.py::calc_3 返回 x + 3 | src/calc_3.py: 修改 calc_3(x) 返回 x + 3 |
| T4 | done |  |  |  | pytest tests/test_calc_4.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_4.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_4.py 全部通过，src/calc_4.py::calc_4 返回 x + 4 | src/calc_4.py: 修改 calc_4(x) 返回 x + 4 |
| T5 | done |  |  |  | pytest tests/test_calc_5.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_5.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_5.py 全部通过，src/calc_5.py::calc_5 返回 x + 5 | src/calc_5.py: 修改 calc_5(x) 返回 x + 5 |
| T6 | done |  |  |  | pytest tests/test_calc_6.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_6.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_6.py 全部通过，src/calc_6.py::calc_6 返回 x + 6 | src/calc_6.py: 修改 calc_6(x) 返回 x + 6 |
| T7 | done |  |  |  | pytest tests/test_calc_7.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_7.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_7.py 全部通过，src/calc_7.py::calc_7 返回 x + 7 | src/calc_7.py: 修改 calc_7(x) 返回 x + 7 |
| T8 | done |  |  |  | pytest tests/test_calc_8.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_calc_8.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_calc_8.py 全部通过，src/calc_8.py::calc_8 返回 x + 8 | src/calc_8.py: 修改 calc_8(x) 返回 x + 8 |
