---
plan_id: P1
goal: 修复 src/report.py、src/shapes.py、src/pricing.py 中导致 tests/test_report.py、tests/test_shapes.py、tests/test_pricing.py
  失败的实现缺陷，且不修改任何测试文件。
done_when:
- tests/test_report.py 全部通过，finalize() 返回的 net == total_amount(rows) - total_discount(rows)
  + total_tax(rows)
- tests/test_shapes.py 全部通过，total_perimeter(shapes) 返回 sum(s.perimeter() for s in
  shapes)，空列表返回 0
- tests/test_pricing.py 全部通过，total_bill(150, 10) 返回 base=9000、service=75、peak=907、tax=798、total=9075+907+798，且
  peak 基数为 base+service
- 未修改 tests/test_report.py、tests/test_shapes.py、tests/test_pricing.py
- src/report.py 的 finalize(rows) 中 net = gross - disc + tax；返回字段 gross、discount、tax
  保持不变；docs 描述与实现一致（净额 = 金额合计 - 优惠合计，再加税）；pytest -q tests/test_report.py 全部通过。
- src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)；空列表返回
  0；不改变各形状子类的 perimeter() 行为；pytest -q tests/test_shapes.py 全部通过。
- src/pricing.py 的 total_bill(units, peak_ratio_pct=10) 中 peak = (base + svc) * peak_ratio_pct
  // 100；subtotal 仍为 base + svc；tax = tax_of(subtotal + peak)；total 仍为 subtotal +
  peak + tax；保留 peak_surcharge(units, ratio) 的既有语义 base * ratio // 100 不变；对于 total_bill(150,
  10)，结果满足 base == 9000、service == 75、peak == 907、tax == 798、total == 9075 + 907 +
  798；pytest -q tests/test_pricing.py 全部通过。
constraints:
- 不得修改测试文件
- 保持金额与长度使用整数运算，不引入浮点
- 不改变未被测试要求改动的公开函数签名和返回字段
budget:
  rounds: 3
big_step: 按三个独立模块分别修复净额、总周长和总账单计算，并逐一通过对应测试文件
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/report.py 中 finalize() 的 net 计算为金额合计减优惠合计再加税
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
  requirement_refs: []
  done_when: src/report.py 的 finalize(rows) 中 net = gross - disc + tax；返回字段 gross、discount、tax
    保持不变；docs 描述与实现一致（净额 = 金额合计 - 优惠合计，再加税）；pytest -q tests/test_report.py 全部通过。
- id: T2
  title: 修改 src/shapes.py 中 total_perimeter()，返回所有形状 perimeter() 之和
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
  requirement_refs: []
  done_when: src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in
    shapes)；空列表返回 0；不改变各形状子类的 perimeter() 行为；pytest -q tests/test_shapes.py 全部通过。
- id: T3
  title: 修改 src/pricing.py 中 total_bill()，使 peak 以 base + service 为基数计算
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
  requirement_refs: []
  done_when: src/pricing.py 的 total_bill(units, peak_ratio_pct=10) 中 peak = (base
    + svc) * peak_ratio_pct // 100；subtotal 仍为 base + svc；tax = tax_of(subtotal +
    peak)；total 仍为 subtotal + peak + tax；保留 peak_surcharge(units, ratio) 的既有语义 base
    * ratio // 100 不变；对于 total_bill(150, 10)，结果满足 base == 9000、service == 75、peak
    == 907、tax == 798、total == 9075 + 907 + 798；pytest -q tests/test_pricing.py 全部通过。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest -q tests/test_report.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_report.py |  | src/report.py 的 finalize(rows) 中 net = gross - disc + tax；返回字段 gross、discount、tax 保持不变；docs 描述与实现一致（净额 = 金额合计 - 优惠合计，再加税）；pytest -q tests/test_report.py 全部通过。 | 修改 src/report.py 中 finalize() 的 net 计算为金额合计减优惠合计再加税 |
| T2 | done |  |  |  | pytest -q tests/test_shapes.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_shapes.py |  | src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)；空列表返回 0；不改变各形状子类的 perimeter() 行为；pytest -q tests/test_shapes.py 全部通过。 | 修改 src/shapes.py 中 total_perimeter()，返回所有形状 perimeter() 之和 |
| T3 | done |  |  |  | pytest -q tests/test_pricing.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_pricing.py |  | src/pricing.py 的 total_bill(units, peak_ratio_pct=10) 中 peak = (base + svc) * peak_ratio_pct // 100；subtotal 仍为 base + svc；tax = tax_of(subtotal + peak)；total 仍为 subtotal + peak + tax；保留 peak_surcharge(units, ratio) 的既有语义 base * ratio // 100 不变；对于 total_bill(150, 10)，结果满足 base == 9000、service == 75、peak == 907、tax == 798、total == 9075 + 907 + 798；pytest -q tests/test_pricing.py 全部通过。 | 修改 src/pricing.py 中 total_bill()，使 peak 以 base + service 为基数计算 |
