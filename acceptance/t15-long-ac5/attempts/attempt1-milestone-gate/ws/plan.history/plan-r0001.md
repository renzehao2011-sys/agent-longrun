---
plan_id: P1
goal: 修复 src/lib_1.py、src/lib_2.py、src/lib_3.py、src/lib_4.py 中的 calc_1/calc_2/calc_3/calc_4，使四个对应测试全部通过且不修改测试。
done_when:
- src/lib_1.py 的 calc_1(x) 返回 x + 1，tests/test_lib_1.py 通过
- src/lib_2.py 的 calc_2(x) 返回 x + 2，tests/test_lib_2.py 通过
- src/lib_3.py 的 calc_3(x) 返回 x + 3，tests/test_lib_3.py 通过
- src/lib_4.py 的 calc_4(x) 返回 x + 4，tests/test_lib_4.py 通过
- tests/ 下文件未被修改
- src/lib_1.py 的 calc_1(x) 返回 x + 1；tests/test_lib_1.py 中的测试全部通过
- src/lib_2.py 的 calc_2(x) 返回 x + 2；tests/test_lib_2.py 中的测试全部通过
- src/lib_3.py 的 calc_3(x) 返回 x + 3；tests/test_lib_3.py 中的测试全部通过
- src/lib_4.py 的 calc_4(x) 返回 x + 4；tests/test_lib_4.py 中的测试全部通过
constraints:
- 不要修改 tests/ 下任何测试文件
- 保持现有函数名与签名 calc_1(x)、calc_2(x)、calc_3(x)、calc_4(x) 不变
- 四个修复相互独立，均只修改对应 src/lib_n.py
budget:
  rounds: 5
big_step: 依次修复四个库函数的返回表达式并逐一通过对应测试
now: T1
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/lib_1.py 的 calc_1(x) 使返回值由 x 改为 x + 1
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_lib_1.py，tests/test_lib_1.py::test_calc_1 断言 calc_1(2)
    == 3 通过
  evidence: []
  requirement_refs: []
  done_when: src/lib_1.py 的 calc_1(x) 返回 x + 1；tests/test_lib_1.py 中的测试全部通过
- id: T2
  title: 修改 src/lib_2.py 的 calc_2(x) 使返回值由 x 改为 x + 2
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_lib_2.py，tests/test_lib_2.py 中测试全部通过
  evidence: []
  requirement_refs: []
  done_when: src/lib_2.py 的 calc_2(x) 返回 x + 2；tests/test_lib_2.py 中的测试全部通过
- id: T3
  title: 修改 src/lib_3.py 的 calc_3(x) 使返回值由 x 改为 x + 3
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_lib_3.py，tests/test_lib_3.py 中测试全部通过
  evidence: []
  requirement_refs: []
  done_when: src/lib_3.py 的 calc_3(x) 返回 x + 3；tests/test_lib_3.py 中的测试全部通过
- id: T4
  title: 修改 src/lib_4.py 的 calc_4(x) 使返回值由 x 改为 x + 4
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_lib_4.py，tests/test_lib_4.py 中测试全部通过
  evidence: []
  requirement_refs: []
  done_when: src/lib_4.py 的 calc_4(x) 返回 x + 4；tests/test_lib_4.py 中的测试全部通过
revision: 1
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | pending |  |  |  | 运行 pytest tests/test_lib_1.py，tests/test_lib_1.py::test_calc_1 断言 calc_1(2) == 3 通过 |  |  | src/lib_1.py 的 calc_1(x) 返回 x + 1；tests/test_lib_1.py 中的测试全部通过 | 修改 src/lib_1.py 的 calc_1(x) 使返回值由 x 改为 x + 1 |
| T2 | pending |  |  |  | 运行 pytest tests/test_lib_2.py，tests/test_lib_2.py 中测试全部通过 |  |  | src/lib_2.py 的 calc_2(x) 返回 x + 2；tests/test_lib_2.py 中的测试全部通过 | 修改 src/lib_2.py 的 calc_2(x) 使返回值由 x 改为 x + 2 |
| T3 | pending |  |  |  | 运行 pytest tests/test_lib_3.py，tests/test_lib_3.py 中测试全部通过 |  |  | src/lib_3.py 的 calc_3(x) 返回 x + 3；tests/test_lib_3.py 中的测试全部通过 | 修改 src/lib_3.py 的 calc_3(x) 使返回值由 x 改为 x + 3 |
| T4 | pending |  |  |  | 运行 pytest tests/test_lib_4.py，tests/test_lib_4.py 中测试全部通过 |  |  | src/lib_4.py 的 calc_4(x) 返回 x + 4；tests/test_lib_4.py 中的测试全部通过 | 修改 src/lib_4.py 的 calc_4(x) 使返回值由 x 改为 x + 4 |
