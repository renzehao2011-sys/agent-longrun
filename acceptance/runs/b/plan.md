---
plan_id: P1
goal: 修复 src/report.py、src/shapes.py、src/pricing.py 中三个计算错误，使 tests/test_report.py、tests/test_shapes.py、tests/test_pricing.py
  全部通过且不修改测试。
done_when:
- tests/test_report.py 全部通过
- tests/test_shapes.py 全部通过
- tests/test_pricing.py 全部通过
- 未修改 tests/ 下任何文件
constraints:
- 不要修改 tests/ 下的测试文件
- 只修改三个源文件中与目标函数相关的逻辑
- 保持现有函数签名和返回结构不变
budget:
  rounds: 3
big_step: 分别修复三个源文件中的目标计算函数，并逐项通过对应测试文件验收
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 修复 src/report.py 中 finalize() 的净额计算：net 应为 gross - discount + tax
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_report.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  requirement_refs:
  - 问题1：finalize() 返回的 net 不对
  done_when: tests/test_report.py 全部通过
- id: T2
  title: 修复 src/shapes.py 中 total_perimeter()，返回所有形状 perimeter() 之和
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_shapes.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  requirement_refs:
  - 问题2：total_perimeter() 返回的值不对
  done_when: tests/test_shapes.py 全部通过
- id: T3
  title: 修复 src/pricing.py 中 total_bill() 的尖峰附加基数：peak 应按 base + service 计算
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_pricing.py
  evidence:
  - verify:PASS(1.000)
  - turns:1
  requirement_refs:
  - 问题3：total_bill() 返回的 total 不对；尖峰附加基数需包含服务费
  done_when: tests/test_pricing.py 全部通过
revision: 7
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_report.py | verify:PASS(1.000), turns:1 | 问题1：finalize() 返回的 net 不对 | tests/test_report.py 全部通过 | 修复 src/report.py 中 finalize() 的净额计算：net 应为 gross - discount + tax |
| T2 | done |  |  |  | pytest tests/test_shapes.py | verify:PASS(1.000), turns:1 | 问题2：total_perimeter() 返回的值不对 | tests/test_shapes.py 全部通过 | 修复 src/shapes.py 中 total_perimeter()，返回所有形状 perimeter() 之和 |
| T3 | done |  |  |  | pytest tests/test_pricing.py | verify:PASS(1.000), turns:1 | 问题3：total_bill() 返回的 total 不对；尖峰附加基数需包含服务费 | tests/test_pricing.py 全部通过 | 修复 src/pricing.py 中 total_bill() 的尖峰附加基数：peak 应按 base + service 计算 |
