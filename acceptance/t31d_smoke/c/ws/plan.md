---
plan_id: P1
goal: 修复 src/mod_1.py 的 clamp、src/mod_2.py 的 is_even、src/mod_3.py 的 safe_div，使 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
  全部通过，且不修改测试文件。
done_when:
- src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，tests/test_mod_1.py 全部通过。
- src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False，tests/test_mod_2.py 全部通过。
- src/mod_3.py 中 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b，tests/test_mod_3.py 全部通过。
- tests/ 下测试文件内容未被修改。
- 三个源文件均保留原函数名、参数签名和模块路径，并可被测试正常导入。
- src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x；给出完整文件内容；tests/test_mod_1.py
  全部通过，且不修改测试文件。
- src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False；给出完整文件内容；tests/test_mod_2.py 全部通过，且不修改测试文件。
- src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；给出完整文件内容；tests/test_mod_3.py
  全部通过，且不修改测试文件。
constraints:
- 不得修改 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py。
- 不得更改函数名、参数签名、模块路径或既有导出方式。
- 分别完成三个文件修复，并保持每个源文件内容完整可运行。
- 实现须满足对应测试中的精确断言，包括 is_even 返回布尔值 True/False，以及 safe_div 在 b 为 0 时返回 0.0。
budget:
  rounds: 3
big_step: 逐个修复三个源文件中的目标函数，并通过对应测试验收。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/mod_1.py 的 clamp(x, lo, hi)，使其返回被夹在 [lo, hi] 之间的 x，并给出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_1.py，确认 tests/test_mod_1.py 全部通过。
  evidence:
  - src/mod_1.py 的完整文件内容
  - pytest tests/test_mod_1.py 通过结果
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_1.py
  requirement_refs:
  - 问题1：把 src/mod_1.py 的 clamp(x, lo, hi) 修好：返回被夹在 [lo, hi] 之间的 x。给出完整文件内容。（对应 tests/test_mod_1.py）
  done_when: src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x；给出完整文件内容；tests/test_mod_1.py
    全部通过，且不修改测试文件。
- id: T2
  title: 修改 src/mod_2.py 的 is_even(n)，使其对偶数返回 True、对奇数返回 False，并给出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_2.py，确认 tests/test_mod_2.py 全部通过。
  evidence:
  - src/mod_2.py 的完整文件内容
  - pytest tests/test_mod_2.py 通过结果
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_2.py
  requirement_refs:
  - 问题2：把 src/mod_2.py 的 is_even(n) 修好：偶数返回 True，奇数返回 False。给出完整文件内容。（对应 tests/test_mod_2.py）
  done_when: src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False；给出完整文件内容；tests/test_mod_2.py
    全部通过，且不修改测试文件。
- id: T3
  title: 修改 src/mod_3.py 的 safe_div(a, b)，使其在 b 为 0 时返回 0.0、否则返回 a / b，并给出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_3.py，确认 tests/test_mod_3.py 全部通过。
  evidence:
  - src/mod_3.py 的完整文件内容
  - pytest tests/test_mod_3.py 通过结果
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_3.py
  requirement_refs:
  - 问题3：把 src/mod_3.py 的 safe_div(a, b) 修好：b 为 0 时返回 0.0，否则返回 a / b。给出完整文件内容。（对应 tests/test_mod_3.py）
  done_when: src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；给出完整文件内容；tests/test_mod_3.py
    全部通过，且不修改测试文件。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 pytest tests/test_mod_1.py，确认 tests/test_mod_1.py 全部通过。 | src/mod_1.py 的完整文件内容, pytest tests/test_mod_1.py 通过结果, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_1.py | 问题1：把 src/mod_1.py 的 clamp(x, lo, hi) 修好：返回被夹在 [lo, hi] 之间的 x。给出完整文件内容。（对应 tests/test_mod_1.py） | src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x；给出完整文件内容；tests/test_mod_1.py 全部通过，且不修改测试文件。 | 修改 src/mod_1.py 的 clamp(x, lo, hi)，使其返回被夹在 [lo, hi] 之间的 x，并给出完整文件内容 |
| T2 | done |  |  |  | 运行 pytest tests/test_mod_2.py，确认 tests/test_mod_2.py 全部通过。 | src/mod_2.py 的完整文件内容, pytest tests/test_mod_2.py 通过结果, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_2.py | 问题2：把 src/mod_2.py 的 is_even(n) 修好：偶数返回 True，奇数返回 False。给出完整文件内容。（对应 tests/test_mod_2.py） | src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False；给出完整文件内容；tests/test_mod_2.py 全部通过，且不修改测试文件。 | 修改 src/mod_2.py 的 is_even(n)，使其对偶数返回 True、对奇数返回 False，并给出完整文件内容 |
| T3 | done |  |  |  | 运行 pytest tests/test_mod_3.py，确认 tests/test_mod_3.py 全部通过。 | src/mod_3.py 的完整文件内容, pytest tests/test_mod_3.py 通过结果, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_3.py | 问题3：把 src/mod_3.py 的 safe_div(a, b) 修好：b 为 0 时返回 0.0，否则返回 a / b。给出完整文件内容。（对应 tests/test_mod_3.py） | src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；给出完整文件内容；tests/test_mod_3.py 全部通过，且不修改测试文件。 | 修改 src/mod_3.py 的 safe_div(a, b)，使其在 b 为 0 时返回 0.0、否则返回 a / b，并给出完整文件内容 |
