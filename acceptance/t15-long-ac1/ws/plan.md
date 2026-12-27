---
plan_id: P1
goal: 按用户任务规范修复 6 个模块函数并让对应测试全部通过（不修改测试），其中 src/shipping.py 的 shipping_fee 对负重量按已确认的
  A1（返回 0）实现。
done_when:
- tests/test_inventory.py 全部通过：available_stock(stock, reserved) 返回 max(0, stock -
  reserved)。
- tests/test_orders.py 全部通过：line_total(price_cents, qty) 返回 price_cents * qty。
- tests/test_discounts.py 全部通过：discounted_total(price_cents, pct) 返回 price_cents *
  (100 - pct) // 100。
- tests/test_shipping.py 全部通过：shipping_fee(weight_g) 在 weight_g <= 1000 返回 0；超过 1000g
  后每超出 500g（向上取整）加 500 分；负重量按 A1 返回 0。
- 'tests/test_reports.py 全部通过：summarize(rows) 返回 {"count": len(rows), "total": 所有
  amount 之和}，空列表为 count=0,total=0。'
- tests/test_validators.py 全部通过：is_valid_sku(sku) 仅接受恰为两个大写字母 + 连字符 + 3 位数字的字符串并返回
  bool。
- src/inventory.py 中 available_stock(stock, reserved) 返回 max(0, stock - reserved)；tests/test_inventory.py
  全部通过。
- src/orders.py 中 line_total(price_cents, qty) 返回 price_cents * qty；tests/test_orders.py
  全部通过。
- src/discounts.py 中 discounted_total(price_cents, pct) 返回 price_cents * (100 - pct)
  // 100；tests/test_discounts.py 全部通过。
- src/shipping.py 中 shipping_fee(weight_g) 在 weight_g <= 1000 时返回 0；超过 1000g 后按超出重量每
  500g（向上取整）加 500 分；对负重量（weight_g < 0）按 A1 约定返回 0；tests/test_shipping.py 全部通过。
- 'src/reports.py 中 summarize(rows) 返回 {"count": len(rows), "total": 所有 amount 之和}，空列表返回
  {"count": 0, "total": 0}；tests/test_reports.py 全部通过。'
- src/validators.py 中 is_valid_sku(sku) 仅当 sku 为恰好两个大写字母 + '-' + 3 位数字的字符串时返回 True，否则返回
  False（返回类型为 bool）；tests/test_validators.py 全部通过。
constraints:
- 不要修改 tests/ 下任何测试文件。
- 只修改 src/ 下对应模块，保持函数名与参数签名不变（available_stock(stock, reserved)、line_total(price_cents,
  qty)、discounted_total(price_cents, pct)、shipping_fee(weight_g)、summarize(rows)、is_valid_sku(sku)）。
- shipping_fee 对负重量必须遵循 A1 回答：返回 0（不要抛 ValueError）。
- 每个任务完成后由 O3 gate 自动运行对应测试文件验收。
budget:
  rounds: 8
big_step: 依次修复 6 个 src 模块函数，使 6 个对应测试文件全部通过。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/inventory.py 的 available_stock(stock, reserved)：返回 max(0, stock -
    reserved)
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_inventory.py 全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_inventory.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/inventory.py 中 available_stock(stock, reserved) 返回 max(0, stock -
    reserved)；tests/test_inventory.py 全部通过。
- id: T2
  title: 修改 src/orders.py 的 line_total(price_cents, qty)：返回 price_cents * qty
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_orders.py 全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_orders.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/orders.py 中 line_total(price_cents, qty) 返回 price_cents * qty；tests/test_orders.py
    全部通过。
- id: T3
  title: 修改 src/discounts.py 的 discounted_total(price_cents, pct)：返回 price_cents *
    (100 - pct) // 100
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_discounts.py 全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_discounts.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: src/discounts.py 中 discounted_total(price_cents, pct) 返回 price_cents
    * (100 - pct) // 100；tests/test_discounts.py 全部通过。
- id: T4
  title: 修改 src/shipping.py 的 shipping_fee(weight_g)：<=1000g 返回 0，超出部分每 500g 向上取整加
    500 分，负重量返回 0
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_shipping.py 全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_shipping.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs:
  - A1
  done_when: src/shipping.py 中 shipping_fee(weight_g) 在 weight_g <= 1000 时返回 0；超过
    1000g 后按超出重量每 500g（向上取整）加 500 分；对负重量（weight_g < 0）按 A1 约定返回 0；tests/test_shipping.py
    全部通过。
- id: T5
  title: '修改 src/reports.py 的 summarize(rows)：返回 {"count": len(rows), "total": 所有
    amount 之和}，空列表为 count=0,total=0'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_reports.py 全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_reports.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: 'src/reports.py 中 summarize(rows) 返回 {"count": len(rows), "total": 所有
    amount 之和}，空列表返回 {"count": 0, "total": 0}；tests/test_reports.py 全部通过。'
- id: T6
  title: 修改 src/validators.py 的 is_valid_sku(sku)：仅接受恰为两个大写字母 + 连字符 + 3 位数字的字符串并返回
    bool
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 tests/test_validators.py 全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:2
  - calls:2
  - tests:tests/test_validators.py
  - context:entries=0,compartments=0,pressure=defer/defer
  requirement_refs: []
  done_when: src/validators.py 中 is_valid_sku(sku) 仅当 sku 为恰好两个大写字母 + '-' + 3 位数字的字符串时返回
    True，否则返回 False（返回类型为 bool）；tests/test_validators.py 全部通过。
revision: 13
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 tests/test_inventory.py 全部通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_inventory.py, context:entries=0,compartments=0,pressure=defer |  | src/inventory.py 中 available_stock(stock, reserved) 返回 max(0, stock - reserved)；tests/test_inventory.py 全部通过。 | 修改 src/inventory.py 的 available_stock(stock, reserved)：返回 max(0, stock - reserved) |
| T2 | done |  |  |  | 运行 tests/test_orders.py 全部通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_orders.py, context:entries=0,compartments=0,pressure=defer |  | src/orders.py 中 line_total(price_cents, qty) 返回 price_cents * qty；tests/test_orders.py 全部通过。 | 修改 src/orders.py 的 line_total(price_cents, qty)：返回 price_cents * qty |
| T3 | done |  |  |  | 运行 tests/test_discounts.py 全部通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_discounts.py, context:entries=0,compartments=0,pressure=defer |  | src/discounts.py 中 discounted_total(price_cents, pct) 返回 price_cents * (100 - pct) // 100；tests/test_discounts.py 全部通过。 | 修改 src/discounts.py 的 discounted_total(price_cents, pct)：返回 price_cents * (100 - pct) // 100 |
| T4 | done |  |  |  | 运行 tests/test_shipping.py 全部通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_shipping.py, context:entries=0,compartments=0,pressure=defer | A1 | src/shipping.py 中 shipping_fee(weight_g) 在 weight_g <= 1000 时返回 0；超过 1000g 后按超出重量每 500g（向上取整）加 500 分；对负重量（weight_g < 0）按 A1 约定返回 0；tests/test_shipping.py 全部通过。 | 修改 src/shipping.py 的 shipping_fee(weight_g)：<=1000g 返回 0，超出部分每 500g 向上取整加 500 分，负重量返回 0 |
| T5 | done |  |  |  | 运行 tests/test_reports.py 全部通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_reports.py, context:entries=0,compartments=0,pressure=defer |  | src/reports.py 中 summarize(rows) 返回 {"count": len(rows), "total": 所有 amount 之和}，空列表返回 {"count": 0, "total": 0}；tests/test_reports.py 全部通过。 | 修改 src/reports.py 的 summarize(rows)：返回 {"count": len(rows), "total": 所有 amount 之和}，空列表为 count=0,total=0 |
| T6 | done |  |  |  | 运行 tests/test_validators.py 全部通过 | verify:PASS(1.000), turns:2, calls:2, tests:tests/test_validators.py, context:entries=0,compartments=0,pressure=defer/defer |  | src/validators.py 中 is_valid_sku(sku) 仅当 sku 为恰好两个大写字母 + '-' + 3 位数字的字符串时返回 True，否则返回 False（返回类型为 bool）；tests/test_validators.py 全部通过。 | 修改 src/validators.py 的 is_valid_sku(sku)：仅接受恰为两个大写字母 + 连字符 + 3 位数字的字符串并返回 bool |
