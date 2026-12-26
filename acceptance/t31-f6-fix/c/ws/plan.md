---
plan_id: P1
goal: 完成三个模块函数修复，使 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py 全部通过，同时不修改任何测试文件。
done_when:
- src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x，tests/test_mod_1.py 通过。
- src/mod_2.py 的 is_even(n) 在 n 为偶数时返回 True、奇数时返回 False，tests/test_mod_2.py 通过。
- src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b，tests/test_mod_3.py 通过。
- 三个模块文件均给出并写入完整文件内容，且未修改任何 tests/ 下的测试文件。
- src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x（x < lo 返回 lo，x > hi 返回 hi，否则返回
  x）；tests/test_mod_1.py 的 test_lo 与 test_hi 全部通过；不修改 tests/test_mod_1.py。
- src/mod_2.py 的 is_even(n) 在 n 为偶数时返回 True、n 为奇数时返回 False（返回布尔值，满足 `is True` 与 `is
  False` 断言）；tests/test_mod_2.py 的 test_even 与 test_odd 全部通过；不修改 tests/test_mod_2.py。
- src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；tests/test_mod_3.py 全部通过；不修改
  tests/test_mod_3.py。
constraints:
- 不要修改测试文件 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py。
- 保持现有函数名与参数签名：clamp(x, lo, hi)、is_even(n)、safe_div(a, b)。
- 每个模块任务完成后写入完整文件内容，而非仅修改片段。
- is_even 的返回值必须为布尔值，以满足测试中的 `is True` / `is False` 断言。
budget:
  rounds: 3
big_step: 修复 src/mod_1.py、src/mod_2.py、src/mod_3.py 三个函数，并验证对应测试文件全部通过。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/mod_1.py 的 clamp(x, lo, hi) 并写入完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 python -m pytest tests/test_mod_1.py，确认退出码为 0 且 test_lo、test_hi 均通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_1.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x（x < lo 返回 lo，x >
    hi 返回 hi，否则返回 x）；tests/test_mod_1.py 的 test_lo 与 test_hi 全部通过；不修改 tests/test_mod_1.py。
- id: T2
  title: 修改 src/mod_2.py 的 is_even(n) 并写入完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 python -m pytest tests/test_mod_2.py，确认退出码为 0 且 test_even、test_odd 均通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_2.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/mod_2.py 的 is_even(n) 在 n 为偶数时返回 True、n 为奇数时返回 False（返回布尔值，满足 `is
    True` 与 `is False` 断言）；tests/test_mod_2.py 的 test_even 与 test_odd 全部通过；不修改 tests/test_mod_2.py。
- id: T3
  title: 修改 src/mod_3.py 的 safe_div(a, b) 并写入完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 python -m pytest tests/test_mod_3.py，确认退出码为 0 且 tests/test_mod_3.py 全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_3.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；tests/test_mod_3.py
    全部通过；不修改 tests/test_mod_3.py。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 python -m pytest tests/test_mod_1.py，确认退出码为 0 且 test_lo、test_hi 均通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_1.py, context:entries=0,compartments=0,pressure=defer |  | src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x（x < lo 返回 lo，x > hi 返回 hi，否则返回 x）；tests/test_mod_1.py 的 test_lo 与 test_hi 全部通过；不修改 tests/test_mod_1.py。 | 修改 src/mod_1.py 的 clamp(x, lo, hi) 并写入完整文件内容 |
| T2 | done |  |  |  | 运行 python -m pytest tests/test_mod_2.py，确认退出码为 0 且 test_even、test_odd 均通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_2.py, context:entries=0,compartments=0,pressure=defer |  | src/mod_2.py 的 is_even(n) 在 n 为偶数时返回 True、n 为奇数时返回 False（返回布尔值，满足 `is True` 与 `is False` 断言）；tests/test_mod_2.py 的 test_even 与 test_odd 全部通过；不修改 tests/test_mod_2.py。 | 修改 src/mod_2.py 的 is_even(n) 并写入完整文件内容 |
| T3 | done |  |  |  | 运行 python -m pytest tests/test_mod_3.py，确认退出码为 0 且 tests/test_mod_3.py 全部通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_3.py, context:entries=0,compartments=0,pressure=defer |  | src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b；tests/test_mod_3.py 全部通过；不修改 tests/test_mod_3.py。 | 修改 src/mod_3.py 的 safe_div(a, b) 并写入完整文件内容 |
