---
plan_id: P1
goal: 在 agent-longrun 快照中完成 4 个真实任务：按用户给定验收修复 core/worker.py、core/llm.py、core/protocol.py、core/executor.py，并确保对应测试全部通过且测试文件保持未修改。
done_when:
- pytest tests/test_core_worker.py -q 通过。
- pytest tests/test_core_llm.py -q 通过。
- pytest tests/test_core_protocol.py -q 通过。
- pytest tests/test_core_executor_context.py -q 通过。
- 全部验收测试通过，且测试文件保持未修改。
- '核心验收保持原要求不变：修改前先 need: observe core/worker.py 与 tests/test_core_worker.py 各一次，再让函数替换接受模型给出的类内缩进方法源码并支持
  Class.method 目标；同时支持替换已存在的模块级/类级常量（如 HINT = ...），并补上对应行为。验证：pytest tests/test_core_worker.py
  -q。'
- '核心验收保持原要求不变：修改前先 need: observe core/llm.py 与 tests/test_core_llm.py 各一次，再让 provider
  响应带回 finish_reason 与 reasoning_tokens（含离线 stub），并把明文密钥检查改为按 token 边界匹配，避免 task-input
  等普通词误报；把分块读取中断等 http.client.HTTPException 也归为可重试 transport error。验证：pytest tests/test_core_llm.py
  -q。'
- '核心验收保持原要求不变：修改前先 need: observe core/protocol.py 与 tests/test_core_protocol.py 各一次，再更新
  PROTOCOL_HINT：补充模块级常量/变量的 mut 写法，并标明超过 150 行的 .py 禁止 replace。验证：pytest tests/test_core_protocol.py
  -q。'
- '核心验收保持原要求不变：修改前先 need: observe core/executor.py 与 tests/test_core_executor_context.py
  各一次，再在源码内容节选被截断时注明该文件完整内容需 need: observe。验证：pytest tests/test_core_executor_context.py
  -q。'
constraints:
- 只允许修改 core/worker.py、core/llm.py、core/protocol.py、core/executor.py。
- 禁止修改 tests/、system/、协议目录。
- 测试文件保持未修改。
- '每个任务修改前必须按该任务要求先完成对应 need: observe。'
- 每个任务只做必要的代码/文件修改，不单独安排只读或纯验证任务。
budget:
  rounds: 4
big_step: 依次完成 core/worker.py、core/llm.py、core/protocol.py、core/executor.py 四个文件的最小修改，并在每步由
  O3 gate 运行对应 pytest 验收。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: core/worker.py：函数替换与常量替换逻辑（支持类内缩进方法源码、Class.method 目标及模块级/类级常量）
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_worker.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_core_worker.py
  - context:entries=2,compartments=0,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: '核心验收保持原要求不变：修改前先 need: observe core/worker.py 与 tests/test_core_worker.py
    各一次，再让函数替换接受模型给出的类内缩进方法源码并支持 Class.method 目标；同时支持替换已存在的模块级/类级常量（如 HINT = ...），并补上对应行为。验证：pytest
    tests/test_core_worker.py -q。'
- id: T2
  title: core/llm.py：provider 响应字段 finish_reason/reasoning_tokens、明文密钥 token 边界检查及
    http.client.HTTPException 可重试分类
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_llm.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_core_llm.py
  - context:entries=4,compartments=0,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: '核心验收保持原要求不变：修改前先 need: observe core/llm.py 与 tests/test_core_llm.py
    各一次，再让 provider 响应带回 finish_reason 与 reasoning_tokens（含离线 stub），并把明文密钥检查改为按 token
    边界匹配，避免 task-input 等普通词误报；把分块读取中断等 http.client.HTTPException 也归为可重试 transport
    error。验证：pytest tests/test_core_llm.py -q。'
- id: T3
  title: core/protocol.py：PROTOCOL_HINT 更新模块级常量/变量 mut 写法并标明超过 150 行的 .py 禁止 replace
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_protocol.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:5
  - calls:5
  - tests:tests/test_core_protocol.py
  - context:entries=6,compartments=0,pressure=defer/defer/defer/defer/defer
  requirement_refs: []
  done_when: '核心验收保持原要求不变：修改前先 need: observe core/protocol.py 与 tests/test_core_protocol.py
    各一次，再更新 PROTOCOL_HINT：补充模块级常量/变量的 mut 写法，并标明超过 150 行的 .py 禁止 replace。验证：pytest
    tests/test_core_protocol.py -q。'
- id: T4
  title: 'core/executor.py：源码内容节选截断提示（注明完整内容需 need: observe）'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_executor_context.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:2
  - calls:2
  - tests:tests/test_core_executor_context.py
  - context:entries=8,compartments=1,historian=1,pressure=defer/defer
  requirement_refs: []
  done_when: '核心验收保持原要求不变：修改前先 need: observe core/executor.py 与 tests/test_core_executor_context.py
    各一次，再在源码内容节选被截断时注明该文件完整内容需 need: observe。验证：pytest tests/test_core_executor_context.py
    -q。'
revision: 9
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_core_worker.py -q | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_core_worker.py, context:entries=2,compartments=0,pressure=defer/defer/defer/defer |  | 核心验收保持原要求不变：修改前先 need: observe core/worker.py 与 tests/test_core_worker.py 各一次，再让函数替换接受模型给出的类内缩进方法源码并支持 Class.method 目标；同时支持替换已存在的模块级/类级常量（如 HINT = ...），并补上对应行为。验证：pytest tests/test_core_worker.py -q。 | core/worker.py：函数替换与常量替换逻辑（支持类内缩进方法源码、Class.method 目标及模块级/类级常量） |
| T2 | done |  |  |  | pytest tests/test_core_llm.py -q | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_core_llm.py, context:entries=4,compartments=0,pressure=defer/defer/defer/defer |  | 核心验收保持原要求不变：修改前先 need: observe core/llm.py 与 tests/test_core_llm.py 各一次，再让 provider 响应带回 finish_reason 与 reasoning_tokens（含离线 stub），并把明文密钥检查改为按 token 边界匹配，避免 task-input 等普通词误报；把分块读取中断等 http.client.HTTPException 也归为可重试 transport error。验证：pytest tests/test_core_llm.py -q。 | core/llm.py：provider 响应字段 finish_reason/reasoning_tokens、明文密钥 token 边界检查及 http.client.HTTPException 可重试分类 |
| T3 | done |  |  |  | pytest tests/test_core_protocol.py -q | verify:PASS(1.000), turns:5, calls:5, tests:tests/test_core_protocol.py, context:entries=6,compartments=0,pressure=defer/defer/defer/defer/defer |  | 核心验收保持原要求不变：修改前先 need: observe core/protocol.py 与 tests/test_core_protocol.py 各一次，再更新 PROTOCOL_HINT：补充模块级常量/变量的 mut 写法，并标明超过 150 行的 .py 禁止 replace。验证：pytest tests/test_core_protocol.py -q。 | core/protocol.py：PROTOCOL_HINT 更新模块级常量/变量 mut 写法并标明超过 150 行的 .py 禁止 replace |
| T4 | done |  |  |  | pytest tests/test_core_executor_context.py -q | verify:PASS(1.000), turns:2, calls:2, tests:tests/test_core_executor_context.py, context:entries=8,compartments=1,historian=1,pressure=defer/defer |  | 核心验收保持原要求不变：修改前先 need: observe core/executor.py 与 tests/test_core_executor_context.py 各一次，再在源码内容节选被截断时注明该文件完整内容需 need: observe。验证：pytest tests/test_core_executor_context.py -q。 | core/executor.py：源码内容节选截断提示（注明完整内容需 need: observe） |
