---
plan_id: P1
goal: 修复三个模块的边界计算错误：订单税基包含运费、访问日志错误率只统计 5xx、任务队列首次重试退避从 BASE_DELAY_SEC 起算；三个对应测试文件全部通过且不修改测试。
done_when:
- tests/test_order.py 全部通过，且 src/order.py 中仅 settle() 的 tax 计算行入参改为『商品实付 + 运费』。
- tests/test_access_log.py 全部通过，且 src/access_log.py 中 error_rate() 仅将 5xx 计为系统错误，4xx
  不计入；docstring 与 by_path 未改动。
- tests/test_task_queue.py 全部通过，且 src/task_queue.py 中 next_delay() 的指数退避首次重试等待 BASE_DELAY_SEC（1.0
  秒）。
- tests/ 下三个测试文件均未被修改。
- 在 src/order.py 的 settle() 中，仅修改计算 tax 的那一行入参：计税基数由 after_coupon 改为『商品实付 after_coupon
  + 运费』（金额相等即可，如 after_coupon + shipping），使运费也按 TAX_RATE 计税；settle() 其他逻辑以及其他函数（validate_coupons、apply_coupons、shipping_fee、member_discount
  等）保持不变；不修改 tests/test_order.py；tests/test_order.py 全部通过。
- 在 src/access_log.py 的 error_rate() 中，仅修改筛选状态码的那一行条件，使其只把 5xx（500 <= status < 600，或等价
  status // 100 == 5）计为错误，排除 4xx；error_rate() 的 docstring 保持不变；by_path() 保持不变（其 err
  仍统计 4xx+5xx）；不修改 tests/test_access_log.py；tests/test_access_log.py 全部通过，其中 test_error_rate_excludes_4xx
  断言 error_rate(load(LINES)) == 33.33。
- 在 src/task_queue.py 的 next_delay() 中，仅修改计算 exp 的那一行，使指数退避从 0 起算：第一次重试（attempts=1）返回
  BASE_DELAY_SEC（1.0 秒，即 BASE_DELAY_SEC * 2**0），后续重试按 2 倍递增并继续受 MAX_DELAY_SEC 上限约束；next_delay()
  其余逻辑以及其他函数、常量保持不变；不修改 tests/test_task_queue.py；tests/test_task_queue.py 全部通过。
constraints:
- 不得修改 tests/test_order.py、tests/test_access_log.py、tests/test_task_queue.py。
- 问题 1 只改 src/order.py 的 settle() 里 tax 那一行的入参，不改其他函数。
- 问题 2 只改 src/access_log.py 的 error_rate() 里筛选条件那一行，不改 docstring，也不改 by_path。
- 问题 3 只改 src/task_queue.py 的 next_delay() 里 exp 那一行，不改其他函数。
budget:
  rounds: 3
big_step: 完成三处单行修复并通过各自测试
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/order.py 的 settle()：tax 计算入参改为商品实付 + 运费
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_order.py，全部通过。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_order.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: 在 src/order.py 的 settle() 中，仅修改计算 tax 的那一行入参：计税基数由 after_coupon 改为『商品实付
    after_coupon + 运费』（金额相等即可，如 after_coupon + shipping），使运费也按 TAX_RATE 计税；settle()
    其他逻辑以及其他函数（validate_coupons、apply_coupons、shipping_fee、member_discount 等）保持不变；不修改
    tests/test_order.py；tests/test_order.py 全部通过。
- id: T2
  title: 修改 src/access_log.py 的 error_rate()：筛选条件仅统计 5xx 系统错误
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_access_log.py，全部通过。
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_access_log.py
  - context:entries=0,compartments=0,pressure=defer
  requirement_refs: []
  done_when: 在 src/access_log.py 的 error_rate() 中，仅修改筛选状态码的那一行条件，使其只把 5xx（500 <= status
    < 600，或等价 status // 100 == 5）计为错误，排除 4xx；error_rate() 的 docstring 保持不变；by_path()
    保持不变（其 err 仍统计 4xx+5xx）；不修改 tests/test_access_log.py；tests/test_access_log.py
    全部通过，其中 test_error_rate_excludes_4xx 断言 error_rate(load(LINES)) == 33.33。
- id: T3
  title: 修改 src/task_queue.py 的 next_delay()：exp 指数偏移使首次重试等待 BASE_DELAY_SEC
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_task_queue.py，全部通过。
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_task_queue.py
  - context:entries=1,compartments=0,pressure=defer/defer/defer
  requirement_refs: []
  done_when: 在 src/task_queue.py 的 next_delay() 中，仅修改计算 exp 的那一行，使指数退避从 0 起算：第一次重试（attempts=1）返回
    BASE_DELAY_SEC（1.0 秒，即 BASE_DELAY_SEC * 2**0），后续重试按 2 倍递增并继续受 MAX_DELAY_SEC 上限约束；next_delay()
    其余逻辑以及其他函数、常量保持不变；不修改 tests/test_task_queue.py；tests/test_task_queue.py 全部通过。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 pytest tests/test_order.py，全部通过。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_order.py, context:entries=0,compartments=0,pressure=defer |  | 在 src/order.py 的 settle() 中，仅修改计算 tax 的那一行入参：计税基数由 after_coupon 改为『商品实付 after_coupon + 运费』（金额相等即可，如 after_coupon + shipping），使运费也按 TAX_RATE 计税；settle() 其他逻辑以及其他函数（validate_coupons、apply_coupons、shipping_fee、member_discount 等）保持不变；不修改 tests/test_order.py；tests/test_order.py 全部通过。 | 修改 src/order.py 的 settle()：tax 计算入参改为商品实付 + 运费 |
| T2 | done |  |  |  | 运行 pytest tests/test_access_log.py，全部通过。 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_access_log.py, context:entries=0,compartments=0,pressure=defer |  | 在 src/access_log.py 的 error_rate() 中，仅修改筛选状态码的那一行条件，使其只把 5xx（500 <= status < 600，或等价 status // 100 == 5）计为错误，排除 4xx；error_rate() 的 docstring 保持不变；by_path() 保持不变（其 err 仍统计 4xx+5xx）；不修改 tests/test_access_log.py；tests/test_access_log.py 全部通过，其中 test_error_rate_excludes_4xx 断言 error_rate(load(LINES)) == 33.33。 | 修改 src/access_log.py 的 error_rate()：筛选条件仅统计 5xx 系统错误 |
| T3 | done |  |  |  | 运行 pytest tests/test_task_queue.py，全部通过。 | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_task_queue.py, context:entries=1,compartments=0,pressure=defer/defer/defer |  | 在 src/task_queue.py 的 next_delay() 中，仅修改计算 exp 的那一行，使指数退避从 0 起算：第一次重试（attempts=1）返回 BASE_DELAY_SEC（1.0 秒，即 BASE_DELAY_SEC * 2**0），后续重试按 2 倍递增并继续受 MAX_DELAY_SEC 上限约束；next_delay() 其余逻辑以及其他函数、常量保持不变；不修改 tests/test_task_queue.py；tests/test_task_queue.py 全部通过。 | 修改 src/task_queue.py 的 next_delay()：exp 指数偏移使首次重试等待 BASE_DELAY_SEC |
