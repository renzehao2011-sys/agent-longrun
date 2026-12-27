---
plan_id: P1
goal: 5 个独立小修复，显式小窗口触发 pressure/reclaim
done_when:
- mod_1 修复
- mod_2 修复
- mod_3 修复
- mod_4 修复
- mod_5 修复
constraints: []
budget:
  rounds: 5
big_step: ''
now: ''
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 'src/mod_1.py: 修改前先 need: observe src/mod_1.py 与 tests/test_mod_1.py 各一次，再修改
    src/mod_1.py 的 f_1，使 f_1(2) 返回 3'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_1.py
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_mod_1.py
  - context:entries=2,compartments=0,pressure=defer/execute/force
  requirement_refs: []
  done_when: mod_1 修复
- id: T2
  title: 'src/mod_2.py: 修改前先 need: observe src/mod_2.py 与 tests/test_mod_2.py 各一次，再修改
    src/mod_2.py 的 f_2，使 f_2(2) 返回 4'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_2.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_2.py
  - context:entries=4,compartments=2,historian=2,pressure=defer/force/force/force
  requirement_refs: []
  done_when: mod_2 修复
- id: T3
  title: 'src/mod_3.py: 修改前先 need: observe src/mod_3.py 与 tests/test_mod_3.py 各一次，再修改
    src/mod_3.py 的 f_3，使 f_3(2) 返回 5'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_3.py
  evidence:
  - verify:PASS(1.000)
  - turns:5
  - calls:5
  - tests:tests/test_mod_3.py
  - context:entries=6,compartments=3,historian=1,pressure=defer/force/force/force/force
  requirement_refs: []
  done_when: mod_3 修复
- id: T4
  title: 'src/mod_4.py: 修改前先 need: observe src/mod_4.py 与 tests/test_mod_4.py 各一次，再修改
    src/mod_4.py 的 f_4，使 f_4(2) 返回 6'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_4.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_4.py
  - context:entries=8,compartments=5,historian=2,pressure=defer/force/force/force
  requirement_refs: []
  done_when: mod_4 修复
- id: T5
  title: 'src/mod_5.py: 修改前先 need: observe src/mod_5.py 与 tests/test_mod_5.py 各一次，再修改
    src/mod_5.py 的 f_5，使 f_5(2) 返回 7'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_5.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_5.py
  - context:entries=10,compartments=6,historian=1,pressure=defer/force/force/force
  requirement_refs: []
  done_when: mod_5 修复
revision: 11
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_mod_1.py | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_mod_1.py, context:entries=2,compartments=0,pressure=defer/execute/force |  | mod_1 修复 | src/mod_1.py: 修改前先 need: observe src/mod_1.py 与 tests/test_mod_1.py 各一次，再修改 src/mod_1.py 的 f_1，使 f_1(2) 返回 3 |
| T2 | done |  |  |  | pytest tests/test_mod_2.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_2.py, context:entries=4,compartments=2,historian=2,pressure=defer/force/force/force |  | mod_2 修复 | src/mod_2.py: 修改前先 need: observe src/mod_2.py 与 tests/test_mod_2.py 各一次，再修改 src/mod_2.py 的 f_2，使 f_2(2) 返回 4 |
| T3 | done |  |  |  | pytest tests/test_mod_3.py | verify:PASS(1.000), turns:5, calls:5, tests:tests/test_mod_3.py, context:entries=6,compartments=3,historian=1,pressure=defer/force/force/force/force |  | mod_3 修复 | src/mod_3.py: 修改前先 need: observe src/mod_3.py 与 tests/test_mod_3.py 各一次，再修改 src/mod_3.py 的 f_3，使 f_3(2) 返回 5 |
| T4 | done |  |  |  | pytest tests/test_mod_4.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_4.py, context:entries=8,compartments=5,historian=2,pressure=defer/force/force/force |  | mod_4 修复 | src/mod_4.py: 修改前先 need: observe src/mod_4.py 与 tests/test_mod_4.py 各一次，再修改 src/mod_4.py 的 f_4，使 f_4(2) 返回 6 |
| T5 | done |  |  |  | pytest tests/test_mod_5.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_5.py, context:entries=10,compartments=6,historian=1,pressure=defer/force/force/force |  | mod_5 修复 | src/mod_5.py: 修改前先 need: observe src/mod_5.py 与 tests/test_mod_5.py 各一次，再修改 src/mod_5.py 的 f_5，使 f_5(2) 返回 7 |
