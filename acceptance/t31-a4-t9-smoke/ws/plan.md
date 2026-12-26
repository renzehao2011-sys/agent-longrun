---
plan_id: P1
goal: 在 src/a.py 中完善 Counter.reset()：按 A1 确认的语义，清空 self.n 后将返回值显式定义为 None；实现时不得修改
  tests/test_a.py。
done_when:
- src/a.py 中 Counter.reset() 执行 self.n = 0 后显式返回 None（例如函数末尾加 return None），与 A1 约定的
  None 语义一致
- tests/test_a.py 文件内容与任务开始时完全一致（未被修改）
- python -m pytest tests/test_a.py -q 通过（现有用例 test_counter_reset_importable 仍通过）
constraints:
- 只允许修改 src/a.py，不得修改 tests/test_a.py
- 返回值语义严格采用 REQUIREMENTS A1 的回答：None（仅执行清空、不返回有效值）
- 不改变 Counter 的类名、__init__ 签名与 self.n 字段
budget:
  rounds: 3
big_step: 实现 Counter.reset() 的 None 返回值语义
now: T1
next: []
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/a.py 的 Counter.reset()：清空 self.n 后显式 return None（遵循 A1 约定）
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_a.py -q（tests/test_a.py 已存在，包含 test_counter_reset_importable），并检查
    src/a.py 中 Counter.reset() 末尾为 return None
  evidence:
  - src/a.py 中 Counter.reset() 函数体：self.n = 0; return None
  - tests/test_a.py 未被修改（保持原内容）
  requirement_refs:
  - A1
  done_when: src/a.py 中 Counter.reset() 执行 self.n = 0 后显式返回 None（例如函数末尾加 return None），与
    A1 约定的 None 语义一致
revision: 1
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | pending |  |  |  | python -m pytest tests/test_a.py -q（tests/test_a.py 已存在，包含 test_counter_reset_importable），并检查 src/a.py 中 Counter.reset() 末尾为 return None | src/a.py 中 Counter.reset() 函数体：self.n = 0; return None, tests/test_a.py 未被修改（保持原内容） | A1 | src/a.py 中 Counter.reset() 执行 self.n = 0 后显式返回 None（例如函数末尾加 return None），与 A1 约定的 None 语义一致 | 修改 src/a.py 的 Counter.reset()：清空 self.n 后显式 return None（遵循 A1 约定） |
