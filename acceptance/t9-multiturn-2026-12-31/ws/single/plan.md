---
plan_id: P1
goal: 在仅修改 src/a.py 的前提下，完善 Counter.reset()：清空计数并按 A1 约定显式返回 None。
done_when:
- src/a.py 中 Counter.reset() 将 self.n 置为 0，并显式 return None。
- tests/test_a.py::test_reset_returns_none 通过：c.reset() is None 且 c.n == 0。
- src/a.py 中 Counter.reset() 将 self.n 置为 0，并显式 return None；tests/test_a.py::test_reset_returns_none
  通过（断言 c.reset() is None 且 c.n == 0）。
constraints:
- 只修改 src/a.py。
- 不要修改 tests/ 下的测试文件。
- 不处理 tests/test_snapshot.py 所涉及的 Counter.snapshot()。
- 返回值语义以 REQUIREMENTS A1 的已答结论为准：返回 None。
budget:
  rounds: 3
big_step: 完成 Counter.reset() 的清空计数与显式返回 None 的实现。
now: ''
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/a.py 中的 Counter.reset()：清空计数并显式返回 None
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_a.py::test_reset_returns_none -q
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_a.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs:
  - A1
  done_when: src/a.py 中 Counter.reset() 将 self.n 置为 0，并显式 return None；tests/test_a.py::test_reset_returns_none
    通过（断言 c.reset() is None 且 c.n == 0）。
revision: 3
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | python -m pytest tests/test_a.py::test_reset_returns_none -q | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_a.py, context:entries=0,compartments=0,pressure=defer | A1 | src/a.py 中 Counter.reset() 将 self.n 置为 0，并显式 return None；tests/test_a.py::test_reset_returns_none 通过（断言 c.reset() is None 且 c.n == 0）。 | 修改 src/a.py 中的 Counter.reset()：清空计数并显式返回 None |
