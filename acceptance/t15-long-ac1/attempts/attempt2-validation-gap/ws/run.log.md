# T15 运行日志 / T15 Run Log

> 每个操作记录时间、中文说明、English description 与回滚提示。
> Every operation records a timestamp, a Chinese description, an English description, and a rollback hint.

## 2026-12-27T13:19:19+08:00 · plan.prepare

**中文**：用户确认了初始规划，已保存 plan.md（revision 1）。

**English**: User confirmed the initial plan and saved plan.md (revision 1).

**回滚提示（中文）**：初始计划，无需回滚；若要重做，删除 plan.md 后重新 prepare。

**Rollback (English)**: Initial plan; no rollback needed. To redo, delete plan.md and prepare again.

## 2026-12-27T13:19:19+08:00 · step.start

**中文**：开始执行任务 T1（修改 src/inventory.py 的 available_stock(stock, reserved) 返回 max(0, stock - reserved)），当前 plan revision 2。

**English**: Started task T1 (修改 src/inventory.py 的 available_stock(stock, reserved) 返回 max(0, stock - reserved)); plan revision is 2.

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0001.md 复制为 plan.md。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0001.md to plan.md.

## 2026-12-27T13:19:21+08:00 · step.done

**中文**：任务 T1 完成，plan revision 3；evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_inventory.py', 'context:entries=0,compartments=0,pressure=defer']。

**English**: Task T1 completed; plan revision is 3; evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_inventory.py', 'context:entries=0,compartments=0,pressure=defer'].

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0002.md 复制为 plan.md。 代码变更文件：src/inventory.py；代码回滚请用目标仓库的版本控制/审查归档。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0002.md to plan.md. Changed files: src/inventory.py; use target-repo VCS/review archive for code rollback.

## 2026-12-27T13:19:21+08:00 · step.start

**中文**：开始执行任务 T2（修改 src/orders.py 的 line_total(price_cents, qty) 返回 price_cents * qty），当前 plan revision 4。

**English**: Started task T2 (修改 src/orders.py 的 line_total(price_cents, qty) 返回 price_cents * qty); plan revision is 4.

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0003.md 复制为 plan.md。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0003.md to plan.md.

## 2026-12-27T13:19:22+08:00 · step.done

**中文**：任务 T2 完成，plan revision 5；evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_orders.py', 'context:entries=0,compartments=0,pressure=defer']。

**English**: Task T2 completed; plan revision is 5; evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_orders.py', 'context:entries=0,compartments=0,pressure=defer'].

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0004.md 复制为 plan.md。 代码变更文件：src/orders.py；代码回滚请用目标仓库的版本控制/审查归档。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0004.md to plan.md. Changed files: src/orders.py; use target-repo VCS/review archive for code rollback.

## 2026-12-27T13:19:22+08:00 · step.start

**中文**：开始执行任务 T3（修改 src/discounts.py 的 discounted_total(price_cents, pct) 返回 price_cents * (100 - pct) // 100），当前 plan revision 6。

**English**: Started task T3 (修改 src/discounts.py 的 discounted_total(price_cents, pct) 返回 price_cents * (100 - pct) // 100); plan revision is 6.

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0005.md 复制为 plan.md。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0005.md to plan.md.

## 2026-12-27T13:19:24+08:00 · step.done

**中文**：任务 T3 完成，plan revision 7；evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_discounts.py', 'context:entries=0,compartments=0,pressure=defer']。

**English**: Task T3 completed; plan revision is 7; evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_discounts.py', 'context:entries=0,compartments=0,pressure=defer'].

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0006.md 复制为 plan.md。 代码变更文件：src/discounts.py；代码回滚请用目标仓库的版本控制/审查归档。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0006.md to plan.md. Changed files: src/discounts.py; use target-repo VCS/review archive for code rollback.

## 2026-12-27T13:19:24+08:00 · step.start

**中文**：开始执行任务 T4（修改 src/shipping.py 的 shipping_fee(weight_g)：weight_g <= 1000 返回 0，超过 1000g 后每超出 500g（向上取整）加 500 分，负重量返回 0 分），当前 plan revision 8。

**English**: Started task T4 (修改 src/shipping.py 的 shipping_fee(weight_g)：weight_g <= 1000 返回 0，超过 1000g 后每超出 500g（向上取整）加 500 分，负重量返回 0 分); plan revision is 8.

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0007.md 复制为 plan.md。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0007.md to plan.md.

## 2026-12-27T13:19:25+08:00 · step.done

**中文**：任务 T4 完成，plan revision 9；evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_shipping.py', 'context:entries=0,compartments=0,pressure=defer']。

**English**: Task T4 completed; plan revision is 9; evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_shipping.py', 'context:entries=0,compartments=0,pressure=defer'].

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0008.md 复制为 plan.md。 代码变更文件：src/shipping.py；代码回滚请用目标仓库的版本控制/审查归档。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0008.md to plan.md. Changed files: src/shipping.py; use target-repo VCS/review archive for code rollback.

## 2026-12-27T13:19:25+08:00 · step.start

**中文**：开始执行任务 T5（修改 src/reports.py 的 summarize(rows) 返回 {"count": len(rows), "total": 所有 amount 之和}，空列表为 count=0,total=0），当前 plan revision 10。

**English**: Started task T5 (修改 src/reports.py 的 summarize(rows) 返回 {"count": len(rows), "total": 所有 amount 之和}，空列表为 count=0,total=0); plan revision is 10.

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0009.md 复制为 plan.md。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0009.md to plan.md.

## 2026-12-27T13:19:27+08:00 · step.done

**中文**：任务 T5 完成，plan revision 11；evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_reports.py', 'context:entries=0,compartments=0,pressure=defer']。

**English**: Task T5 completed; plan revision is 11; evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_reports.py', 'context:entries=0,compartments=0,pressure=defer'].

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0010.md 复制为 plan.md。 代码变更文件：src/reports.py；代码回滚请用目标仓库的版本控制/审查归档。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0010.md to plan.md. Changed files: src/reports.py; use target-repo VCS/review archive for code rollback.

## 2026-12-27T13:19:27+08:00 · step.start

**中文**：开始执行任务 T6（修改 src/validators.py 的 is_valid_sku(sku)：只接受恰为两个大写字母 + 连字符 + 3 位数字的字符串，返回 bool），当前 plan revision 12。

**English**: Started task T6 (修改 src/validators.py 的 is_valid_sku(sku)：只接受恰为两个大写字母 + 连字符 + 3 位数字的字符串，返回 bool); plan revision is 12.

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0011.md 复制为 plan.md。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0011.md to plan.md.

## 2026-12-27T13:19:37+08:00 · step.review

**中文**：任务 T6 的独立审查 verdict=PROCEED。

**English**: Independent review verdict=PROCEED for task T6.

**回滚提示（中文）**：没有更早的 plan 快照可恢复。

**Rollback (English)**: No earlier plan snapshot is available.

## 2026-12-27T13:19:37+08:00 · step.done

**中文**：任务 T6 完成，plan revision 13；evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_validators.py', 'context:entries=0,compartments=0,pressure=defer']。

**English**: Task T6 completed; plan revision is 13; evidence=['verify:PASS(1.000)', 'turns:1', 'calls:1', 'tests:tests/test_validators.py', 'context:entries=0,compartments=0,pressure=defer'].

**回滚提示（中文）**：恢复计划：把 plan.history/plan-r0012.md 复制为 plan.md。 代码变更文件：src/validators.py；代码回滚请用目标仓库的版本控制/审查归档。

**Rollback (English)**: To restore the plan, copy plan.history/plan-r0012.md to plan.md. Changed files: src/validators.py; use target-repo VCS/review archive for code rollback.
