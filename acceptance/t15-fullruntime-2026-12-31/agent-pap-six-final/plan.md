---
plan_id: P1
goal: 在旧版本 agent-pap 快照中仅修改允许的源文件，完成 6 个修复任务，并使对应 pytest 测试全部通过且测试文件保持未修改。
done_when:
- pap/select_tools.py 实现 CORE_TOOLS 与 select_with_core，pytest tests/test_select_tools.py
  -q 通过
- experiments/tool_prune.py 实现三条件并生成 experiments/results/tool_prune_recheck.json，pytest
  tests/test_tool_prune_recheck.py -q 通过
- pap/executor.py 的 Worker 支持 mandate allowlist，pytest tests/test_allowlist_scope.py
  -q 通过
- pap/compiler.py 的 compile_intent 与 _risk_safe 修复误判和否定保护，pytest tests/test_compiler_risk_false_positive.py
  -q 通过
- pap/envelope.py 修复分区顺序、报告四字段回读、代码块与 NOTE 超长校验，pytest tests/test_envelope.py tests/test_envelope_report.py
  -q 通过
- pap/run_task.py 的 v_lean HINT 补齐七行 META 字段模板与三区模板，pytest tests/test_run_task.py
  -q 通过
- pap/select_tools.py 定义 CORE_TOOLS 和 select_with_core(task, tools, limit=None, core=CORE_TOOLS)；核心
  observe/act/verify 永不丢；limit 是总上限；limit=0 只保留核心；pytest tests/test_select_tools.py
  -q 通过。
- experiments/tool_prune.py 实现 condition_tools、condition_block、run、main 三条件流程，并写出
  experiments/results/tool_prune_recheck.json；pytest tests/test_tool_prune_recheck.py
  -q 通过。
- pap/executor.py 的 Worker 支持 mandate allowlist（allowlist 加入可写范围，denylist 仍优先）；pytest
  tests/test_allowlist_scope.py -q 通过。
- pap/compiler.py 的 compile_intent 修复后：引号/反引号里的 verify、L2 词以及 verify=True/verify=False
  等关键字参数不得误判为 verify/删除；否定句保护同时覆盖 verify 和删除两侧（不用验证/不要跑测试不得判 verify；否定词后若出现新的动作词、“而是/但/然后/再”或句点，旧否定失效，不能把“不要删
  A 而是删除 src/b.py”漏判成 L1）；_risk_safe 也先剔除引号/反引号代码；旧 _intent/_risk 与 compile_intent
  使用同一口径（或删除未使用的旧函数）；pytest tests/test_compiler_risk_false_positive.py -q 全部通过。
- pap/envelope.py 的 envelope 校验满足：分区顺序必须为 META/DELTA/NOTE；报告四字段必须成组完整且 parse 回读保留；代码块在
  NOTE 后不算 NOTE 内容；NOTE 超过 120 字拒绝；pytest tests/test_envelope.py tests/test_envelope_report.py
  -q 通过。
- pap/run_task.py 给 v_lean 输出补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板；pytest
  tests/test_run_task.py -q 通过。
constraints:
- 只允许修改 pap/select_tools.py、experiments/tool_prune.py、pap/executor.py、pap/compiler.py、pap/envelope.py、pap/run_task.py，以及任务要求的
  experiments/results/tool_prune_recheck.json
- 禁止修改 tests/、system/、protocol/
- 测试文件必须保持未修改
- '每个任务修改前必须按任务描述先 need: observe 指定文件各一次'
budget:
  rounds: 12
big_step: 逐文件修复 6 个模块并分别通过对应 pytest 验收
now: ''
next:
- T1
- T2
blocked: []
parked: []
tasks:
- id: T1
  title: pap/select_tools.py：实现 CORE_TOOLS 与 select_with_core(task, tools, limit=None,
    core=CORE_TOOLS)
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe pap/select_tools.py 与 tests/test_select_tools.py 各一次；修改后运行
    pytest tests/test_select_tools.py -q'
  evidence:
  - verify:PASS(1.000)
  - turns:2
  - calls:2
  - tests:tests/test_select_tools.py
  - context:entries=2,compartments=0,pressure=defer/defer
  requirement_refs: []
  done_when: pap/select_tools.py 定义 CORE_TOOLS 和 select_with_core(task, tools, limit=None,
    core=CORE_TOOLS)；核心 observe/act/verify 永不丢；limit 是总上限；limit=0 只保留核心；pytest tests/test_select_tools.py
    -q 通过。
- id: T2
  title: experiments/tool_prune.py：实现 condition_tools/condition_block/run/main 三条件并写入
    experiments/results/tool_prune_recheck.json
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py
    各一次；修改后运行 pytest tests/test_tool_prune_recheck.py -q'
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_tool_prune_recheck.py
  - context:entries=4,compartments=0,pressure=defer/defer/defer
  requirement_refs: []
  done_when: experiments/tool_prune.py 实现 condition_tools、condition_block、run、main
    三条件流程，并写出 experiments/results/tool_prune_recheck.json；pytest tests/test_tool_prune_recheck.py
    -q 通过。
- id: T3
  title: 'pap/executor.py 的 Worker：修改前先 need: observe pap/executor.py 与 tests/test_allowlist_scope.py
    各一次，支持 mandate allowlist（allowlist 加入可写范围，denylist 仍优先）；所有写路径（act/replace_function/set_docstring）都必须先经过
    _allowed，allowlist 不含目标或 denylist 命中时抛 PermissionError 且文件不变。'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe tests/test_allowlist_scope.py 一次；修改后运行 pytest tests/test_allowlist_scope.py
    -q'
  evidence:
  - verify:PASS(1.000)
  - turns:2
  - calls:2
  - tests:tests/test_allowlist_scope.py
  - context:entries=15,compartments=1,pressure=defer/defer
  requirement_refs: []
  done_when: pap/executor.py 的 Worker 支持 mandate allowlist（allowlist 加入可写范围，denylist
    仍优先）；pytest tests/test_allowlist_scope.py -q 通过。
- id: T4
  title: pap/compiler.py：修复 compile_intent 与 _risk_safe 的代码标识/否定保护误判
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe pap/compiler.py 与 tests/test_compiler_risk_false_positive.py
    各一次；修改后运行 pytest tests/test_compiler_risk_false_positive.py -q'
  evidence:
  - verify:PASS(1.000)
  - turns:4
  - calls:4
  - tests:tests/test_compiler_risk_false_positive.py
  - context:entries=7,compartments=0,pressure=defer/defer/defer/defer
  requirement_refs: []
  done_when: pap/compiler.py 的 compile_intent 修复后：引号/反引号里的 verify、L2 词以及 verify=True/verify=False
    等关键字参数不得误判为 verify/删除；否定句保护同时覆盖 verify 和删除两侧（不用验证/不要跑测试不得判 verify；否定词后若出现新的动作词、“而是/但/然后/再”或句点，旧否定失效，不能把“不要删
    A 而是删除 src/b.py”漏判成 L1）；_risk_safe 也先剔除引号/反引号代码；旧 _intent/_risk 与 compile_intent
    使用同一口径（或删除未使用的旧函数）；pytest tests/test_compiler_risk_false_positive.py -q 全部通过。
- id: T5
  title: 'pap/envelope.py：先 need: observe pap/envelope.py、tests/test_envelope.py 与
    tests/test_envelope_report.py 各一次，再修复 envelope 校验（分区顺序、报告四字段、NOTE 代码块与 120 字上限）。要求：不要用
    emit 首次调用时的 monkey-patch 替换 parse/check；报告四字段回读与成组校验、分区顺序、NOTE≤120、代码块在 NOTE 后不算
    NOTE 必须直接落在模块级 parse/check；保留原 check 的 META 行数 7..11/字段顺序校验和 E_EMPTY_OK 检查；split_zones/check
    共用同一 NOTE 截断口径。'
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py
    各一次；修改后运行 pytest tests/test_envelope.py tests/test_envelope_report.py -q'
  evidence:
  - verify:PASS(1.000)
  - turns:8
  - calls:8
  - tests:tests/test_envelope.py,tests/test_envelope_report.py
  - context:entries=11,compartments=1,pressure=defer/defer/defer/defer/defer/defer/defer/defer
  requirement_refs: []
  done_when: pap/envelope.py 的 envelope 校验满足：分区顺序必须为 META/DELTA/NOTE；报告四字段必须成组完整且
    parse 回读保留；代码块在 NOTE 后不算 NOTE 内容；NOTE 超过 120 字拒绝；pytest tests/test_envelope.py
    tests/test_envelope_report.py -q 通过。
- id: T6
  title: pap/run_task.py：为 v_lean HINT 补齐七行 META 字段模板与三区模板
  status: done
  parent: ''
  hard_deps: []
  soft_deps: []
  verify: '先 need: observe pap/run_task.py 与 tests/test_run_task.py 各一次；修改后运行 pytest
    tests/test_run_task.py -q'
  evidence:
  - verify:PASS(1.000)
  - turns:3
  - calls:3
  - tests:tests/test_run_task.py
  - context:entries=13,compartments=1,pressure=defer/defer/defer
  requirement_refs: []
  done_when: pap/run_task.py 给 v_lean 输出补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板；pytest
    tests/test_run_task.py -q 通过。
revision: 17
state_version: plan-v1
---
## Tasks

> 状态以 front matter 为准；本表由 plan_state.render_plan 生成。

| id | status | parent | hard_deps | soft_deps | verify | evidence | requirement_refs | done_when | title |
|---|---|---|---|---|---|---|---|---|---|
| T1 | done |  |  |  | 先 need: observe pap/select_tools.py 与 tests/test_select_tools.py 各一次；修改后运行 pytest tests/test_select_tools.py -q | verify:PASS(1.000), turns:2, calls:2, tests:tests/test_select_tools.py, context:entries=2,compartments=0,pressure=defer/defer |  | pap/select_tools.py 定义 CORE_TOOLS 和 select_with_core(task, tools, limit=None, core=CORE_TOOLS)；核心 observe/act/verify 永不丢；limit 是总上限；limit=0 只保留核心；pytest tests/test_select_tools.py -q 通过。 | pap/select_tools.py：实现 CORE_TOOLS 与 select_with_core(task, tools, limit=None, core=CORE_TOOLS) |
| T2 | done |  |  |  | 先 need: observe experiments/tool_prune.py 与 tests/test_tool_prune_recheck.py 各一次；修改后运行 pytest tests/test_tool_prune_recheck.py -q | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_tool_prune_recheck.py, context:entries=4,compartments=0,pressure=defer/defer/defer |  | experiments/tool_prune.py 实现 condition_tools、condition_block、run、main 三条件流程，并写出 experiments/results/tool_prune_recheck.json；pytest tests/test_tool_prune_recheck.py -q 通过。 | experiments/tool_prune.py：实现 condition_tools/condition_block/run/main 三条件并写入 experiments/results/tool_prune_recheck.json |
| T3 | done |  |  |  | 先 need: observe tests/test_allowlist_scope.py 一次；修改后运行 pytest tests/test_allowlist_scope.py -q | verify:PASS(1.000), turns:2, calls:2, tests:tests/test_allowlist_scope.py, context:entries=15,compartments=1,pressure=defer/defer |  | pap/executor.py 的 Worker 支持 mandate allowlist（allowlist 加入可写范围，denylist 仍优先）；pytest tests/test_allowlist_scope.py -q 通过。 | pap/executor.py 的 Worker：修改前先 need: observe pap/executor.py 与 tests/test_allowlist_scope.py 各一次，支持 mandate allowlist（allowlist 加入可写范围，denylist 仍优先）；所有写路径（act/replace_function/set_docstring）都必须先经过 _allowed，allowlist 不含目标或 denylist 命中时抛 PermissionError 且文件不变。 |
| T4 | done |  |  |  | 先 need: observe pap/compiler.py 与 tests/test_compiler_risk_false_positive.py 各一次；修改后运行 pytest tests/test_compiler_risk_false_positive.py -q | verify:PASS(1.000), turns:4, calls:4, tests:tests/test_compiler_risk_false_positive.py, context:entries=7,compartments=0,pressure=defer/defer/defer/defer |  | pap/compiler.py 的 compile_intent 修复后：引号/反引号里的 verify、L2 词以及 verify=True/verify=False 等关键字参数不得误判为 verify/删除；否定句保护同时覆盖 verify 和删除两侧（不用验证/不要跑测试不得判 verify；否定词后若出现新的动作词、“而是/但/然后/再”或句点，旧否定失效，不能把“不要删 A 而是删除 src/b.py”漏判成 L1）；_risk_safe 也先剔除引号/反引号代码；旧 _intent/_risk 与 compile_intent 使用同一口径（或删除未使用的旧函数）；pytest tests/test_compiler_risk_false_positive.py -q 全部通过。 | pap/compiler.py：修复 compile_intent 与 _risk_safe 的代码标识/否定保护误判 |
| T5 | done |  |  |  | 先 need: observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py 各一次；修改后运行 pytest tests/test_envelope.py tests/test_envelope_report.py -q | verify:PASS(1.000), turns:8, calls:8, tests:tests/test_envelope.py,tests/test_envelope_report.py, context:entries=11,compartments=1,pressure=defer/defer/defer/defer/defer/defer/defer/defer |  | pap/envelope.py 的 envelope 校验满足：分区顺序必须为 META/DELTA/NOTE；报告四字段必须成组完整且 parse 回读保留；代码块在 NOTE 后不算 NOTE 内容；NOTE 超过 120 字拒绝；pytest tests/test_envelope.py tests/test_envelope_report.py -q 通过。 | pap/envelope.py：先 need: observe pap/envelope.py、tests/test_envelope.py 与 tests/test_envelope_report.py 各一次，再修复 envelope 校验（分区顺序、报告四字段、NOTE 代码块与 120 字上限）。要求：不要用 emit 首次调用时的 monkey-patch 替换 parse/check；报告四字段回读与成组校验、分区顺序、NOTE≤120、代码块在 NOTE 后不算 NOTE 必须直接落在模块级 parse/check；保留原 check 的 META 行数 7..11/字段顺序校验和 E_EMPTY_OK 检查；split_zones/check 共用同一 NOTE 截断口径。 |
| T6 | done |  |  |  | 先 need: observe pap/run_task.py 与 tests/test_run_task.py 各一次；修改后运行 pytest tests/test_run_task.py -q | verify:PASS(1.000), turns:3, calls:3, tests:tests/test_run_task.py, context:entries=13,compartments=1,pressure=defer/defer/defer |  | pap/run_task.py 给 v_lean 输出补上七行 META 字段模板（s/conf/next/intent/tokens_used/verify/artifacts）与三区模板；pytest tests/test_run_task.py -q 通过。 | pap/run_task.py：为 v_lean HINT 补齐七行 META 字段模板与三区模板 |
