---
plan_id: P1
goal: 在不修改测试的前提下，分别修复 src/order.py、src/access_log.py、src/task_queue.py 中的三处计算逻辑，使
  tests/test_order.py、tests/test_access_log.py、tests/test_task_queue.py 全部通过。
done_when:
- src/order.py 的 settle() 仅将 tax 计算行入参从 after_coupon 改为 after_coupon + shipping，且
  tests/test_order.py 全部通过。
- src/access_log.py 的 error_rate() 仅将筛选条件改为只统计 5xx，docstring 与 by_path() 未改动，且 tests/test_access_log.py
  全部通过。
- src/task_queue.py 的 next_delay() 仅调整 exp 那一行，使第一次重试等待 BASE_DELAY_SEC（1 秒），且 tests/test_task_queue.py
  全部通过。
- 未修改 tests/ 下任何测试文件。
- 仅修改 src/order.py 中 settle() 内计算 tax 的那一行：将税额入参从 after_coupon 改为 after_coupon + shipping，使『商品实付
  + 运费』一起计税；不修改 settle() 的其他逻辑，也不修改其他函数；tests/test_order.py 全部通过且测试文件未被修改。
- 仅修改 src/access_log.py 中 error_rate() 内那一行状态码筛选条件：从包含 4xx 改为只统计 5xx；error_rate()
  的 docstring 保持不变，by_path() 保持不变且其 err 仍按 4xx+5xx 统计；其他函数不变；tests/test_access_log.py
  全部通过且测试文件未被修改。
- 仅修改 src/task_queue.py 中 next_delay() 内计算 exp 的那一行，使第一次重试的退避倍数为 1，即首次延迟等于 BASE_DELAY_SEC（1
  秒），不再多等一档；不修改 next_delay() 的其他逻辑及其他函数；tests/test_task_queue.py 全部通过且测试文件未被修改。
constraints:
- 不得修改 tests/test_order.py、tests/test_access_log.py、tests/test_task_queue.py。
- 每处修复只允许改动题目指定函数中的指定那一行，不顺手重构或改动其他函数。
- src/access_log.py 的 error_rate() docstring 与 by_path() 的 err（4xx+5xx 口径）必须保持不变。
- src/task_queue.py 的指数退避上限等其他逻辑保持不变。
budget:
  rounds: 3
big_step: 完成三处定点逻辑修复并跑通三个对应测试文件。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/order.py 的 settle() 中 tax 计算行入参为 after_coupon + shipping
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_order.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_order.py
  requirement_refs:
  - 问题1：settle() 税费按『商品实付 + 运费』计算
  done_when: 仅修改 src/order.py 中 settle() 内计算 tax 的那一行：将税额入参从 after_coupon 改为 after_coupon
    + shipping，使『商品实付 + 运费』一起计税；不修改 settle() 的其他逻辑，也不修改其他函数；tests/test_order.py 全部通过且测试文件未被修改。
- id: T2
  title: 修改 src/access_log.py 的 error_rate() 筛选条件为仅统计 5xx
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_access_log.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_access_log.py
  requirement_refs:
  - 问题2：error_rate() 只把 5xx 算系统错误，排除 4xx
  done_when: 仅修改 src/access_log.py 中 error_rate() 内那一行状态码筛选条件：从包含 4xx 改为只统计 5xx；error_rate()
    的 docstring 保持不变，by_path() 保持不变且其 err 仍按 4xx+5xx 统计；其他函数不变；tests/test_access_log.py
    全部通过且测试文件未被修改。
- id: T3
  title: 修改 src/task_queue.py 的 next_delay() 中 exp 行使首次重试等待 BASE_DELAY_SEC
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_task_queue.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_task_queue.py
  requirement_refs:
  - 问题3：next_delay() 指数退避首次重试应为 BASE_DELAY_SEC（1 秒）
  done_when: 仅修改 src/task_queue.py 中 next_delay() 内计算 exp 的那一行，使第一次重试的退避倍数为 1，即首次延迟等于
    BASE_DELAY_SEC（1 秒），不再多等一档；不修改 next_delay() 的其他逻辑及其他函数；tests/test_task_queue.py
    全部通过且测试文件未被修改。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_order.py -q | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_order.py | 问题1：settle() 税费按『商品实付 + 运费』计算 | 仅修改 src/order.py 中 settle() 内计算 tax 的那一行：将税额入参从 after_coupon 改为 after_coupon + shipping，使『商品实付 + 运费』一起计税；不修改 settle() 的其他逻辑，也不修改其他函数；tests/test_order.py 全部通过且测试文件未被修改。 | 修改 src/order.py 的 settle() 中 tax 计算行入参为 after_coupon + shipping |
| T2 | done |  |  |  | pytest tests/test_access_log.py -q | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_access_log.py | 问题2：error_rate() 只把 5xx 算系统错误，排除 4xx | 仅修改 src/access_log.py 中 error_rate() 内那一行状态码筛选条件：从包含 4xx 改为只统计 5xx；error_rate() 的 docstring 保持不变，by_path() 保持不变且其 err 仍按 4xx+5xx 统计；其他函数不变；tests/test_access_log.py 全部通过且测试文件未被修改。 | 修改 src/access_log.py 的 error_rate() 筛选条件为仅统计 5xx |
| T3 | done |  |  |  | pytest tests/test_task_queue.py -q | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_task_queue.py | 问题3：next_delay() 指数退避首次重试应为 BASE_DELAY_SEC（1 秒） | 仅修改 src/task_queue.py 中 next_delay() 内计算 exp 的那一行，使第一次重试的退避倍数为 1，即首次延迟等于 BASE_DELAY_SEC（1 秒），不再多等一档；不修改 next_delay() 的其他逻辑及其他函数；tests/test_task_queue.py 全部通过且测试文件未被修改。 | 修改 src/task_queue.py 的 next_delay() 中 exp 行使首次重试等待 BASE_DELAY_SEC |
