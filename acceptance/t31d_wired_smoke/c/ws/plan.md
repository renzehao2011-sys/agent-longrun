---
plan_id: P1
goal: 修复 src/mod_1.py、src/mod_2.py、src/mod_3.py 中三个函数，使 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
  全部通过，且不修改任何测试文件。
done_when:
- src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，tests/test_mod_1.py 全部通过
- src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False，tests/test_mod_2.py 全部通过
- src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0、否则返回 a / b，tests/test_mod_3.py 全部通过
- 三个源文件均提供完整文件内容，且测试文件未被修改
- src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，tests/test_mod_1.py 全部通过，且提供
  src/mod_1.py 完整文件内容。
- src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False，tests/test_mod_2.py 全部通过，且提供 src/mod_2.py
  完整文件内容。
- src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0、否则返回 a / b，tests/test_mod_3.py 全部通过，且提供
  src/mod_3.py 完整文件内容。
constraints:
- 只修改 src/mod_1.py、src/mod_2.py、src/mod_3.py
- 不得修改 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
- 保持现有函数名和参数签名不变
- 每个源文件输出完整可导入的 Python 文件内容
budget:
  rounds: 3
big_step: 修复三个模块函数并通过对应测试
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修复 src/mod_1.py 中的 clamp(x, lo, hi) 并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_1.py，确认 tests/test_mod_1.py 全部通过；同时确认 clamp(-5,
    0, 10) == 0 且 clamp(50, 0, 10) == 10。
  evidence:
  - src/mod_1.py 完整文件内容
  - tests/test_mod_1.py 通过结果
  - tests/test_mod_1.py 未修改
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_1.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，tests/test_mod_1.py
    全部通过，且提供 src/mod_1.py 完整文件内容。
- id: T2
  title: 修复 src/mod_2.py 中的 is_even(n) 并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_2.py，确认 tests/test_mod_2.py 全部通过；同时确认 is_even(4)
    is True 且 is_even(3) is False。
  evidence:
  - src/mod_2.py 完整文件内容
  - tests/test_mod_2.py 通过结果
  - tests/test_mod_2.py 未修改
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_2.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False，tests/test_mod_2.py
    全部通过，且提供 src/mod_2.py 完整文件内容。
- id: T3
  title: 修复 src/mod_3.py 中的 safe_div(a, b) 并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_3.py，确认 tests/test_mod_3.py 全部通过；同时确认 safe_div(a,
    0) 返回 0.0，b 非 0 时返回 a / b。
  evidence:
  - src/mod_3.py 完整文件内容
  - tests/test_mod_3.py 通过结果
  - tests/test_mod_3.py 未修改
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_3.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0、否则返回 a / b，tests/test_mod_3.py
    全部通过，且提供 src/mod_3.py 完整文件内容。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 pytest tests/test_mod_1.py，确认 tests/test_mod_1.py 全部通过；同时确认 clamp(-5, 0, 10) == 0 且 clamp(50, 0, 10) == 10。 | src/mod_1.py 完整文件内容, tests/test_mod_1.py 通过结果, tests/test_mod_1.py 未修改, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_1.py, context:entries=0,compartments=0,pressure=defer |  | src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，tests/test_mod_1.py 全部通过，且提供 src/mod_1.py 完整文件内容。 | 修复 src/mod_1.py 中的 clamp(x, lo, hi) 并输出完整文件内容 |
| T2 | done |  |  |  | 运行 pytest tests/test_mod_2.py，确认 tests/test_mod_2.py 全部通过；同时确认 is_even(4) is True 且 is_even(3) is False。 | src/mod_2.py 完整文件内容, tests/test_mod_2.py 通过结果, tests/test_mod_2.py 未修改, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_2.py, context:entries=0,compartments=0,pressure=defer |  | src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False，tests/test_mod_2.py 全部通过，且提供 src/mod_2.py 完整文件内容。 | 修复 src/mod_2.py 中的 is_even(n) 并输出完整文件内容 |
| T3 | done |  |  |  | 运行 pytest tests/test_mod_3.py，确认 tests/test_mod_3.py 全部通过；同时确认 safe_div(a, 0) 返回 0.0，b 非 0 时返回 a / b。 | src/mod_3.py 完整文件内容, tests/test_mod_3.py 通过结果, tests/test_mod_3.py 未修改, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_3.py, context:entries=0,compartments=0,pressure=defer |  | src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0、否则返回 a / b，tests/test_mod_3.py 全部通过，且提供 src/mod_3.py 完整文件内容。 | 修复 src/mod_3.py 中的 safe_div(a, b) 并输出完整文件内容 |
