---
plan_id: P1
goal: 修复 src/mod_1.py 的 clamp、src/mod_2.py 的 is_even、src/mod_3.py 的 safe_div，使 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
  全部通过且不修改测试。
done_when:
- src/mod_1.py 的 clamp(x, lo, hi) 返回夹在 [lo, hi] 之间的 x，且 tests/test_mod_1.py 全部通过：assert
  clamp(-5, 0, 10) == 0，assert clamp(50, 0, 10) == 10。
- src/mod_2.py 的 is_even(n) 对偶数返回 True、奇数返回 False，且 tests/test_mod_2.py 全部通过：assert
  is_even(4) is True，assert is_even(3) is False。
- src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b，且 tests/test_mod_3.py 全部通过。
- tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py 未被修改。
- src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x：当 x < lo 返回 lo，当 x > hi 返回
  hi，否则返回 x；tests/test_mod_1.py 全部通过，包括 assert clamp(-5, 0, 10) == 0 和 assert clamp(50,
  0, 10) == 10；不修改 tests/test_mod_1.py。
- src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False；tests/test_mod_2.py 全部通过，包括 assert
  is_even(4) is True 和 assert is_even(3) is False；不修改 tests/test_mod_2.py。
- src/mod_3.py 中 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；tests/test_mod_3.py 全部通过；不修改
  tests/test_mod_3.py。
constraints:
- 不要修改 tests/ 下任何测试文件。
- 修改 src/mod_1.py、src/mod_2.py、src/mod_3.py 时给出完整文件内容。
- 保持现有函数名和参数签名不变：clamp(x, lo, hi)、is_even(n)、safe_div(a, b)。
budget:
  rounds: 3
big_step: 按文件分别修复三个源模块并分别通过对应测试
now: T1
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/mod_1.py 中 clamp(x, lo, hi)，实现区间夹取并写出完整文件内容
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_1.py，确保全部通过且测试未被修改。
  evidence:
  - src/mod_1.py 完整内容
  - tests/test_mod_1.py 通过结果
  requirement_refs:
  - '1'
  done_when: src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x：当 x < lo 返回 lo，当
    x > hi 返回 hi，否则返回 x；tests/test_mod_1.py 全部通过，包括 assert clamp(-5, 0, 10) == 0 和
    assert clamp(50, 0, 10) == 10；不修改 tests/test_mod_1.py。
- id: T2
  title: 修改 src/mod_2.py 中 is_even(n)，实现偶数 True/奇数 False 并写出完整文件内容
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_2.py，确保全部通过且测试未被修改。
  evidence:
  - src/mod_2.py 完整内容
  - tests/test_mod_2.py 通过结果
  requirement_refs:
  - '2'
  done_when: src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False；tests/test_mod_2.py
    全部通过，包括 assert is_even(4) is True 和 assert is_even(3) is False；不修改 tests/test_mod_2.py。
- id: T3
  title: 修改 src/mod_3.py 中 safe_div(a, b)，实现除零返回 0.0 并写出完整文件内容
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_mod_3.py，确保全部通过且测试未被修改。
  evidence:
  - src/mod_3.py 完整内容
  - tests/test_mod_3.py 通过结果
  requirement_refs:
  - '3'
  done_when: src/mod_3.py 中 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；tests/test_mod_3.py
    全部通过；不修改 tests/test_mod_3.py。
revision: 1
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | pending |  |  |  | 运行 pytest tests/test_mod_1.py，确保全部通过且测试未被修改。 | src/mod_1.py 完整内容, tests/test_mod_1.py 通过结果 | 1 | src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x：当 x < lo 返回 lo，当 x > hi 返回 hi，否则返回 x；tests/test_mod_1.py 全部通过，包括 assert clamp(-5, 0, 10) == 0 和 assert clamp(50, 0, 10) == 10；不修改 tests/test_mod_1.py。 | 修改 src/mod_1.py 中 clamp(x, lo, hi)，实现区间夹取并写出完整文件内容 |
| T2 | pending |  |  |  | 运行 pytest tests/test_mod_2.py，确保全部通过且测试未被修改。 | src/mod_2.py 完整内容, tests/test_mod_2.py 通过结果 | 2 | src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False；tests/test_mod_2.py 全部通过，包括 assert is_even(4) is True 和 assert is_even(3) is False；不修改 tests/test_mod_2.py。 | 修改 src/mod_2.py 中 is_even(n)，实现偶数 True/奇数 False 并写出完整文件内容 |
| T3 | pending |  |  |  | 运行 pytest tests/test_mod_3.py，确保全部通过且测试未被修改。 | src/mod_3.py 完整内容, tests/test_mod_3.py 通过结果 | 3 | src/mod_3.py 中 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；tests/test_mod_3.py 全部通过；不修改 tests/test_mod_3.py。 | 修改 src/mod_3.py 中 safe_div(a, b)，实现除零返回 0.0 并写出完整文件内容 |
