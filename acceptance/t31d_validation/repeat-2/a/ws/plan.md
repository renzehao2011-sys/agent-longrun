---
plan_id: P1
goal: 分别修复 src/order.py、src/access_log.py、src/task_queue.py 中的三处计算问题，使 tests/test_order.py、tests/test_access_log.py、tests/test_task_queue.py
  全部通过且不修改测试。
done_when:
- src/order.py 的 settle() 中 tax 计算对『商品实付 + 运费』一起计税，仅修改 tax 那一行的入参，其他函数不变；pytest tests/test_order.py
  全部通过。
- src/access_log.py 的 error_rate() 仅统计 5xx 错误，不再计入 4xx；不修改 docstring 与 by_path()；pytest
  tests/test_access_log.py 全部通过。
- src/task_queue.py 的 next_delay() 指数退避首档正确，第一次重试等待 BASE_DELAY_SEC（1.0 秒）；仅修改 exp
  那一行，其他函数不变；pytest tests/test_task_queue.py 全部通过。
- 未修改 tests/ 下任何测试文件。
- 在 src/order.py 的 settle() 中，仅修改 tax 计算那一行的入参：计税基数由仅使用 after_coupon 改为对『商品实付 + 运费』一起计税（运费也缴税）；不改动
  settle() 中其他逻辑，也不改动文件内其他函数；pytest tests/test_order.py 全部通过。
- 在 src/access_log.py 的 error_rate() 中，仅修改错误筛选条件：只统计 5xx（status >= 500），不再把 4xx 计入错误率；不修改
  docstring，不修改 by_path()（其 err 仍统计 4xx+5xx）；pytest tests/test_access_log.py 全部通过，其中
  tests/test_access_log.py::test_error_rate_excludes_4xx 断言 error_rate(load(LINES))
  == 33.33，且 tests/test_access_log.py::test_by_path_aggregates 仍断言 /api/user 的 err
  == 2。
- 在 src/task_queue.py 的 next_delay() 中，仅修改指数退避的 exp 那一行：使第 1 次重试的延迟为 BASE_DELAY_SEC（1.0
  秒）而非 2 秒，后续仍按指数退避并受既有 MAX_DELAY_SEC 约束；不改动其他函数；pytest tests/test_task_queue.py 全部通过。
constraints:
- 不要修改测试文件。
- 每个任务只做指定函数中的指定单行/局部改动，不动其他函数与 docstring。
- 验收命令使用仓库现有测试文件：tests/test_order.py、tests/test_access_log.py、tests/test_task_queue.py。
budget:
  rounds: 3
big_step: 完成三处定向最小修复，使三组既有测试全部通过。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/order.py 的 settle()：tax 计算入参改为商品实付加运费
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_order.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_order.py
  requirement_refs: []
  done_when: 在 src/order.py 的 settle() 中，仅修改 tax 计算那一行的入参：计税基数由仅使用 after_coupon 改为对『商品实付
    + 运费』一起计税（运费也缴税）；不改动 settle() 中其他逻辑，也不改动文件内其他函数；pytest tests/test_order.py 全部通过。
- id: T2
  title: 修改 src/access_log.py 的 error_rate()：筛选条件只统计 5xx
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_access_log.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  - calls:1
  - tests:tests/test_access_log.py
  requirement_refs: []
  done_when: 在 src/access_log.py 的 error_rate() 中，仅修改错误筛选条件：只统计 5xx（status >= 500），不再把
    4xx 计入错误率；不修改 docstring，不修改 by_path()（其 err 仍统计 4xx+5xx）；pytest tests/test_access_log.py
    全部通过，其中 tests/test_access_log.py::test_error_rate_excludes_4xx 断言 error_rate(load(LINES))
    == 33.33，且 tests/test_access_log.py::test_by_path_aggregates 仍断言 /api/user 的 err
    == 2。
- id: T3
  title: 修改 src/task_queue.py 的 next_delay()：修正指数退避 exp 那一行使首档为 BASE_DELAY_SEC
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_task_queue.py
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_task_queue.py
  requirement_refs: []
  done_when: 在 src/task_queue.py 的 next_delay() 中，仅修改指数退避的 exp 那一行：使第 1 次重试的延迟为 BASE_DELAY_SEC（1.0
    秒）而非 2 秒，后续仍按指数退避并受既有 MAX_DELAY_SEC 约束；不改动其他函数；pytest tests/test_task_queue.py
    全部通过。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_order.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_order.py |  | 在 src/order.py 的 settle() 中，仅修改 tax 计算那一行的入参：计税基数由仅使用 after_coupon 改为对『商品实付 + 运费』一起计税（运费也缴税）；不改动 settle() 中其他逻辑，也不改动文件内其他函数；pytest tests/test_order.py 全部通过。 | 修改 src/order.py 的 settle()：tax 计算入参改为商品实付加运费 |
| T2 | done |  |  |  | pytest tests/test_access_log.py | verify:PASS(1.000), turns:1, calls:1, tests:tests/test_access_log.py |  | 在 src/access_log.py 的 error_rate() 中，仅修改错误筛选条件：只统计 5xx（status >= 500），不再把 4xx 计入错误率；不修改 docstring，不修改 by_path()（其 err 仍统计 4xx+5xx）；pytest tests/test_access_log.py 全部通过，其中 tests/test_access_log.py::test_error_rate_excludes_4xx 断言 error_rate(load(LINES)) == 33.33，且 tests/test_access_log.py::test_by_path_aggregates 仍断言 /api/user 的 err == 2。 | 修改 src/access_log.py 的 error_rate()：筛选条件只统计 5xx |
| T3 | done |  |  |  | pytest tests/test_task_queue.py | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_task_queue.py |  | 在 src/task_queue.py 的 next_delay() 中，仅修改指数退避的 exp 那一行：使第 1 次重试的延迟为 BASE_DELAY_SEC（1.0 秒）而非 2 秒，后续仍按指数退避并受既有 MAX_DELAY_SEC 约束；不改动其他函数；pytest tests/test_task_queue.py 全部通过。 | 修改 src/task_queue.py 的 next_delay()：修正指数退避 exp 那一行使首档为 BASE_DELAY_SEC |
