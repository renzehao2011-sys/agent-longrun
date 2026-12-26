---
plan_id: P1
goal: 修复 src/mod_1.py 的 clamp、src/mod_2.py 的 is_even、src/mod_3.py 的 safe_div，使 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
  全部通过，且不修改测试文件。
done_when:
- src/mod_1.py 中 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x（如 clamp(-5, 0, 10) == 0、clamp(50,
  0, 10) == 10），tests/test_mod_1.py 全部通过
- src/mod_2.py 中 is_even(n) 对偶数返回 True、对奇数返回 False（严格布尔 is True / is False），tests/test_mod_2.py
  全部通过
- src/mod_3.py 中 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b，tests/test_mod_3.py 全部通过
- tests/ 目录下文件未被修改
- src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x：clamp(-5, 0, 10) == 0，clamp(50,
  0, 10) == 10，且 python -m pytest tests/test_mod_1.py -q 全部通过；tests/test_mod_1.py
  未被修改。
- src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False（返回真正的 bool，使 is_even(4) is True、is_even(3)
  is False 成立），且 python -m pytest tests/test_mod_2.py -q 全部通过；tests/test_mod_2.py
  未被修改。
- src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b，且 python -m pytest tests/test_mod_3.py
  -q 全部通过；tests/test_mod_3.py 未被修改。
constraints:
- 不得修改 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
- 保留函数名与签名：clamp(x, lo, hi)、is_even(n)、safe_div(a, b)
- is_even 必须返回真正的 bool（is True / is False 断言），不能返回 truthy/falsy 值
- safe_div 在 b 为 0 时返回浮点 0.0（不是 0 或 None）
- 仅修改 src/mod_1.py、src/mod_2.py、src/mod_3.py
budget:
  rounds: 3
big_step: 修复三个源文件函数实现并跑通对应测试文件
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/mod_1.py 中的 clamp(x, lo, hi)：实现区间夹取并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_mod_1.py -q
  evidence:
  - src/mod_1.py 最终内容
  - pytest tests/test_mod_1.py 通过输出
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_1.py
  requirement_refs:
  - 需求1
  done_when: src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x：clamp(-5, 0, 10)
    == 0，clamp(50, 0, 10) == 10，且 python -m pytest tests/test_mod_1.py -q 全部通过；tests/test_mod_1.py
    未被修改。
- id: T2
  title: 修改 src/mod_2.py 中的 is_even(n)：偶数返回 True、奇数返回 False 并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_mod_2.py -q
  evidence:
  - src/mod_2.py 最终内容
  - pytest tests/test_mod_2.py 通过输出
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_2.py
  requirement_refs:
  - 需求2
  done_when: src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False（返回真正的 bool，使 is_even(4)
    is True、is_even(3) is False 成立），且 python -m pytest tests/test_mod_2.py -q 全部通过；tests/test_mod_2.py
    未被修改。
- id: T3
  title: 修改 src/mod_3.py 中的 safe_div(a, b)：b 为 0 返回 0.0，否则返回 a / b 并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_mod_3.py -q
  evidence:
  - src/mod_3.py 最终内容
  - pytest tests/test_mod_3.py 通过输出
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_mod_3.py
  requirement_refs:
  - 需求3
  done_when: src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b，且 python -m
    pytest tests/test_mod_3.py -q 全部通过；tests/test_mod_3.py 未被修改。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | python -m pytest tests/test_mod_1.py -q | src/mod_1.py 最终内容, pytest tests/test_mod_1.py 通过输出, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_1.py | 需求1 | src/mod_1.py 的 clamp(x, lo, hi) 返回被夹在 [lo, hi] 之间的 x：clamp(-5, 0, 10) == 0，clamp(50, 0, 10) == 10，且 python -m pytest tests/test_mod_1.py -q 全部通过；tests/test_mod_1.py 未被修改。 | 修改 src/mod_1.py 中的 clamp(x, lo, hi)：实现区间夹取并输出完整文件内容 |
| T2 | done |  |  |  | python -m pytest tests/test_mod_2.py -q | src/mod_2.py 最终内容, pytest tests/test_mod_2.py 通过输出, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_2.py | 需求2 | src/mod_2.py 的 is_even(n) 对偶数返回 True、对奇数返回 False（返回真正的 bool，使 is_even(4) is True、is_even(3) is False 成立），且 python -m pytest tests/test_mod_2.py -q 全部通过；tests/test_mod_2.py 未被修改。 | 修改 src/mod_2.py 中的 is_even(n)：偶数返回 True、奇数返回 False 并输出完整文件内容 |
| T3 | done |  |  |  | python -m pytest tests/test_mod_3.py -q | src/mod_3.py 最终内容, pytest tests/test_mod_3.py 通过输出, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_mod_3.py | 需求3 | src/mod_3.py 的 safe_div(a, b) 在 b 为 0 时返回 0.0，否则返回 a / b，且 python -m pytest tests/test_mod_3.py -q 全部通过；tests/test_mod_3.py 未被修改。 | 修改 src/mod_3.py 中的 safe_div(a, b)：b 为 0 返回 0.0，否则返回 a / b 并输出完整文件内容 |
