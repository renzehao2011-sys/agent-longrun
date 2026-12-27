---
plan_id: P1
goal: 修复 src/ 下 6 个模块的目标函数，使 tests/ 下 6 个对应测试文件全部通过，且不修改任何测试文件。
done_when:
- tests/test_inventory.py 全部通过，src/inventory.py::available_stock 返回 max(0, stock -
  reserved)
- tests/test_orders.py 全部通过，src/orders.py::line_total 返回 price_cents * qty
- tests/test_discounts.py 全部通过，src/discounts.py::discounted_total 返回 price_cents *
  (100 - pct) // 100
- tests/test_shipping.py 全部通过，src/shipping.py::shipping_fee 对 weight_g <= 1000 返回
  0，超过 1000 后每超出 500g 向上取整加 500 分，负重量返回 0 分
- 'tests/test_reports.py 全部通过，src/reports.py::summarize 返回 {"count": len(rows), "total":
  所有 amount 之和}，空列表为 count=0,total=0'
- tests/test_validators.py 全部通过，src/validators.py::is_valid_sku 仅接受恰为两个大写字母 + 连字符
  + 3 位数字的字符串并返回 bool
- tests/ 下所有测试文件未被修改
constraints:
- 不要修改任何测试文件（tests/ 下文件保持原样）
- 只修改目标函数，不改变函数签名与参数名
- shipping_fee 对负重量按 REQUIREMENTS A1 的回答：返回 0 分
budget:
  rounds: 6
big_step: 依次实现 6 个模块的目标函数并让对应测试通过
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/inventory.py 的 available_stock(stock, reserved) 返回 max(0, stock -
    reserved)
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_inventory.py，全部通过；确认 tests/test_inventory.py 未被修改
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_inventory.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_inventory.py 全部通过，src/inventory.py::available_stock 返回 max(0,
    stock - reserved)
- id: T2
  title: 修改 src/orders.py 的 line_total(price_cents, qty) 返回 price_cents * qty
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_orders.py，全部通过；确认 tests/test_orders.py 未被修改
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_orders.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_orders.py 全部通过，src/orders.py::line_total 返回 price_cents *
    qty
- id: T3
  title: 修改 src/discounts.py 的 discounted_total(price_cents, pct) 返回 price_cents *
    (100 - pct) // 100
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_discounts.py，全部通过；确认 tests/test_discounts.py 未被修改
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_discounts.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_discounts.py 全部通过，src/discounts.py::discounted_total 返回 price_cents
    * (100 - pct) // 100
- id: T4
  title: 修改 src/shipping.py 的 shipping_fee(weight_g)：weight_g <= 1000 返回 0，超过 1000g
    后每超出 500g（向上取整）加 500 分，负重量返回 0 分
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_shipping.py，全部通过；确认 tests/test_shipping.py 未被修改
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_shipping.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs:
  - A1
  done_when: tests/test_shipping.py 全部通过，src/shipping.py::shipping_fee 对 weight_g
    <= 1000 返回 0，超过 1000 后每超出 500g 向上取整加 500 分，负重量返回 0 分
- id: T5
  title: '修改 src/reports.py 的 summarize(rows) 返回 {"count": len(rows), "total": 所有
    amount 之和}，空列表为 count=0,total=0'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_reports.py，全部通过；确认 tests/test_reports.py 未被修改
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_reports.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: 'tests/test_reports.py 全部通过，src/reports.py::summarize 返回 {"count": len(rows),
    "total": 所有 amount 之和}，空列表为 count=0,total=0'
- id: T6
  title: 修改 src/validators.py 的 is_valid_sku(sku)：只接受恰为两个大写字母 + 连字符 + 3 位数字的字符串，返回
    bool
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_validators.py，全部通过；确认 tests/test_validators.py 未被修改
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_validators.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: tests/test_validators.py 全部通过，src/validators.py::is_valid_sku 仅接受恰为两个大写字母
    + 连字符 + 3 位数字的字符串并返回 bool
revision: 13
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 pytest tests/test_inventory.py，全部通过；确认 tests/test_inventory.py 未被修改 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_inventory.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_inventory.py 全部通过，src/inventory.py::available_stock 返回 max(0, stock - reserved) | 修改 src/inventory.py 的 available_stock(stock, reserved) 返回 max(0, stock - reserved) |
| T2 | done |  |  |  | 运行 pytest tests/test_orders.py，全部通过；确认 tests/test_orders.py 未被修改 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_orders.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_orders.py 全部通过，src/orders.py::line_total 返回 price_cents * qty | 修改 src/orders.py 的 line_total(price_cents, qty) 返回 price_cents * qty |
| T3 | done |  |  |  | 运行 pytest tests/test_discounts.py，全部通过；确认 tests/test_discounts.py 未被修改 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_discounts.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_discounts.py 全部通过，src/discounts.py::discounted_total 返回 price_cents * (100 - pct) // 100 | 修改 src/discounts.py 的 discounted_total(price_cents, pct) 返回 price_cents * (100 - pct) // 100 |
| T4 | done |  |  |  | 运行 pytest tests/test_shipping.py，全部通过；确认 tests/test_shipping.py 未被修改 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_shipping.py, context:entries=0,compartments=0,pressure=defer | A1 | tests/test_shipping.py 全部通过，src/shipping.py::shipping_fee 对 weight_g <= 1000 返回 0，超过 1000 后每超出 500g 向上取整加 500 分，负重量返回 0 分 | 修改 src/shipping.py 的 shipping_fee(weight_g)：weight_g <= 1000 返回 0，超过 1000g 后每超出 500g（向上取整）加 500 分，负重量返回 0 分 |
| T5 | done |  |  |  | 运行 pytest tests/test_reports.py，全部通过；确认 tests/test_reports.py 未被修改 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_reports.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_reports.py 全部通过，src/reports.py::summarize 返回 {"count": len(rows), "total": 所有 amount 之和}，空列表为 count=0,total=0 | 修改 src/reports.py 的 summarize(rows) 返回 {"count": len(rows), "total": 所有 amount 之和}，空列表为 count=0,total=0 |
| T6 | done |  |  |  | 运行 pytest tests/test_validators.py，全部通过；确认 tests/test_validators.py 未被修改 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_validators.py, context:entries=0,compartments=0,pressure=defer |  | tests/test_validators.py 全部通过，src/validators.py::is_valid_sku 仅接受恰为两个大写字母 + 连字符 + 3 位数字的字符串并返回 bool | 修改 src/validators.py 的 is_valid_sku(sku)：只接受恰为两个大写字母 + 连字符 + 3 位数字的字符串，返回 bool |
