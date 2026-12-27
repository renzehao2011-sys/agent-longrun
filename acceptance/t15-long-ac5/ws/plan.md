---
plan_id: P1
goal: 完成 4 个独立修复：使 src/lib_1.py 的 calc_1(x) 返回 x + 1、src/lib_2.py 的 calc_2(x) 返回 x
  + 2、src/lib_3.py 的 calc_3(x) 返回 x + 3、src/lib_4.py 的 calc_4(x) 返回 x + 4，并使对应测试全部通过。
done_when:
- src/lib_1.py 中 calc_1(x) 返回 x + 1，且 tests/test_lib_1.py 通过。
- src/lib_2.py 中 calc_2(x) 返回 x + 2，且 tests/test_lib_2.py 通过。
- src/lib_3.py 中 calc_3(x) 返回 x + 3，且 tests/test_lib_3.py 通过。
- src/lib_4.py 中 calc_4(x) 返回 x + 4，且 tests/test_lib_4.py 通过。
- tests/ 下测试文件未被修改。
- src/lib_1.py 的 calc_1(x) 返回 x + 1，tests/test_lib_1.py 的 test_calc_1 通过，且测试文件未被修改。
- src/lib_2.py 的 calc_2(x) 返回 x + 2，tests/test_lib_2.py 的 test_calc_2 通过，且测试文件未被修改。
- src/lib_3.py 的 calc_3(x) 返回 x + 3，tests/test_lib_3.py 的 test_calc_3 通过，且测试文件未被修改。
- src/lib_4.py 的 calc_4(x) 返回 x + 4，tests/test_lib_4.py 的 test_calc_4 通过，且测试文件未被修改。
constraints:
- 不要修改 tests/ 下任何测试文件。
- 仅修改对应 src/lib_n.py 中的 calc_n 函数返回值，不改变函数签名。
budget:
  rounds: 4
big_step: 修复四个 calc 函数的返回值偏移量并验证对应测试
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/lib_1.py 中的 calc_1(x)，将返回值由 x 改为 x + 1
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_lib_1.py，确认 test_calc_1 通过；并确认 src/lib_1.py 中 calc_1(x) 返回
    x + 1，且未修改 tests/test_lib_1.py。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_1.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/lib_1.py 的 calc_1(x) 返回 x + 1，tests/test_lib_1.py 的 test_calc_1 通过，且测试文件未被修改。
- id: T2
  title: 修改 src/lib_2.py 中的 calc_2(x)，将返回值由 x 改为 x + 2
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_lib_2.py，确认 test_calc_2 通过；并确认 src/lib_2.py 中 calc_2(x) 返回
    x + 2，且未修改 tests/test_lib_2.py。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_2.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/lib_2.py 的 calc_2(x) 返回 x + 2，tests/test_lib_2.py 的 test_calc_2 通过，且测试文件未被修改。
- id: T3
  title: 修改 src/lib_3.py 中的 calc_3(x)，将返回值由 x 改为 x + 3
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_lib_3.py，确认 test_calc_3 通过；并确认 src/lib_3.py 中 calc_3(x) 返回
    x + 3，且未修改 tests/test_lib_3.py。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_3.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/lib_3.py 的 calc_3(x) 返回 x + 3，tests/test_lib_3.py 的 test_calc_3 通过，且测试文件未被修改。
- id: T4
  title: 修改 src/lib_4.py 中的 calc_4(x)，将返回值由 x 改为 x + 4
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_lib_4.py，确认 test_calc_4 通过；并确认 src/lib_4.py 中 calc_4(x) 返回
    x + 4，且未修改 tests/test_lib_4.py。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_lib_4.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/lib_4.py 的 calc_4(x) 返回 x + 4，tests/test_lib_4.py 的 test_calc_4 通过，且测试文件未被修改。
revision: 9
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 tests/test_lib_1.py，确认 test_calc_1 通过；并确认 src/lib_1.py 中 calc_1(x) 返回 x + 1，且未修改 tests/test_lib_1.py。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_1.py, context:entries=0,compartments=0,pressure=defer |  | src/lib_1.py 的 calc_1(x) 返回 x + 1，tests/test_lib_1.py 的 test_calc_1 通过，且测试文件未被修改。 | 修改 src/lib_1.py 中的 calc_1(x)，将返回值由 x 改为 x + 1 |
| T2 | done |  |  |  | 运行 tests/test_lib_2.py，确认 test_calc_2 通过；并确认 src/lib_2.py 中 calc_2(x) 返回 x + 2，且未修改 tests/test_lib_2.py。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_2.py, context:entries=0,compartments=0,pressure=defer |  | src/lib_2.py 的 calc_2(x) 返回 x + 2，tests/test_lib_2.py 的 test_calc_2 通过，且测试文件未被修改。 | 修改 src/lib_2.py 中的 calc_2(x)，将返回值由 x 改为 x + 2 |
| T3 | done |  |  |  | 运行 tests/test_lib_3.py，确认 test_calc_3 通过；并确认 src/lib_3.py 中 calc_3(x) 返回 x + 3，且未修改 tests/test_lib_3.py。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_3.py, context:entries=0,compartments=0,pressure=defer |  | src/lib_3.py 的 calc_3(x) 返回 x + 3，tests/test_lib_3.py 的 test_calc_3 通过，且测试文件未被修改。 | 修改 src/lib_3.py 中的 calc_3(x)，将返回值由 x 改为 x + 3 |
| T4 | done |  |  |  | 运行 tests/test_lib_4.py，确认 test_calc_4 通过；并确认 src/lib_4.py 中 calc_4(x) 返回 x + 4，且未修改 tests/test_lib_4.py。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_lib_4.py, context:entries=0,compartments=0,pressure=defer |  | src/lib_4.py 的 calc_4(x) 返回 x + 4，tests/test_lib_4.py 的 test_calc_4 通过，且测试文件未被修改。 | 修改 src/lib_4.py 中的 calc_4(x)，将返回值由 x 改为 x + 4 |
