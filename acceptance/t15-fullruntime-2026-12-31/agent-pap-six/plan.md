---
plan_id: P1
goal: 在 agent-pap 旧版本快照中完成 6 个真实修复任务：实现 select_tools 核心选择、tool_prune 三条件实验、executor
  mandate allowlist、compiler 风险误判修复、envelope 分区/报告校验、run_task HINT 模板，并使所有指定测试通过且测试文件未修改。
done_when:
- pytest tests/test_select_tools.py -q 通过
- pytest tests/test_tool_prune_recheck.py -q 通过
- pytest tests/test_allowlist_scope.py -q 通过
- pytest tests/test_compiler_risk_false_positive.py -q 通过
- pytest tests/test_envelope.py tests/test_envelope_report.py -q 通过
- pytest tests/test_run_task.py -q 通过
- tests/、system/、protocol/ 下的文件保持未修改
- 修改前已 observe pap/select_tools.py 与 tests/test_select_tools.py 各一次；实现 CORE_TOOLS
  与 select_with_core(task, tools, limit=None, core=CORE_TOOLS)，其中核心 observe/act/verify
  永不丢，limit 是总上限，limit=0 只保留核心；pytest tests/test_select_tools.py -q 通过。
- 修改前已 observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py 各一次；实现
  condition_tools/condition_block/run/main 三条件，并生成 experiments/results/tool_prune_recheck.json；pytest
  tests/test_tool_prune_recheck.py -q 通过。
- 修改前已 observe tests/test_allowlist_scope.py 一次；Worker 支持 mandate allowlist，allowlist
  加入可写范围且 denylist 仍优先；pytest tests/test_allowlist_scope.py -q 通过。
- 修改前已 observe tests/test_compiler_risk_false_positive.py 一次；compile_intent 不把代码标识或否定句误判为
  verify/删除；pytest tests/test_compiler_risk_false_positive.py -q 通过。
- 修改前已 observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py
  各一次；envelope 分区顺序必须 META/DELTA/NOTE；报告四字段必须成组完整且 parse 回读保留；代码块在 NOTE 后不算 NOTE 内容；NOTE
  超 120 字拒绝；pytest tests/test_envelope.py tests/test_envelope_report.py -q 通过。
- 修改前已 observe pap/run_task.py 与 tests/test_run_task.py 各一次；v_lean 输出的 HINT 补上七行 META
  字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板；pytest tests/test_run_task.py
  -q 通过。
constraints:
- 只允许修改 pap/select_tools.py、experiments/tool_prune.py、pap/executor.py、pap/compiler.py、pap/envelope.py、pap/run_task.py，禁止修改
  tests/、system/、protocol/
- '每个修改任务必须先按要求 need: observe 指定文件，再做代码修改'
- 测试由每步 O3 gate 自动运行；不得为了让测试通过而修改测试文件
- experiments/results/tool_prune_recheck.json 作为 experiments/tool_prune.py 的运行产物生成
budget:
  rounds: 6
big_step: 完成 6 个文件的定向修复并通过各自验收测试
now: T4
next:
- T2
- T3
blocked: []
parked: []
tasks:
- id: T1
  title: 'pap/select_tools.py：先 need: observe pap/select_tools.py 与 tests/test_select_tools.py
    各一次，再实现 CORE_TOOLS 与 select_with_core(task, tools, limit=None, core=CORE_TOOLS)'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe pap/select_tools.py 与 tests/test_select_tools.py 各一次，再运行
    pytest tests/test_select_tools.py -q'
  evidence:
  - pap/select_tools.py
  - tests/test_select_tools.py
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_select_tools.py
  - context:entries=2,compartments=0,pressure=defer/defer/defer
  requirement_refs: []
  done_when: 修改前已 observe pap/select_tools.py 与 tests/test_select_tools.py 各一次；实现
    CORE_TOOLS 与 select_with_core(task, tools, limit=None, core=CORE_TOOLS)，其中核心 observe/act/verify
    永不丢，limit 是总上限，limit=0 只保留核心；pytest tests/test_select_tools.py -q 通过。
- id: T2
  title: 'experiments/tool_prune.py：先 need: observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py
    各一次，再实现 condition_tools/condition_block/run/main 三条件并写 experiments/results/tool_prune_recheck.json'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py
    各一次，再运行 pytest tests/test_tool_prune_recheck.py -q'
  evidence:
  - experiments/tool_prune.py
  - tests/test_tool_prune_recheck.py
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_tool_prune_recheck.py
  - context:entries=4,compartments=0,pressure=defer/defer/defer
  requirement_refs: []
  done_when: 修改前已 observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py
    各一次；实现 condition_tools/condition_block/run/main 三条件，并生成 experiments/results/tool_prune_recheck.json；pytest
    tests/test_tool_prune_recheck.py -q 通过。
- id: T3
  title: 'pap/executor.py 的 Worker：先 need: observe tests/test_allowlist_scope.py 一次，支持
    mandate allowlist（allowlist 加入可写范围，denylist 仍优先）'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe tests/test_allowlist_scope.py 一次，再运行 pytest tests/test_allowlist_scope.py
    -q'
  evidence:
  - tests/test_allowlist_scope.py
  - verify:PASS(1.000)
  - turns:2
  - calls:2
  - tests:tests/test_allowlist_scope.py
  - context:entries=5,compartments=0,pressure=defer/defer
  requirement_refs: []
  done_when: 修改前已 observe tests/test_allowlist_scope.py 一次；Worker 支持 mandate allowlist，allowlist
    加入可写范围且 denylist 仍优先；pytest tests/test_allowlist_scope.py -q 通过。
- id: T4
  title: 'pap/compiler.py 的 compile_intent：先 need: observe tests/test_compiler_risk_false_positive.py
    一次，修复代码标识/否定句不得误判为 verify/删除'
  status: active
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe tests/test_compiler_risk_false_positive.py 一次，再运行 pytest
    tests/test_compiler_risk_false_positive.py -q'
  evidence:
  - tests/test_compiler_risk_false_positive.py
  requirement_refs: []
  done_when: 修改前已 observe tests/test_compiler_risk_false_positive.py 一次；compile_intent
    不把代码标识或否定句误判为 verify/删除；pytest tests/test_compiler_risk_false_positive.py -q 通过。
- id: T5
  title: 'pap/envelope.py：先 need: observe pap/envelope.py、tests/test_envelope.py 与
    tests/test_envelope_report.py 各一次，再修复 envelope 校验（分区顺序、报告四字段、NOTE 代码块与 120 字上限）'
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py
    各一次，再运行 pytest tests/test_envelope.py tests/test_envelope_report.py -q'
  evidence:
  - pap/envelope.py
  - tests/test_envelope.py
  - tests/test_envelope_report.py
  requirement_refs: []
  done_when: 修改前已 observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py
    各一次；envelope 分区顺序必须 META/DELTA/NOTE；报告四字段必须成组完整且 parse 回读保留；代码块在 NOTE 后不算 NOTE
    内容；NOTE 超 120 字拒绝；pytest tests/test_envelope.py tests/test_envelope_report.py
    -q 通过。
- id: T6
  title: 'pap/run_task.py 的 HINT：先 need: observe pap/run_task.py 与 tests/test_run_task.py
    各一次，再给 v_lean 输出补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板'
  status: pending
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe pap/run_task.py 与 tests/test_run_task.py 各一次，再运行 pytest
    tests/test_run_task.py -q'
  evidence:
  - pap/run_task.py
  - tests/test_run_task.py
  requirement_refs: []
  done_when: 修改前已 observe pap/run_task.py 与 tests/test_run_task.py 各一次；v_lean 输出的
    HINT 补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板；pytest
    tests/test_run_task.py -q 通过。
revision: 8
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 先 need: observe pap/select_tools.py 与 tests/test_select_tools.py 各一次，再运行 pytest tests/test_select_tools.py -q | pap/select_tools.py, tests/test_select_tools.py, verify:PASS(1.000), turns:3, calls:3, tests:tests/test_select_tools.py, context:entries=2,compartments=0,pressure=defer/defer/defer |  | 修改前已 observe pap/select_tools.py 与 tests/test_select_tools.py 各一次；实现 CORE_TOOLS 与 select_with_core(task, tools, limit=None, core=CORE_TOOLS)，其中核心 observe/act/verify 永不丢，limit 是总上限，limit=0 只保留核心；pytest tests/test_select_tools.py -q 通过。 | pap/select_tools.py：先 need: observe pap/select_tools.py 与 tests/test_select_tools.py 各一次，再实现 CORE_TOOLS 与 select_with_core(task, tools, limit=None, core=CORE_TOOLS) |
| T2 | done |  |  |  | 先 need: observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py 各一次，再运行 pytest tests/test_tool_prune_recheck.py -q | experiments/tool_prune.py, tests/test_tool_prune_recheck.py, verify:PASS(1.000), turns:3, calls:3, tests:tests/test_tool_prune_recheck.py, context:entries=4,compartments=0,pressure=defer/defer/defer |  | 修改前已 observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py 各一次；实现 condition_tools/condition_block/run/main 三条件，并生成 experiments/results/tool_prune_recheck.json；pytest tests/test_tool_prune_recheck.py -q 通过。 | experiments/tool_prune.py：先 need: observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py 各一次，再实现 condition_tools/condition_block/run/main 三条件并写 experiments/results/tool_prune_recheck.json |
| T3 | done |  |  |  | 先 need: observe tests/test_allowlist_scope.py 一次，再运行 pytest tests/test_allowlist_scope.py -q | tests/test_allowlist_scope.py, verify:PASS(1.000), turns:2, calls:2, tests:tests/test_allowlist_scope.py, context:entries=5,compartments=0,pressure=defer/defer |  | 修改前已 observe tests/test_allowlist_scope.py 一次；Worker 支持 mandate allowlist，allowlist 加入可写范围且 denylist 仍优先；pytest tests/test_allowlist_scope.py -q 通过。 | pap/executor.py 的 Worker：先 need: observe tests/test_allowlist_scope.py 一次，支持 mandate allowlist（allowlist 加入可写范围，denylist 仍优先） |
| T4 | active |  |  |  | 先 need: observe tests/test_compiler_risk_false_positive.py 一次，再运行 pytest tests/test_compiler_risk_false_positive.py -q | tests/test_compiler_risk_false_positive.py |  | 修改前已 observe tests/test_compiler_risk_false_positive.py 一次；compile_intent 不把代码标识或否定句误判为 verify/删除；pytest tests/test_compiler_risk_false_positive.py -q 通过。 | pap/compiler.py 的 compile_intent：先 need: observe tests/test_compiler_risk_false_positive.py 一次，修复代码标识/否定句不得误判为 verify/删除 |
| T5 | pending |  |  |  | 先 need: observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py 各一次，再运行 pytest tests/test_envelope.py tests/test_envelope_report.py -q | pap/envelope.py, tests/test_envelope.py, tests/test_envelope_report.py |  | 修改前已 observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py 各一次；envelope 分区顺序必须 META/DELTA/NOTE；报告四字段必须成组完整且 parse 回读保留；代码块在 NOTE 后不算 NOTE 内容；NOTE 超 120 字拒绝；pytest tests/test_envelope.py tests/test_envelope_report.py -q 通过。 | pap/envelope.py：先 need: observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py 各一次，再修复 envelope 校验（分区顺序、报告四字段、NOTE 代码块与 120 字上限） |
| T6 | pending |  |  |  | 先 need: observe pap/run_task.py 与 tests/test_run_task.py 各一次，再运行 pytest tests/test_run_task.py -q | pap/run_task.py, tests/test_run_task.py |  | 修改前已 observe pap/run_task.py 与 tests/test_run_task.py 各一次；v_lean 输出的 HINT 补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板；pytest tests/test_run_task.py -q 通过。 | pap/run_task.py 的 HINT：先 need: observe pap/run_task.py 与 tests/test_run_task.py 各一次，再给 v_lean 输出补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板 |
