---
plan_id: P1
goal: 修复 src/report.py 的 finalize、src/shapes.py 的 total_perimeter 和 src/pricing.py
  的 total_bill 三处计算错误，使 tests/test_report.py、tests/test_shapes.py、tests/test_pricing.py
  全部通过，不修改测试文件。
done_when:
- 运行 python -m pytest tests/test_report.py tests/test_shapes.py tests/test_pricing.py
  -q 时全部通过，且测试文件未被修改。
- src/report.py 中 finalize(rows) 返回的 net 等于 total_amount(rows) - total_discount(rows)
  + total_tax(rows)。
- src/shapes.py 中 total_perimeter(shapes) 返回所有形状 perimeter() 的总和。
- src/pricing.py 中 total_bill(units, peak_ratio_pct) 的 peak 以 base_charge(units)+service_fee(units)
  为基数计算，且 tax 与 total 与测试期望一致。
- src/report.py 的 finalize(rows) 返回字典保留 gross、discount、tax、net 字段，且 net == total_amount(rows)
  - total_discount(rows) + total_tax(rows)；tests/test_report.py 全部通过，测试文件未改动。
- src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)，空列表返回
  0；tests/test_shapes.py 全部通过，测试文件未改动。
- src/pricing.py 的 total_bill(units, peak_ratio_pct) 中 peak = (base_charge(units)
  + service_fee(units)) * peak_ratio_pct // 100，st = base_charge(units) + service_fee(units)，tax
  = tax_of(st + peak)，total = st + peak + tax；例如 units=150、ratio=10 时返回 peak=907、tax=798、total=10780；tests/test_pricing.py
  全部通过，测试文件未改动。
constraints:
- 不得修改 tests/ 下任何测试文件。
- 保持现有函数签名、返回字段名与整数分单位约定不变。
- 只做使对应测试通过所需的最小修改。
budget:
  rounds: 3
big_step: 并行修复三个源文件中的计算缺陷并分别通过对应测试。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 改 src/report.py 的 finalize()：净额应为 gross - discount + tax
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_report.py -q
  evidence:
  - src/report.py 中 finalize() 的 net 计算行已包含 disc 扣减
  - tests/test_report.py 全部通过
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_report.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/report.py 的 finalize(rows) 返回字典保留 gross、discount、tax、net 字段，且 net
    == total_amount(rows) - total_discount(rows) + total_tax(rows)；tests/test_report.py
    全部通过，测试文件未改动。
- id: T2
  title: 改 src/shapes.py 的 total_perimeter()：返回所有形状周长之和
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_shapes.py -q
  evidence:
  - src/shapes.py 中 total_perimeter() 已实现为 sum(s.perimeter() for s in shapes)
  - tests/test_shapes.py 全部通过
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_shapes.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in
    shapes)，空列表返回 0；tests/test_shapes.py 全部通过，测试文件未改动。
- id: T3
  title: 改 src/pricing.py 的 total_bill()：peak 基数改为 base + service
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: python -m pytest tests/test_pricing.py -q
  evidence:
  - src/pricing.py 中 total_bill() 的 peak 使用 base + svc 作为基数
  - tests/test_pricing.py 全部通过
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_pricing.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/pricing.py 的 total_bill(units, peak_ratio_pct) 中 peak = (base_charge(units)
    + service_fee(units)) * peak_ratio_pct // 100，st = base_charge(units) + service_fee(units)，tax
    = tax_of(st + peak)，total = st + peak + tax；例如 units=150、ratio=10 时返回 peak=907、tax=798、total=10780；tests/test_pricing.py
    全部通过，测试文件未改动。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | python -m pytest tests/test_report.py -q | src/report.py 中 finalize() 的 net 计算行已包含 disc 扣减, tests/test_report.py 全部通过, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_report.py, context:entries=0,compartments=0,pressure=defer |  | src/report.py 的 finalize(rows) 返回字典保留 gross、discount、tax、net 字段，且 net == total_amount(rows) - total_discount(rows) + total_tax(rows)；tests/test_report.py 全部通过，测试文件未改动。 | 改 src/report.py 的 finalize()：净额应为 gross - discount + tax |
| T2 | done |  |  |  | python -m pytest tests/test_shapes.py -q | src/shapes.py 中 total_perimeter() 已实现为 sum(s.perimeter() for s in shapes), tests/test_shapes.py 全部通过, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_shapes.py, context:entries=0,compartments=0,pressure=defer |  | src/shapes.py 的 total_perimeter(shapes) 返回 sum(s.perimeter() for s in shapes)，空列表返回 0；tests/test_shapes.py 全部通过，测试文件未改动。 | 改 src/shapes.py 的 total_perimeter()：返回所有形状周长之和 |
| T3 | done |  |  |  | python -m pytest tests/test_pricing.py -q | src/pricing.py 中 total_bill() 的 peak 使用 base + svc 作为基数, tests/test_pricing.py 全部通过, verify:PASS(1.000), turns:1, calls:1, tests:tests/test_pricing.py, context:entries=0,compartments=0,pressure=defer |  | src/pricing.py 的 total_bill(units, peak_ratio_pct) 中 peak = (base_charge(units) + service_fee(units)) * peak_ratio_pct // 100，st = base_charge(units) + service_fee(units)，tax = tax_of(st + peak)，total = st + peak + tax；例如 units=150、ratio=10 时返回 peak=907、tax=798、total=10780；tests/test_pricing.py 全部通过，测试文件未改动。 | 改 src/pricing.py 的 total_bill()：peak 基数改为 base + service |
