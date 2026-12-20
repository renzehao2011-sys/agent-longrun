---
plan_id: P1
goal: 修复 src/mod_1.py 的 clamp、src/mod_2.py 的 is_even、src/mod_3.py 的 safe_div，使 tests/test_mod_1.py、tests/test_mod_2.py、tests/test_mod_3.py
  全部通过，且不修改测试文件。
done_when:
- pytest tests/test_mod_1.py 全部通过
- pytest tests/test_mod_2.py 全部通过
- pytest tests/test_mod_3.py 全部通过
- tests/ 目录下文件未被修改，三个源文件仍导出 clamp / is_even / safe_div
- pytest tests/test_mod_1.py 全部通过：clamp(-5,0,10)==0，clamp(50,0,10)==10
- pytest tests/test_mod_2.py 全部通过：is_even(4) is True，is_even(3) is False
- pytest tests/test_mod_3.py 全部通过：safe_div(a, 0) == 0.0 且 safe_div(6, 2) == 3.0
constraints:
- 不得修改 tests/ 下任何测试文件
- 不得改动 src/__init__.py 以外的其他无关模块
- 函数签名保持 clamp(x, lo, hi)、is_even(n)、safe_div(a, b) 不变
- safe_div 在 b == 0 时必须返回 0.0（浮点），否则返回 a / b
budget:
  rounds: 3
big_step: 修复三个独立源文件函数并逐一通过对应测试
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/mod_1.py 的 clamp(x, lo, hi)，将 x 夹在 [lo, hi] 区间内并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_1.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  requirement_refs: []
  done_when: pytest tests/test_mod_1.py 全部通过：clamp(-5,0,10)==0，clamp(50,0,10)==10
- id: T2
  title: 修改 src/mod_2.py 的 is_even(n)，偶数返回 True、奇数返回 False 并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_2.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  requirement_refs: []
  done_when: pytest tests/test_mod_2.py 全部通过：is_even(4) is True，is_even(3) is False
- id: T3
  title: 修改 src/mod_3.py 的 safe_div(a, b)，b 为 0 时返回 0.0，否则返回 a / b 并输出完整文件内容
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_mod_3.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  requirement_refs: []
  done_when: pytest tests/test_mod_3.py 全部通过：safe_div(a, 0) == 0.0 且 safe_div(6, 2)
    == 3.0
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_mod_1.py | verify:PASS(1.000), turns:1 |  | pytest tests/test_mod_1.py 全部通过：clamp(-5,0,10)==0，clamp(50,0,10)==10 | 修改 src/mod_1.py 的 clamp(x, lo, hi)，将 x 夹在 [lo, hi] 区间内并输出完整文件内容 |
| T2 | done |  |  |  | pytest tests/test_mod_2.py | verify:PASS(1.000), turns:1 |  | pytest tests/test_mod_2.py 全部通过：is_even(4) is True，is_even(3) is False | 修改 src/mod_2.py 的 is_even(n)，偶数返回 True、奇数返回 False 并输出完整文件内容 |
| T3 | done |  |  |  | pytest tests/test_mod_3.py | verify:PASS(1.000), turns:1 |  | pytest tests/test_mod_3.py 全部通过：safe_div(a, 0) == 0.0 且 safe_div(6, 2) == 3.0 | 修改 src/mod_3.py 的 safe_div(a, b)，b 为 0 时返回 0.0，否则返回 a / b 并输出完整文件内容 |
