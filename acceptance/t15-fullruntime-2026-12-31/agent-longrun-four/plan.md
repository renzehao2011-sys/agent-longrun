---
plan_id: P1
goal: 在 agent-longrun 快照中完成 4 个真实任务：修复 core/worker.py 的类内缩进方法/Class.method 源码替换与常量替换、core/llm.py
  的 finish_reason/reasoning_tokens 与密钥 token 边界匹配及 HTTPException 可重试归类、core/protocol.py
  的 PROTOCOL_HINT 更新、core/executor.py 的源码节选截断提示；四个测试文件全部通过且测试文件未被修改。
done_when:
- pytest tests/test_core_worker.py -q 通过
- pytest tests/test_core_llm.py -q 通过
- pytest tests/test_core_protocol.py -q 通过
- pytest tests/test_core_executor_context.py -q 通过
- tests/ 下所有测试文件内容保持与修改前一致（未被修改）
constraints:
- 只允许修改 core/worker.py、core/llm.py、core/protocol.py、core/executor.py 四个文件
- 禁止修改 tests/、system/ 与协议目录下的任何文件
- '每个文件在首次修改前，必须先对对应源文件与该任务对应的测试文件各执行一次 need: observe（worker.py↔tests/test_core_worker.py；llm.py↔tests/test_core_llm.py；protocol.py↔tests/test_core_protocol.py；executor.py↔tests/test_core_executor_context.py）'
- 不得通过修改或删除测试来让验收通过
budget:
  rounds: 6
big_step: 完成四个核心文件的代码修改并通过各自对应的测试文件
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 'core/worker.py: 让函数替换逻辑（函数替换/apply 源码替换入口）接受模型给出的类内缩进方法源码并支持 Class.method
    目标，同时支持替换已存在的模块级/类级常量（如 HINT = ...）；修改前先 need: observe core/worker.py 与 tests/test_core_worker.py
    各一次'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_worker.py -q
  evidence:
  - pytest tests/test_core_worker.py -q
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_core_worker.py
  - context:entries=2,compartments=0,pressure=defer/defer/defer
  requirement_refs: []
  done_when: pytest tests/test_core_worker.py -q 通过
- id: T2
  title: 'core/llm.py: 让 provider 响应（含离线 stub 路径）带回 finish_reason 与 reasoning_tokens；把明文密钥检查改为按
    token 边界匹配以消除 task-input 等普通词误报；把分块读取中断等 http.client.HTTPException 归为可重试 transport
    error；修改前先 need: observe core/llm.py 与 tests/test_core_llm.py 各一次'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_llm.py -q
  evidence:
  - pytest tests/test_core_llm.py -q
  - verify:PASS(1.000)
  - turns:6
  - calls:6
  - tests:tests/test_core_llm.py
  - context:entries=4,compartments=0,pressure=defer/defer/defer/defer/defer/defer
  requirement_refs: []
  done_when: pytest tests/test_core_llm.py -q 通过
- id: T3
  title: 'core/protocol.py: 更新 PROTOCOL_HINT 文本，补充模块级常量/变量的 mut 写法说明，并标明超过 150 行的
    .py 文件禁止使用 replace；修改前先 need: observe core/protocol.py 与 tests/test_core_protocol.py
    各一次'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_protocol.py -q
  evidence:
  - pytest tests/test_core_protocol.py -q
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_core_protocol.py
  - context:entries=6,compartments=0,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: pytest tests/test_core_protocol.py -q 通过
- id: T4
  title: 'core/executor.py: 在源码内容节选（observe 返回的源码片段）被截断时注明该文件完整内容需 need: observe；修改前先
    need: observe core/executor.py 与 tests/test_core_executor_context.py 各一次'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_executor_context.py -q
  evidence:
  - pytest tests/test_core_executor_context.py -q
  - verify:PASS(1.000)
  - turns:2
  - calls:2
  - tests:tests/test_core_executor_context.py
  - context:entries=8,compartments=1,historian=1,pressure=defer/defer
  requirement_refs: []
  done_when: pytest tests/test_core_executor_context.py -q 通过
revision: 9
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_core_worker.py -q | pytest tests/test_core_worker.py -q, verify:PASS(1.000), turns:3, calls:3, tests:tests/test_core_worker.py, context:entries=2,compartments=0,pressure=defer/defer/defer |  | pytest tests/test_core_worker.py -q 通过 | core/worker.py: 让函数替换逻辑（函数替换/apply 源码替换入口）接受模型给出的类内缩进方法源码并支持 Class.method 目标，同时支持替换已存在的模块级/类级常量（如 HINT = ...）；修改前先 need: observe core/worker.py 与 tests/test_core_worker.py 各一次 |
| T2 | done |  |  |  | pytest tests/test_core_llm.py -q | pytest tests/test_core_llm.py -q, verify:PASS(1.000), turns:6, calls:6, tests:tests/test_core_llm.py, context:entries=4,compartments=0,pressure=defer/defer/defer/defer/defer/defer |  | pytest tests/test_core_llm.py -q 通过 | core/llm.py: 让 provider 响应（含离线 stub 路径）带回 finish_reason 与 reasoning_tokens；把明文密钥检查改为按 token 边界匹配以消除 task-input 等普通词误报；把分块读取中断等 http.client.HTTPException 归为可重试 transport error；修改前先 need: observe core/llm.py 与 tests/test_core_llm.py 各一次 |
| T3 | done |  |  |  | pytest tests/test_core_protocol.py -q | pytest tests/test_core_protocol.py -q, verify:PASS(1.000), turns:4, calls:4, tests:tests/test_core_protocol.py, context:entries=6,compartments=0,pressure=defer/defer/defer/defer |  | pytest tests/test_core_protocol.py -q 通过 | core/protocol.py: 更新 PROTOCOL_HINT 文本，补充模块级常量/变量的 mut 写法说明，并标明超过 150 行的 .py 文件禁止使用 replace；修改前先 need: observe core/protocol.py 与 tests/test_core_protocol.py 各一次 |
| T4 | done |  |  |  | pytest tests/test_core_executor_context.py -q | pytest tests/test_core_executor_context.py -q, verify:PASS(1.000), turns:2, calls:2, tests:tests/test_core_executor_context.py, context:entries=8,compartments=1,historian=1,pressure=defer/defer |  | pytest tests/test_core_executor_context.py -q 通过 | core/executor.py: 在源码内容节选（observe 返回的源码片段）被截断时注明该文件完整内容需 need: observe；修改前先 need: observe core/executor.py 与 tests/test_core_executor_context.py 各一次 |
