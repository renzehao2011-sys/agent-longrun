---
plan_id: P1
goal: 分别修正 src/order.py、src/access_log.py、src/task_queue.py 中指定的一行逻辑，使 tests/test_order.py、tests/test_access_log.py、tests/test_task_queue.py
  全部通过，且不修改测试与无关函数。
done_when:
- src/order.py 的 settle() 中 tax 计算改为对商品实付与运费之合计税，其他函数不变
- src/access_log.py 的 error_rate() 仅统计 5xx，docstring 与 by_path() 保持不变
- src/task_queue.py 的 next_delay() 第一次重试延迟为 BASE_DELAY_SEC（1 秒），其他函数不变
- pytest tests/test_order.py tests/test_access_log.py tests/test_task_queue.py 全部通过
- src/order.py 的 settle() 中仅 tax 计算入参改为对『商品实付 + 运费』计税，其他函数未改动，且 pytest tests/test_order.py
  通过。
- src/access_log.py 的 error_rate() 仅修改筛选条件，4xx 不计入错误率、仅 5xx 计入；docstring 与 by_path()
  保持不变，且 pytest tests/test_access_log.py 通过。
- src/task_queue.py 的 next_delay() 仅修改 exp 那一行，首次重试等待 BASE_DELAY_SEC（1 秒），其他函数未改动，且
  pytest tests/test_task_queue.py 通过。
constraints:
- 不得修改 tests/ 下任何测试文件
- 每个问题只修改题目指定函数中的指定一行逻辑，不重构、不调整无关函数
- access_log 的 error_rate() docstring 不得改动，by_path() 的 err 统计口径保持 4xx+5xx
- task_queue 的 next_delay() 仅调整 exp 那一行，使首次重试延迟为 BASE_DELAY_SEC
budget:
  rounds: 3
big_step: 完成三个彼此独立的单行逻辑修复，并分别通过对应单测文件验收。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修改 src/order.py 的 settle()：将 tax 计算入参改为商品实付与运费之和
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_order.py
  evidence:
  - src/order.py 中 settle() 的 tax 一行使用 after_coupon + shipping 作为计税基础
  - tests/test_order.py 全部通过
  - verify:PASS(1.000)
  - turns:1
  requirement_refs:
  - '1'
  done_when: src/order.py 的 settle() 中仅 tax 计算入参改为对『商品实付 + 运费』计税，其他函数未改动，且 pytest
    tests/test_order.py 通过。
- id: T2
  title: 修改 src/access_log.py 的 error_rate()：筛选条件仅统计 5xx
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_access_log.py
  evidence:
  - src/access_log.py 中 error_rate() 的状态筛选仅匹配 5xx
  - error_rate() docstring 与 by_path() 未改动
  - tests/test_access_log.py 全部通过
  - verify:PASS(1.000)
  - turns:1
  requirement_refs:
  - '2'
  done_when: src/access_log.py 的 error_rate() 仅修改筛选条件，4xx 不计入错误率、仅 5xx 计入；docstring
    与 by_path() 保持不变，且 pytest tests/test_access_log.py 通过。
- id: T3
  title: 修改 src/task_queue.py 的 next_delay()：修正 exp 计算使首次重试延迟为 BASE_DELAY_SEC
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_task_queue.py
  evidence:
  - src/task_queue.py 中 next_delay() 的 exp 一行使第一次重试延迟等于 BASE_DELAY_SEC
  - 其他函数未改动
  - tests/test_task_queue.py 全部通过
  - verify:PASS(1.000)
  - turns:2
  requirement_refs:
  - '3'
  done_when: src/task_queue.py 的 next_delay() 仅修改 exp 那一行，首次重试等待 BASE_DELAY_SEC（1
    秒），其他函数未改动，且 pytest tests/test_task_queue.py 通过。
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_order.py | src/order.py 中 settle() 的 tax 一行使用 after_coupon + shipping 作为计税基础, tests/test_order.py 全部通过, verify:PASS(1.000), turns:1 | 1 | src/order.py 的 settle() 中仅 tax 计算入参改为对『商品实付 + 运费』计税，其他函数未改动，且 pytest tests/test_order.py 通过。 | 修改 src/order.py 的 settle()：将 tax 计算入参改为商品实付与运费之和 |
| T2 | done |  |  |  | pytest tests/test_access_log.py | src/access_log.py 中 error_rate() 的状态筛选仅匹配 5xx, error_rate() docstring 与 by_path() 未改动, tests/test_access_log.py 全部通过, verify:PASS(1.000), turns:1 | 2 | src/access_log.py 的 error_rate() 仅修改筛选条件，4xx 不计入错误率、仅 5xx 计入；docstring 与 by_path() 保持不变，且 pytest tests/test_access_log.py 通过。 | 修改 src/access_log.py 的 error_rate()：筛选条件仅统计 5xx |
| T3 | done |  |  |  | pytest tests/test_task_queue.py | src/task_queue.py 中 next_delay() 的 exp 一行使第一次重试延迟等于 BASE_DELAY_SEC, 其他函数未改动, tests/test_task_queue.py 全部通过, verify:PASS(1.000), turns:2 | 3 | src/task_queue.py 的 next_delay() 仅修改 exp 那一行，首次重试等待 BASE_DELAY_SEC（1 秒），其他函数未改动，且 pytest tests/test_task_queue.py 通过。 | 修改 src/task_queue.py 的 next_delay()：修正 exp 计算使首次重试延迟为 BASE_DELAY_SEC |
