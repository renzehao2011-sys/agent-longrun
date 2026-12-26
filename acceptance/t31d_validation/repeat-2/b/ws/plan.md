---
plan_id: P1
goal: 修复三个计算缺陷，使 tests/test_report.py、tests/test_shapes.py、tests/test_pricing.py 全部通过，且不修改测试文件。
done_when:
- src/pricing.py 的 total_bill() 中 peak 按 (base + svc) * peak_ratio_pct // 100 计算，满足
  tests/test_pricing.py::test_peak_includes_service（units=150 时 base==9000、service==75、peak==907）与
  tests/test_pricing.py::test_total_bill_tax（tax==798、total==9075+907+798）。
- src/report.py 的 finalize() 中 net 按 gross - discount + tax 计算，返回字段 gross、discount、tax、net
  保持不变，tests/test_report.py 全部通过。
- src/shapes.py 的 total_perimeter() 返回 sum(s.perimeter() for s in shapes)，tests/test_shapes.py
  全部通过。
- pytest tests/test_pricing.py tests/test_report.py tests/test_shapes.py 全部通过，且未修改任何
  tests/ 下文件。
- src/pricing.py 的 total_bill() 中 peak 使用 (base + svc) * peak_ratio_pct // 100（或 b
  = base + svc 后 b * peak_ratio_pct // 100），返回字段 base、service、peak、subtotal、tax、total
  保持不变；tests/test_pricing.py::test_peak_includes_service 与 tests/test_pricing.py::test_total_bill_tax
  通过，pytest tests/test_pricing.py 全部通过。
- src/report.py 的 finalize() 中 net 按 gross - disc + tax 计算，返回字段 gross、discount、tax、net
  名称不变；pytest tests/test_report.py 全部通过。
- src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)，不改变
  Shape 各子类现有 perimeter() 定义；pytest tests/test_shapes.py 全部通过。
constraints:
- 不要修改 tests/ 下的任何测试文件。
- 保持现有函数签名、返回 dict 的字段名和金额整数单位不变。
- 只修复题目指出的计算逻辑，不做无关重构。
budget:
  rounds: 3
big_step: 修复 src/pricing.py、src/report.py、src/shapes.py 三处计算逻辑缺陷并跑通对应测试。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/pricing.py 的 total_bill()：尖峰附加基数改为 base + service
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_pricing.py；重点核对 tests/test_pricing.py::test_peak_includes_service
    与 tests/test_pricing.py::test_total_bill_tax。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_pricing.py
  requirement_refs:
  - src/pricing.py total_bill() docstring：尖峰附加按「基础电费 + 服务费」合并计算——服务费也要算进尖峰基数。
  - tests/test_pricing.py::test_peak_includes_service 期望 units=150 时 base==9000、service==75、peak==907。
  - tests/test_pricing.py::test_total_bill_tax 期望 tax==798、total==9075+907+798。
  done_when: src/pricing.py 的 total_bill() 中 peak 使用 (base + svc) * peak_ratio_pct
    // 100（或 b = base + svc 后 b * peak_ratio_pct // 100），返回字段 base、service、peak、subtotal、tax、total
    保持不变；tests/test_pricing.py::test_peak_includes_service 与 tests/test_pricing.py::test_total_bill_tax
    通过，pytest tests/test_pricing.py 全部通过。
- id: T2
  title: 修改 src/report.py 的 finalize()：net 改为 gross - discount + tax
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_report.py，确认 finalize() 返回的 gross、discount、tax、net
    均符合测试预期。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_report.py
  requirement_refs:
  - src/report.py finalize() docstring：净额 = 金额合计 - 优惠合计，再加税。
  - 用户任务：finalize() 返回的 net 不对，对应 tests/test_report.py。
  done_when: src/report.py 的 finalize() 中 net 按 gross - disc + tax 计算，返回字段 gross、discount、tax、net
    名称不变；pytest tests/test_report.py 全部通过。
- id: T3
  title: 修改 src/shapes.py 的 total_perimeter()：返回 sum(s.perimeter() for s in shapes)
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_shapes.py，确认 total_perimeter() 对各 Shape 周长求和的结果符合测试预期。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_shapes.py
  requirement_refs:
  - src/shapes.py total_perimeter() 应为所有形状周长之和。
  - 用户任务：total_perimeter() 返回的值不对，对应 tests/test_shapes.py。
  done_when: src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in
    shapes)，不改变 Shape 各子类现有 perimeter() 定义；pytest tests/test_shapes.py 全部通过。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 pytest tests/test_pricing.py；重点核对 tests/test_pricing.py::test_peak_includes_service 与 tests/test_pricing.py::test_total_bill_tax。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_pricing.py | src/pricing.py total_bill() docstring：尖峰附加按「基础电费 + 服务费」合并计算——服务费也要算进尖峰基数。, tests/test_pricing.py::test_peak_includes_service 期望 units=150 时 base==9000、service==75、peak==907。, tests/test_pricing.py::test_total_bill_tax 期望 tax==798、total==9075+907+798。 | src/pricing.py 的 total_bill() 中 peak 使用 (base + svc) * peak_ratio_pct // 100（或 b = base + svc 后 b * peak_ratio_pct // 100），返回字段 base、service、peak、subtotal、tax、total 保持不变；tests/test_pricing.py::test_peak_includes_service 与 tests/test_pricing.py::test_total_bill_tax 通过，pytest tests/test_pricing.py 全部通过。 | 修改 src/pricing.py 的 total_bill()：尖峰附加基数改为 base + service |
| T2 | done |  |  |  | 运行 pytest tests/test_report.py，确认 finalize() 返回的 gross、discount、tax、net 均符合测试预期。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_report.py | src/report.py finalize() docstring：净额 = 金额合计 - 优惠合计，再加税。, 用户任务：finalize() 返回的 net 不对，对应 tests/test_report.py。 | src/report.py 的 finalize() 中 net 按 gross - disc + tax 计算，返回字段 gross、discount、tax、net 名称不变；pytest tests/test_report.py 全部通过。 | 修改 src/report.py 的 finalize()：net 改为 gross - discount + tax |
| T3 | done |  |  |  | 运行 pytest tests/test_shapes.py，确认 total_perimeter() 对各 Shape 周长求和的结果符合测试预期。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_shapes.py | src/shapes.py total_perimeter() 应为所有形状周长之和。, 用户任务：total_perimeter() 返回的值不对，对应 tests/test_shapes.py。 | src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)，不改变 Shape 各子类现有 perimeter() 定义；pytest tests/test_shapes.py 全部通过。 | 修改 src/shapes.py 的 total_perimeter()：返回 sum(s.perimeter() for s in shapes) |
