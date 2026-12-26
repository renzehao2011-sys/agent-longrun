---
plan_id: P1
goal: 修复 src/report.py、src/shapes.py、src/pricing.py 中三处计算错误，使 tests/test_report.py、tests/test_shapes.py、tests/test_pricing.py
  全部通过且不修改测试。
done_when:
- src/report.py 的 finalize() 返回 net == gross - discount + tax，tests/test_report.py
  全部通过
- src/shapes.py 的 total_perimeter() 返回所有形状 perimeter() 之和，tests/test_shapes.py 全部通过
- src/pricing.py 的 total_bill(150, 10) 返回 base=9000、service=75、peak=907、subtotal=9075、tax=798、total=9075+907+798，tests/test_pricing.py
  全部通过
- 未修改 tests/ 下任何文件
- src/report.py 的 finalize(rows) 保持返回字典键 gross、discount、tax、net；其中 net 改为 gross -
  disc + tax（即金额合计 - 优惠合计后再加税），不再为 gross + tax；tests/test_report.py 全部通过。
- src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)，空列表返回
  0；tests/test_shapes.py 全部通过。
- 'src/pricing.py 的 total_bill(units: int, peak_ratio_pct: int = 10) -> dict 保持返回键
  base、service、peak、subtotal、tax、total；尖峰附加按 subtotal = base_charge(units) + service_fee(units)
  计算，即 peak = (base + svc) * peak_ratio_pct // 100；满足 total_bill(150, 10) 中 base ==
  9000、service == 75、peak == 907、subtotal == 9075、tax == 798、total == 9075 + 907 +
  798；tests/test_pricing.py 全部通过。'
constraints:
- 不要修改 tests/ 下任何测试文件
- 保持现有函数签名、返回字段名和整数运算约定（金额单位为分，税率为整数百分比）
- 只做最小必要修改，不重构无关代码
budget:
  rounds: 3
big_step: 并行修复三个源文件中的净额、周长合计与总账单尖峰基数计算错误
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: src/report.py：修复 finalize() 的 net 计算为 gross - disc + tax
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_report.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_report.py
  requirement_refs:
  - report.finalize.net
  done_when: src/report.py 的 finalize(rows) 保持返回字典键 gross、discount、tax、net；其中 net
    改为 gross - disc + tax（即金额合计 - 优惠合计后再加税），不再为 gross + tax；tests/test_report.py 全部通过。
- id: T2
  title: src/shapes.py：修复 total_perimeter() 为 sum(s.perimeter() for s in shapes)
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_shapes.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_shapes.py
  requirement_refs:
  - shapes.total_perimeter
  done_when: src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in
    shapes)，空列表返回 0；tests/test_shapes.py 全部通过。
- id: T3
  title: src/pricing.py：修复 total_bill() 使尖峰附加基数包含服务费
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest -q tests/test_pricing.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_pricing.py
  requirement_refs:
  - pricing.total_bill.peak
  - pricing.total_bill.total
  done_when: 'src/pricing.py 的 total_bill(units: int, peak_ratio_pct: int = 10) ->
    dict 保持返回键 base、service、peak、subtotal、tax、total；尖峰附加按 subtotal = base_charge(units)
    + service_fee(units) 计算，即 peak = (base + svc) * peak_ratio_pct // 100；满足 total_bill(150,
    10) 中 base == 9000、service == 75、peak == 907、subtotal == 9075、tax == 798、total
    == 9075 + 907 + 798；tests/test_pricing.py 全部通过。'
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest -q tests/test_report.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_report.py | report.finalize.net | src/report.py 的 finalize(rows) 保持返回字典键 gross、discount、tax、net；其中 net 改为 gross - disc + tax（即金额合计 - 优惠合计后再加税），不再为 gross + tax；tests/test_report.py 全部通过。 | src/report.py：修复 finalize() 的 net 计算为 gross - disc + tax |
| T2 | done |  |  |  | pytest -q tests/test_shapes.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_shapes.py | shapes.total_perimeter | src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)，空列表返回 0；tests/test_shapes.py 全部通过。 | src/shapes.py：修复 total_perimeter() 为 sum(s.perimeter() for s in shapes) |
| T3 | done |  |  |  | pytest -q tests/test_pricing.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_pricing.py | pricing.total_bill.peak, pricing.total_bill.total | src/pricing.py 的 total_bill(units: int, peak_ratio_pct: int = 10) -> dict 保持返回键 base、service、peak、subtotal、tax、total；尖峰附加按 subtotal = base_charge(units) + service_fee(units) 计算，即 peak = (base + svc) * peak_ratio_pct // 100；满足 total_bill(150, 10) 中 base == 9000、service == 75、peak == 907、subtotal == 9075、tax == 798、total == 9075 + 907 + 798；tests/test_pricing.py 全部通过。 | src/pricing.py：修复 total_bill() 使尖峰附加基数包含服务费 |
