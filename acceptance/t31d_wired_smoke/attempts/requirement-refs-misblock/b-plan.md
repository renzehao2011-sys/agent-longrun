---
plan_id: P1
goal: 修复 src/report.py、src/shapes.py、src/pricing.py 中三处计算错误，使 tests/test_report.py、tests/test_shapes.py、tests/test_pricing.py
  全部通过且不修改测试。
done_when:
- 'D1: src/report.py 的 finalize(rows) 按净额 = 金额合计 - 优惠合计 + 税计算，返回字段 gross/discount/tax/net
  保持约定，且 pytest tests/test_report.py -q 全部通过。'
- 'D2: src/shapes.py 的 total_perimeter(shapes) 返回所有形状 perimeter() 之和，且 pytest tests/test_shapes.py
  -q 全部通过。'
- 'D3: src/pricing.py 的 total_bill(units, peak_ratio_pct=10) 以 base+service 为尖峰附加基数计算
  peak，并据此返回正确的 subtotal/tax/total，且 pytest tests/test_pricing.py -q 全部通过。'
- 三个测试文件均未被修改。
constraints:
- 不要修改 tests/ 下任何文件。
- 只修改 src/report.py、src/shapes.py、src/pricing.py，不改无关文件和无关注释/接口。
- 保持现有函数签名、返回 dict 的字段名和整型分单位约定。
- 不要改变 peak_surcharge 的既定定义：base * ratio // 100；修正点在 total_bill 的尖峰计算基数。
budget:
  rounds: 3
big_step: 分别修正报表净额、形状总周长和总账单尖峰基数三处计算缺陷。
now: T1
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/report.py 的 finalize()：净额改为 gross - discount + tax
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_report.py -q
  evidence: []
  requirement_refs:
  - 问题1：改 src/report.py：finalize() 返回的 net 不对
  - 对应 tests/test_report.py
  done_when: 'D1: src/report.py 的 finalize(rows) 按净额 = 金额合计 - 优惠合计 + 税计算，返回字段 gross/discount/tax/net
    保持约定，且 pytest tests/test_report.py -q 全部通过。'
- id: T2
  title: 修改 src/shapes.py 的 total_perimeter()：汇总所有形状周长
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_shapes.py -q
  evidence: []
  requirement_refs:
  - 问题2：改 src/shapes.py：total_perimeter() 返回的值不对
  - 对应 tests/test_shapes.py
  done_when: 'D2: src/shapes.py 的 total_perimeter(shapes) 返回所有形状 perimeter() 之和，且
    pytest tests/test_shapes.py -q 全部通过。'
- id: T3
  title: 修改 src/pricing.py 的 total_bill()：尖峰附加基数改为 base + service
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_pricing.py -q
  evidence: []
  requirement_refs:
  - 问题3：改 src/pricing.py：total_bill() 返回的 total 不对
  - 对应 tests/test_pricing.py
  done_when: 'D3: src/pricing.py 的 total_bill(units, peak_ratio_pct=10) 以 base+service
    为尖峰附加基数计算 peak，并据此返回正确的 subtotal/tax/total，且 pytest tests/test_pricing.py -q 全部通过。'
revision: 1
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | pending |  |  |  | pytest tests/test_report.py -q |  | 问题1：改 src/report.py：finalize() 返回的 net 不对, 对应 tests/test_report.py | D1: src/report.py 的 finalize(rows) 按净额 = 金额合计 - 优惠合计 + 税计算，返回字段 gross/discount/tax/net 保持约定，且 pytest tests/test_report.py -q 全部通过。 | 修改 src/report.py 的 finalize()：净额改为 gross - discount + tax |
| T2 | pending |  |  |  | pytest tests/test_shapes.py -q |  | 问题2：改 src/shapes.py：total_perimeter() 返回的值不对, 对应 tests/test_shapes.py | D2: src/shapes.py 的 total_perimeter(shapes) 返回所有形状 perimeter() 之和，且 pytest tests/test_shapes.py -q 全部通过。 | 修改 src/shapes.py 的 total_perimeter()：汇总所有形状周长 |
| T3 | pending |  |  |  | pytest tests/test_pricing.py -q |  | 问题3：改 src/pricing.py：total_bill() 返回的 total 不对, 对应 tests/test_pricing.py | D3: src/pricing.py 的 total_bill(units, peak_ratio_pct=10) 以 base+service 为尖峰附加基数计算 peak，并据此返回正确的 subtotal/tax/total，且 pytest tests/test_pricing.py -q 全部通过。 | 修改 src/pricing.py 的 total_bill()：尖峰附加基数改为 base + service |
