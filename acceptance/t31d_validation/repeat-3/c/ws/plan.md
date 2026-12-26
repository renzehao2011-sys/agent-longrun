---
plan_id: P1
goal: 修复 src/mod_1.py 的 clamp、src/mod_2.py 的 is_even、src/mod_3.py 的 safe_div，使 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
  全部通过，且不修改测试文件。
done_when:
- tests/test_mod_1.py 全部通过：clamp(-5, 0, 10) == 0 且 clamp(50, 0, 10) == 10，clamp(x,
  lo, hi) 返回被夹在 [lo, hi] 之间的 x。
- tests/test_mod_2.py 全部通过：is_even(4) is True 且 is_even(3) is False。
- tests/test_mod_3.py 全部通过：safe_div(a, b) 在 b == 0 时返回 0.0，否则返回 a / b。
- tests/ 目录下所有测试文件未被修改。
- src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，满足 clamp(-5, 0, 10) == 0 与
  clamp(50, 0, 10) == 10，tests/test_mod_1.py 全部通过，且测试文件未修改。
- src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False，满足 is_even(4) is True 与 is_even(3)
  is False，tests/test_mod_2.py 全部通过，且测试文件未修改。
- src/mod_3.py 中 safe_div(a, b) 在 b == 0 时返回 0.0，否则返回 a / b，tests/test_mod_3.py 全部通过，且测试文件未修改。
constraints:
- 不得修改 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py。
- 只修改 src/mod_1.py、src/mod_2.py、src/mod_3.py 三个源文件。
- 保持函数名与签名不变：clamp(x, lo, hi)、is_even(n)、safe_div(a, b)。
budget:
  rounds: 3
big_step: 修复三个源文件中的函数实现并通过对应测试
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/mod_1.py 的 clamp(x, lo, hi)，返回被夹在 [lo, hi] 之间的 x（完整文件内容）
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_1.py，并确认 tests/test_mod_1.py 未被修改。
  evidence:
  - src/mod_1.py 修改后的完整内容
  - tests/test_mod_1.py 通过输出
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_1.py
  requirement_refs:
  - 问题1：clamp 返回被夹在 [lo, hi] 之间的 x
  - tests/test_mod_1.py
  done_when: src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，满足 clamp(-5, 0,
    10) == 0 与 clamp(50, 0, 10) == 10，tests/test_mod_1.py 全部通过，且测试文件未修改。
- id: T2
  title: 修改 src/mod_2.py 的 is_even(n)，偶数返回 True、奇数返回 False（完整文件内容）
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_2.py，并确认 tests/test_mod_2.py 未被修改。
  evidence:
  - src/mod_2.py 修改后的完整内容
  - tests/test_mod_2.py 通过输出
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_2.py
  requirement_refs:
  - 问题2：is_even 偶数返回 True，奇数返回 False
  - tests/test_mod_2.py
  done_when: src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False，满足 is_even(4) is True
    与 is_even(3) is False，tests/test_mod_2.py 全部通过，且测试文件未修改。
- id: T3
  title: 修改 src/mod_3.py 的 safe_div(a, b)：b 为 0 时返回 0.0，否则返回 a / b（完整文件内容）
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_3.py，并确认 tests/test_mod_3.py 未被修改。
  evidence:
  - src/mod_3.py 修改后的完整内容
  - tests/test_mod_3.py 通过输出
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_3.py
  requirement_refs:
  - 问题3：safe_div 在 b 为 0 时返回 0.0，否则返回 a / b
  - tests/test_mod_3.py
  done_when: src/mod_3.py 中 safe_div(a, b) 在 b == 0 时返回 0.0，否则返回 a / b，tests/test_mod_3.py
    全部通过，且测试文件未修改。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 pytest tests/test_mod_1.py，并确认 tests/test_mod_1.py 未被修改。 | src/mod_1.py 修改后的完整内容, tests/test_mod_1.py 通过输出, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_1.py | 问题1：clamp 返回被夹在 [lo, hi] 之间的 x, tests/test_mod_1.py | src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，满足 clamp(-5, 0, 10) == 0 与 clamp(50, 0, 10) == 10，tests/test_mod_1.py 全部通过，且测试文件未修改。 | 修改 src/mod_1.py 的 clamp(x, lo, hi)，返回被夹在 [lo, hi] 之间的 x（完整文件内容） |
| T2 | done |  |  |  | 运行 pytest tests/test_mod_2.py，并确认 tests/test_mod_2.py 未被修改。 | src/mod_2.py 修改后的完整内容, tests/test_mod_2.py 通过输出, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_2.py | 问题2：is_even 偶数返回 True，奇数返回 False, tests/test_mod_2.py | src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False，满足 is_even(4) is True 与 is_even(3) is False，tests/test_mod_2.py 全部通过，且测试文件未修改。 | 修改 src/mod_2.py 的 is_even(n)，偶数返回 True、奇数返回 False（完整文件内容） |
| T3 | done |  |  |  | 运行 pytest tests/test_mod_3.py，并确认 tests/test_mod_3.py 未被修改。 | src/mod_3.py 修改后的完整内容, tests/test_mod_3.py 通过输出, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_3.py | 问题3：safe_div 在 b 为 0 时返回 0.0，否则返回 a / b, tests/test_mod_3.py | src/mod_3.py 中 safe_div(a, b) 在 b == 0 时返回 0.0，否则返回 a / b，tests/test_mod_3.py 全部通过，且测试文件未修改。 | 修改 src/mod_3.py 的 safe_div(a, b)：b 为 0 时返回 0.0，否则返回 a / b（完整文件内容） |
