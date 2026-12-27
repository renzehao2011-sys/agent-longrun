---
plan_id: P1
goal: 修复 src/ops_1.py 至 src/ops_10.py 中的 apply_1 至 apply_10，使各自返回 x + N，并让对应 10 个测试文件全部通过，不修改任何测试文件。
done_when:
- src/ops_1.py 中 apply_1(x) 返回 x + 1，且 tests/test_ops_1.py 通过
- src/ops_2.py 中 apply_2(x) 返回 x + 2，且 tests/test_ops_2.py 通过
- src/ops_3.py 中 apply_3(x) 返回 x + 3，且 tests/test_ops_3.py 通过
- src/ops_4.py 中 apply_4(x) 返回 x + 4，且 tests/test_ops_4.py 通过
- src/ops_5.py 中 apply_5(x) 返回 x + 5，且 tests/test_ops_5.py 通过
- src/ops_6.py 中 apply_6(x) 返回 x + 6，且 tests/test_ops_6.py 通过
- src/ops_7.py 中 apply_7(x) 返回 x + 7，且 tests/test_ops_7.py 通过
- src/ops_8.py 中 apply_8(x) 返回 x + 8，且 tests/test_ops_8.py 通过
- src/ops_9.py 中 apply_9(x) 返回 x + 9，且 tests/test_ops_9.py 通过
- src/ops_10.py 中 apply_10(x) 返回 x + 10，且 tests/test_ops_10.py 通过
- src/ops_1.py 的 apply_1(x) 返回 x + 1，tests/test_ops_1.py 通过
- src/ops_2.py 的 apply_2(x) 返回 x + 2，tests/test_ops_2.py 通过
- src/ops_3.py 的 apply_3(x) 返回 x + 3，tests/test_ops_3.py 通过
- src/ops_4.py 的 apply_4(x) 返回 x + 4，tests/test_ops_4.py 通过
- src/ops_5.py 的 apply_5(x) 返回 x + 5，tests/test_ops_5.py 通过
- src/ops_6.py 的 apply_6(x) 返回 x + 6，tests/test_ops_6.py 通过
- src/ops_7.py 的 apply_7(x) 返回 x + 7，tests/test_ops_7.py 通过
- src/ops_8.py 的 apply_8(x) 返回 x + 8，tests/test_ops_8.py 通过
- src/ops_9.py 的 apply_9(x) 返回 x + 9，tests/test_ops_9.py 通过
- src/ops_10.py 的 apply_10(x) 返回 x + 10，tests/test_ops_10.py 通过
constraints:
- 不要修改 tests/ 目录下任何测试文件
- 只修改 src/ops_1.py 至 src/ops_10.py 中对应函数实现
- 保持函数签名 apply_N(x) 不变
budget:
  rounds: 10
big_step: 依次修复 10 个独立模块的 apply_N 函数
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/ops_1.py 的 apply_1(x)，使其返回 x + 1
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_1.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_1.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_1.py 的 apply_1(x) 返回 x + 1，tests/test_ops_1.py 通过
- id: T2
  title: 修改 src/ops_2.py 的 apply_2(x)，使其返回 x + 2
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_2.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_2.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_2.py 的 apply_2(x) 返回 x + 2，tests/test_ops_2.py 通过
- id: T3
  title: 修改 src/ops_3.py 的 apply_3(x)，使其返回 x + 3
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_3.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_3.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_3.py 的 apply_3(x) 返回 x + 3，tests/test_ops_3.py 通过
- id: T4
  title: 修改 src/ops_4.py 的 apply_4(x)，使其返回 x + 4
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_4.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_4.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_4.py 的 apply_4(x) 返回 x + 4，tests/test_ops_4.py 通过
- id: T5
  title: 修改 src/ops_5.py 的 apply_5(x)，使其返回 x + 5
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_5.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_5.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_5.py 的 apply_5(x) 返回 x + 5，tests/test_ops_5.py 通过
- id: T6
  title: 修改 src/ops_6.py 的 apply_6(x)，使其返回 x + 6
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_6.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_6.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_6.py 的 apply_6(x) 返回 x + 6，tests/test_ops_6.py 通过
- id: T7
  title: 修改 src/ops_7.py 的 apply_7(x)，使其返回 x + 7
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_7.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_7.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_7.py 的 apply_7(x) 返回 x + 7，tests/test_ops_7.py 通过
- id: T8
  title: 修改 src/ops_8.py 的 apply_8(x)，使其返回 x + 8
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_8.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_8.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_8.py 的 apply_8(x) 返回 x + 8，tests/test_ops_8.py 通过
- id: T9
  title: 修改 src/ops_9.py 的 apply_9(x)，使其返回 x + 9
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_9.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_9.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_9.py 的 apply_9(x) 返回 x + 9，tests/test_ops_9.py 通过
- id: T10
  title: 修改 src/ops_10.py 的 apply_10(x)，使其返回 x + 10
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_ops_10.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_ops_10.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/ops_10.py 的 apply_10(x) 返回 x + 10，tests/test_ops_10.py 通过
revision: 21
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest -q tests/test_ops_1.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_1.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_1.py 的 apply_1(x) 返回 x + 1，tests/test_ops_1.py 通过 | 修改 src/ops_1.py 的 apply_1(x)，使其返回 x + 1 |
| T2 | done |  |  |  | pytest -q tests/test_ops_2.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_2.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_2.py 的 apply_2(x) 返回 x + 2，tests/test_ops_2.py 通过 | 修改 src/ops_2.py 的 apply_2(x)，使其返回 x + 2 |
| T3 | done |  |  |  | pytest -q tests/test_ops_3.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_3.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_3.py 的 apply_3(x) 返回 x + 3，tests/test_ops_3.py 通过 | 修改 src/ops_3.py 的 apply_3(x)，使其返回 x + 3 |
| T4 | done |  |  |  | pytest -q tests/test_ops_4.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_4.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_4.py 的 apply_4(x) 返回 x + 4，tests/test_ops_4.py 通过 | 修改 src/ops_4.py 的 apply_4(x)，使其返回 x + 4 |
| T5 | done |  |  |  | pytest -q tests/test_ops_5.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_5.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_5.py 的 apply_5(x) 返回 x + 5，tests/test_ops_5.py 通过 | 修改 src/ops_5.py 的 apply_5(x)，使其返回 x + 5 |
| T6 | done |  |  |  | pytest -q tests/test_ops_6.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_6.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_6.py 的 apply_6(x) 返回 x + 6，tests/test_ops_6.py 通过 | 修改 src/ops_6.py 的 apply_6(x)，使其返回 x + 6 |
| T7 | done |  |  |  | pytest -q tests/test_ops_7.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_7.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_7.py 的 apply_7(x) 返回 x + 7，tests/test_ops_7.py 通过 | 修改 src/ops_7.py 的 apply_7(x)，使其返回 x + 7 |
| T8 | done |  |  |  | pytest -q tests/test_ops_8.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_8.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_8.py 的 apply_8(x) 返回 x + 8，tests/test_ops_8.py 通过 | 修改 src/ops_8.py 的 apply_8(x)，使其返回 x + 8 |
| T9 | done |  |  |  | pytest -q tests/test_ops_9.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_9.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_9.py 的 apply_9(x) 返回 x + 9，tests/test_ops_9.py 通过 | 修改 src/ops_9.py 的 apply_9(x)，使其返回 x + 9 |
| T10 | done |  |  |  | pytest -q tests/test_ops_10.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_ops_10.py, context:entries=0,compartments=0,pressure=defer |  | src/ops_10.py 的 apply_10(x) 返回 x + 10，tests/test_ops_10.py 通过 | 修改 src/ops_10.py 的 apply_10(x)，使其返回 x + 10 |
