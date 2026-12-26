---
plan_id: P1
goal: 分别修复 src/order.py 的 settle() 计税基数、src/access_log.py 的 error_rate() 错误状态筛选、src/task_queue.py
  的 next_delay() 指数退避首档延迟，使 tests/test_order.py、tests/test_access_log.py、tests/test_task_queue.py
  全部通过，且不修改测试文件与无关函数。
done_when:
- src/order.py 的 settle() 中仅 tax 计算行的入参改为『商品实付 + 运费』，即 after_coupon + shipping，其他函数与行不变；tests/test_order.py
  全部通过。
- src/access_log.py 的 error_rate() 中仅状态筛选行改为只统计 5xx，不统计 4xx；docstring 与 by_path()
  不变；tests/test_access_log.py 全部通过，尤其 test_error_rate_excludes_4xx 断言 error_rate(recs)
  == 33.33。
- src/task_queue.py 的 next_delay() 中仅 exp 计算行改为首次重试等待 BASE_DELAY_SEC（1.0 秒），并保留 MAX_DELAY_SEC
  封顶逻辑；其他函数不变；tests/test_task_queue.py 全部通过。
- 三个测试文件均未被修改。
constraints:
- 只允许修改 src/order.py、src/access_log.py、src/task_queue.py 中题目指定的单行逻辑，不修改测试文件。
- src/order.py 只改 settle() 里 tax 那一行的入参，不动其他函数。
- src/access_log.py 只改 error_rate() 里那一行筛选条件，不动 docstring，也不动 by_path()。
- src/task_queue.py 只改 next_delay() 里 exp 那一行，不动其他函数。
- executor 只做代码/文件修改，测试由每步 O3 gate 自动运行。
budget:
  rounds: 3
big_step: 完成三个独立单行修复，并让对应三个测试文件全部通过
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/order.py 的 settle() 中 tax 计算行，将计税基数改为商品实付 + 运费
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_order.py，确认全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_order.py
  requirement_refs:
  - D1
  done_when: src/order.py 的 settle() 中仅 tax 计算行的入参改为『商品实付 + 运费』，即 after_coupon + shipping，其他函数与行不变；tests/test_order.py
    全部通过。
- id: T2
  title: 修改 src/access_log.py 的 error_rate() 中状态筛选行，使错误率只统计 5xx
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_access_log.py，确认全部通过，尤其 test_error_rate_excludes_4xx
    断言 error_rate(recs) == 33.33
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_access_log.py
  requirement_refs:
  - D2
  done_when: src/access_log.py 的 error_rate() 中仅状态筛选行改为只统计 5xx，不统计 4xx；docstring 与
    by_path() 不变；tests/test_access_log.py 全部通过，尤其 test_error_rate_excludes_4xx 断言
    error_rate(recs) == 33.33。
- id: T3
  title: 修改 src/task_queue.py 的 next_delay() 中 exp 计算行，使首次重试等待 BASE_DELAY_SEC
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: 运行 pytest tests/test_task_queue.py，确认全部通过
  evidence:
  - verify:PASS(1.000)
  - turns:6
  - calls:6
  - tests:tests/test_task_queue.py
  requirement_refs:
  - D3
  done_when: src/task_queue.py 的 next_delay() 中仅 exp 计算行改为首次重试等待 BASE_DELAY_SEC（1.0
    秒），并保留 MAX_DELAY_SEC 封顶逻辑；其他函数不变；tests/test_task_queue.py 全部通过。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 运行 pytest tests/test_order.py，确认全部通过 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_order.py | D1 | src/order.py 的 settle() 中仅 tax 计算行的入参改为『商品实付 + 运费』，即 after_coupon + shipping，其他函数与行不变；tests/test_order.py 全部通过。 | 修改 src/order.py 的 settle() 中 tax 计算行，将计税基数改为商品实付 + 运费 |
| T2 | done |  |  |  | 运行 pytest tests/test_access_log.py，确认全部通过，尤其 test_error_rate_excludes_4xx 断言 error_rate(recs) == 33.33 | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_access_log.py | D2 | src/access_log.py 的 error_rate() 中仅状态筛选行改为只统计 5xx，不统计 4xx；docstring 与 by_path() 不变；tests/test_access_log.py 全部通过，尤其 test_error_rate_excludes_4xx 断言 error_rate(recs) == 33.33。 | 修改 src/access_log.py 的 error_rate() 中状态筛选行，使错误率只统计 5xx |
| T3 | done |  |  |  | 运行 pytest tests/test_task_queue.py，确认全部通过 | verify:PASS(1.000), turns:6, calls:6, tests:tests/test_task_queue.py | D3 | src/task_queue.py 的 next_delay() 中仅 exp 计算行改为首次重试等待 BASE_DELAY_SEC（1.0 秒），并保留 MAX_DELAY_SEC 封顶逻辑；其他函数不变；tests/test_task_queue.py 全部通过。 | 修改 src/task_queue.py 的 next_delay() 中 exp 计算行，使首次重试等待 BASE_DELAY_SEC |
