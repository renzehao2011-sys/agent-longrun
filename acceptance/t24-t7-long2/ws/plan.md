---
plan_id: P1
goal: 12 个独立小修复，补默认 historian 长轨迹采样
done_when:
- mod_1 修复
- mod_2 修复
- mod_3 修复
- mod_4 修复
- mod_5 修复
- mod_6 修复
- mod_7 修复
- mod_8 修复
- mod_9 修复
- mod_10 修复
- mod_11 修复
- mod_12 修复
constraints: []
budget:
  rounds: 12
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
  - turns:2
  - calls:2
  - tests:tests/test_mod_1.py
  - context:entries=2,compartments=0,pressure=defer/defer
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
  - turns:3
  - calls:3
  - tests:tests/test_mod_2.py
  - context:entries=10,compartments=1,pressure=defer/defer/defer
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
  - context:entries=12,compartments=1,pressure=defer/defer/defer/defer/defer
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
  - context:entries=14,compartments=2,historian=1,pressure=defer/defer/defer/defer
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
  - turns:2
  - calls:2
  - tests:tests/test_mod_5.py
  - context:entries=16,compartments=2,pressure=defer/defer
  requirement_refs: []
  done_when: mod_5 修复
- id: T6
  title: 'src/mod_6.py: 修改前先 need: observe src/mod_6.py 与 tests/test_mod_6.py 各一次，再修改
    src/mod_6.py 的 f_6，使 f_6(2) 返回 8'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_6.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_6.py
  - context:entries=18,compartments=2,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: mod_6 修复
- id: T7
  title: 'src/mod_7.py: 修改前先 need: observe src/mod_7.py 与 tests/test_mod_7.py 各一次，再修改
    src/mod_7.py 的 f_7，使 f_7(2) 返回 9'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_7.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_7.py
  - context:entries=20,compartments=3,historian=1,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: mod_7 修复
- id: T8
  title: 'src/mod_8.py: 修改前先 need: observe src/mod_8.py 与 tests/test_mod_8.py 各一次，再修改
    src/mod_8.py 的 f_8，使 f_8(2) 返回 10'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_8.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_8.py
  - context:entries=21,compartments=3,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: mod_8 修复
- id: T9
  title: 'src/mod_9.py: 修改前先 need: observe src/mod_9.py 与 tests/test_mod_9.py 各一次，再修改
    src/mod_9.py 的 f_9，使 f_9(2) 返回 11'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_9.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_9.py
  - context:entries=23,compartments=3,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: mod_9 修复
- id: T10
  title: 'src/mod_10.py: 修改前先 need: observe src/mod_10.py 与 tests/test_mod_10.py 各一次，再修改
    src/mod_10.py 的 f_10，使 f_10(2) 返回 12'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_10.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_10.py
  - context:entries=4,compartments=0,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: mod_10 修复
- id: T11
  title: 'src/mod_11.py: 修改前先 need: observe src/mod_11.py 与 tests/test_mod_11.py 各一次，再修改
    src/mod_11.py 的 f_11，使 f_11(2) 返回 13'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_11.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_mod_11.py
  - context:entries=6,compartments=0,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: mod_11 修复
- id: T12
  title: 'src/mod_12.py: 修改前先 need: observe src/mod_12.py 与 tests/test_mod_12.py 各一次，再修改
    src/mod_12.py 的 f_12，使 f_12(2) 返回 14'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_12.py
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_mod_12.py
  - context:entries=8,compartments=1,historian=1,pressure=defer/defer/defer
  requirement_refs: []
  done_when: mod_12 修复
revision: 25
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_mod_1.py | verify:PASS(1.000), turns:2, calls:2, tests:tests/test_mod_1.py, context:entries=2,compartments=0,pressure=defer/defer |  | mod_1 修复 | src/mod_1.py: 修改前先 need: observe src/mod_1.py 与 tests/test_mod_1.py 各一次，再修改 src/mod_1.py 的 f_1，使 f_1(2) 返回 3 |
| T2 | done |  |  |  | pytest tests/test_mod_2.py | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_mod_2.py, context:entries=10,compartments=1,pressure=defer/defer/defer |  | mod_2 修复 | src/mod_2.py: 修改前先 need: observe src/mod_2.py 与 tests/test_mod_2.py 各一次，再修改 src/mod_2.py 的 f_2，使 f_2(2) 返回 4 |
| T3 | done |  |  |  | pytest tests/test_mod_3.py | verify:PASS(1.000), turns:5, calls:5, tests:tests/test_mod_3.py, context:entries=12,compartments=1,pressure=defer/defer/defer/defer/defer |  | mod_3 修复 | src/mod_3.py: 修改前先 need: observe src/mod_3.py 与 tests/test_mod_3.py 各一次，再修改 src/mod_3.py 的 f_3，使 f_3(2) 返回 5 |
| T4 | done |  |  |  | pytest tests/test_mod_4.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_4.py, context:entries=14,compartments=2,historian=1,pressure=defer/defer/defer/defer |  | mod_4 修复 | src/mod_4.py: 修改前先 need: observe src/mod_4.py 与 tests/test_mod_4.py 各一次，再修改 src/mod_4.py 的 f_4，使 f_4(2) 返回 6 |
| T5 | done |  |  |  | pytest tests/test_mod_5.py | verify:PASS(1.000), turns:2, calls:2, tests:tests/test_mod_5.py, context:entries=16,compartments=2,pressure=defer/defer |  | mod_5 修复 | src/mod_5.py: 修改前先 need: observe src/mod_5.py 与 tests/test_mod_5.py 各一次，再修改 src/mod_5.py 的 f_5，使 f_5(2) 返回 7 |
| T6 | done |  |  |  | pytest tests/test_mod_6.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_6.py, context:entries=18,compartments=2,pressure=defer/defer/defer/defer |  | mod_6 修复 | src/mod_6.py: 修改前先 need: observe src/mod_6.py 与 tests/test_mod_6.py 各一次，再修改 src/mod_6.py 的 f_6，使 f_6(2) 返回 8 |
| T7 | done |  |  |  | pytest tests/test_mod_7.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_7.py, context:entries=20,compartments=3,historian=1,pressure=defer/defer/defer/defer |  | mod_7 修复 | src/mod_7.py: 修改前先 need: observe src/mod_7.py 与 tests/test_mod_7.py 各一次，再修改 src/mod_7.py 的 f_7，使 f_7(2) 返回 9 |
| T8 | done |  |  |  | pytest tests/test_mod_8.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_8.py, context:entries=21,compartments=3,pressure=defer/defer/defer/defer |  | mod_8 修复 | src/mod_8.py: 修改前先 need: observe src/mod_8.py 与 tests/test_mod_8.py 各一次，再修改 src/mod_8.py 的 f_8，使 f_8(2) 返回 10 |
| T9 | done |  |  |  | pytest tests/test_mod_9.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_9.py, context:entries=23,compartments=3,pressure=defer/defer/defer/defer |  | mod_9 修复 | src/mod_9.py: 修改前先 need: observe src/mod_9.py 与 tests/test_mod_9.py 各一次，再修改 src/mod_9.py 的 f_9，使 f_9(2) 返回 11 |
| T10 | done |  |  |  | pytest tests/test_mod_10.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_10.py, context:entries=4,compartments=0,pressure=defer/defer/defer/defer |  | mod_10 修复 | src/mod_10.py: 修改前先 need: observe src/mod_10.py 与 tests/test_mod_10.py 各一次，再修改 src/mod_10.py 的 f_10，使 f_10(2) 返回 12 |
| T11 | done |  |  |  | pytest tests/test_mod_11.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_mod_11.py, context:entries=6,compartments=0,pressure=defer/defer/defer/defer |  | mod_11 修复 | src/mod_11.py: 修改前先 need: observe src/mod_11.py 与 tests/test_mod_11.py 各一次，再修改 src/mod_11.py 的 f_11，使 f_11(2) 返回 13 |
| T12 | done |  |  |  | pytest tests/test_mod_12.py | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_mod_12.py, context:entries=8,compartments=1,historian=1,pressure=defer/defer/defer |  | mod_12 修复 | src/mod_12.py: 修改前先 need: observe src/mod_12.py 与 tests/test_mod_12.py 各一次，再修改 src/mod_12.py 的 f_12，使 f_12(2) 返回 14 |
