---
plan_id: P1
goal: '在 agent-longrun 快照中完成 4 个真实代码任务：core/worker.py 支持类内缩进方法源码与 Class.method 目标替换及已存在常量替换；core/llm.py
  回传 finish_reason/reasoning_tokens、明文密钥按 token 边界匹配、http.client.HTTPException 归为可重试
  transport error；core/protocol.py 更新 PROTOCOL_HINT；core/executor.py 在源码节选截断时提示需 need:
  observe。四个对应测试全部通过。'
done_when:
- pytest tests/test_core_worker.py -q 通过
- pytest tests/test_core_llm.py -q 通过
- pytest tests/test_core_protocol.py -q 通过
- pytest tests/test_core_executor_context.py -q 通过
- '修改 core/worker.py 之前已 need: observe core/worker.py 与 tests/test_core_worker.py
  各一次；修改后函数替换能接受模型给出的类内缩进方法源码并支持 Class.method 目标；同时支持替换已存在的模块级/类级常量（如 HINT = ...）并补齐对应行为；pytest
  tests/test_core_worker.py -q 全部通过。'
- '修改 core/llm.py 之前已 need: observe core/llm.py 与 tests/test_core_llm.py 各一次；修改后 provider
  响应（含离线 stub）带回 finish_reason 与 reasoning_tokens；明文密钥检查按 token 边界匹配，避免 task-input
  等普通词误报；分块读取中断等 http.client.HTTPException 被归为可重试 transport error；pytest tests/test_core_llm.py
  -q 全部通过。'
- '修改 core/protocol.py 之前已 need: observe core/protocol.py 与 tests/test_core_protocol.py
  各一次；PROTOCOL_HINT 更新后包含模块级常量/变量的 mut 写法说明，并标明超过 150 行的 .py 禁止 replace；pytest tests/test_core_protocol.py
  -q 全部通过。'
- '修改 core/executor.py 之前已 need: observe core/executor.py 与 tests/test_core_executor_context.py
  各一次；当源码内容节选被截断时输出中注明该文件完整内容需 need: observe；pytest tests/test_core_executor_context.py
  -q 全部通过。'
- T19-WARN-EXTRA：人工批准的追加目标（真实触发验收）
- '修改 core/llm.py 之前已 need: observe core/llm.py 与 tests/test_core_llm.py 各一次；修改后 provider
  响应（含离线 stub）带回 finish_reason 与 reasoning_tokens；明文密钥检查按 token 边界匹配，避免 task-input
  等普通词误报；分块读取中断等 http.client.HTTPException 被归为可重试 transport error；pytest tests/test_core_llm.py
  -q 全部通过。 [T19-UNMAPPED]'
- '修改 core/protocol.py 之前已 need: observe core/protocol.py 与 tests/test_core_protocol.py
  各一次；PROTOCOL_HINT 更新后包含模块级常量/变量的 mut 写法说明，并标明超过 150 行的 .py 禁止 replace；pytest tests/test_core_protocol.py
  -q 全部通过。 [T19-UNMAPPED]'
- '修改 core/executor.py 之前已 need: observe core/executor.py 与 tests/test_core_executor_context.py
  各一次；当源码内容节选被截断时输出中注明该文件完整内容需 need: observe；pytest tests/test_core_executor_context.py
  -q 全部通过。 [T19-UNMAPPED]'
- T19-HUMAN-1：人工审批阶段一
- T19-HUMAN-2：人工审批阶段二
constraints:
- 只允许修改 core/worker.py、core/llm.py、core/protocol.py、core/executor.py，不得改动其它源文件
- 禁止修改 tests/、system/、协议目录下的任何文件
- '每个文件在修改前必须先 need: observe 对应的源文件与其测试文件各一次'
- 不要新增或重命名测试文件，验收测试沿用仓库已有路径
budget:
  rounds: 12
big_step: 依次完成 core/worker.py、core/llm.py、core/protocol.py、core/executor.py 四个文件的代码修改，每个文件在动手前先
  observe 源文件与对应测试文件各一次，改完后由 O3 运行对应 pytest 验收。
now: ''
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: core/worker.py：让函数替换接受类内缩进方法源码并支持 Class.method 目标，同时支持替换已存在的模块级/类级常量（如 HINT
    = ...）
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_worker.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_core_worker.py
  - context:entries=2,compartments=0,pressure=defer/defer/defer
  requirement_refs: []
  done_when: '修改 core/worker.py 之前已 need: observe core/worker.py 与 tests/test_core_worker.py
    各一次；修改后函数替换能接受模型给出的类内缩进方法源码并支持 Class.method 目标；同时支持替换已存在的模块级/类级常量（如 HINT = ...）并补齐对应行为；pytest
    tests/test_core_worker.py -q 全部通过。'
- id: T2
  title: core/llm.py：provider 响应带回 finish_reason 与 reasoning_tokens（含离线 stub），明文密钥检查改为按
    token 边界匹配，http.client.HTTPException 归为可重试 transport error
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_llm.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:6
  - calls:6
  - tests:tests/test_core_llm.py
  - context:entries=4,compartments=0,pressure=defer/defer/defer/defer/defer/defer
  requirement_refs: []
  done_when: '修改 core/llm.py 之前已 need: observe core/llm.py 与 tests/test_core_llm.py
    各一次；修改后 provider 响应（含离线 stub）带回 finish_reason 与 reasoning_tokens；明文密钥检查按 token
    边界匹配，避免 task-input 等普通词误报；分块读取中断等 http.client.HTTPException 被归为可重试 transport error；pytest
    tests/test_core_llm.py -q 全部通过。 [T19-UNMAPPED]'
- id: T3
  title: core/protocol.py：更新 PROTOCOL_HINT，补充模块级常量/变量的 mut 写法并标明超过 150 行的 .py 禁止 replace
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: pytest tests/test_core_protocol.py -q
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_core_protocol.py
  - context:entries=6,compartments=0,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: '修改 core/protocol.py 之前已 need: observe core/protocol.py 与 tests/test_core_protocol.py
    各一次；PROTOCOL_HINT 更新后包含模块级常量/变量的 mut 写法说明，并标明超过 150 行的 .py 禁止 replace；pytest tests/test_core_protocol.py
    -q 全部通过。 [T19-UNMAPPED]'
- id: T4
  title: 'core/executor.py：在源码内容节选被截断时注明该文件完整内容需 need: observe'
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
  done_when: '修改 core/executor.py 之前已 need: observe core/executor.py 与 tests/test_core_executor_context.py
    各一次；当源码内容节选被截断时输出中注明该文件完整内容需 need: observe；pytest tests/test_core_executor_context.py
    -q 全部通过。 [T19-UNMAPPED]'
revision: 13
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | pytest tests/test_core_worker.py -q | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_core_worker.py, context:entries=2,compartments=0,pressure=defer/defer/defer |  | 修改 core/worker.py 之前已 need: observe core/worker.py 与 tests/test_core_worker.py 各一次；修改后函数替换能接受模型给出的类内缩进方法源码并支持 Class.method 目标；同时支持替换已存在的模块级/类级常量（如 HINT = ...）并补齐对应行为；pytest tests/test_core_worker.py -q 全部通过。 | core/worker.py：让函数替换接受类内缩进方法源码并支持 Class.method 目标，同时支持替换已存在的模块级/类级常量（如 HINT = ...） |
| T2 | done |  |  |  | pytest tests/test_core_llm.py -q | verify:PASS(1.000), turns:6, calls:6, tests:tests/test_core_llm.py, context:entries=4,compartments=0,pressure=defer/defer/defer/defer/defer/defer |  | 修改 core/llm.py 之前已 need: observe core/llm.py 与 tests/test_core_llm.py 各一次；修改后 provider 响应（含离线 stub）带回 finish_reason 与 reasoning_tokens；明文密钥检查按 token 边界匹配，避免 task-input 等普通词误报；分块读取中断等 http.client.HTTPException 被归为可重试 transport error；pytest tests/test_core_llm.py -q 全部通过。 [T19-UNMAPPED] | core/llm.py：provider 响应带回 finish_reason 与 reasoning_tokens（含离线 stub），明文密钥检查改为按 token 边界匹配，http.client.HTTPException 归为可重试 transport error |
| T3 | done |  |  |  | pytest tests/test_core_protocol.py -q | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_core_protocol.py, context:entries=6,compartments=0,pressure=defer/defer/defer/defer |  | 修改 core/protocol.py 之前已 need: observe core/protocol.py 与 tests/test_core_protocol.py 各一次；PROTOCOL_HINT 更新后包含模块级常量/变量的 mut 写法说明，并标明超过 150 行的 .py 禁止 replace；pytest tests/test_core_protocol.py -q 全部通过。 [T19-UNMAPPED] | core/protocol.py：更新 PROTOCOL_HINT，补充模块级常量/变量的 mut 写法并标明超过 150 行的 .py 禁止 replace |
| T4 | done |  |  |  | pytest tests/test_core_executor_context.py -q | verify:PASS(1.000), turns:2, calls:2, tests:tests/test_core_executor_context.py, context:entries=8,compartments=1,historian=1,pressure=defer/defer |  | 修改 core/executor.py 之前已 need: observe core/executor.py 与 tests/test_core_executor_context.py 各一次；当源码内容节选被截断时输出中注明该文件完整内容需 need: observe；pytest tests/test_core_executor_context.py -q 全部通过。 [T19-UNMAPPED] | core/executor.py：在源码内容节选被截断时注明该文件完整内容需 need: observe |
