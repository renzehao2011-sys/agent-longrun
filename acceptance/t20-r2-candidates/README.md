# T20 候选真实 case：agent-pap R2 两个节点（2026-12-29）

## 目的

从 T15 R2 真实项目基线生成 2 个候选 T20 真实 holdout case，验证当前
checkpoint reviewer 是否复现归档审查中的 findings：

- T1 `pap/select_tools.py`：期望 `correctness`（旧 select_tools limit=0
  与 select_with_core 语义不一致）+ `test-evidence`（测试缺 limit=0 断言），
  verdict PROCEED；来源是 T15 R2 归档审查
  `acceptance/t15-r2-agent-pap/reviews/R-T1-*.json`；
- T2 `experiments/tool_prune.py`：期望 `correctness`（main 的 full 标签
  硬编码），verdict PROCEED；来源 `R-T2-*.json`。

2026-12-31 已按人工确认标签加入 `review_qfp.py` 主 corpus（20 题）；
expected 来自归档审查，两处缺陷随后已在 agent-pap `c2ecdd2` 中修复。

## 结果

`make_model_reviewer`（deepseek-flash，非 auto）+ 2 repeats：

- T1：1/2 完整匹配；r0 `[correctness, test-evidence]`，r1 只报
  `test-evidence`；
- T2：0/2 完整匹配；r0 `[correctness, test-evidence]`，r1 只报
  `test-evidence`；
- 4/4 `PROCEED`；总完整匹配 1/4，定位 4/6。

## 结论

- 当前 reviewer 对两个新真实 case 的 minor 召回不稳定，不能直接作为
  冻结 holdout；
- 需要人工确认 expected（尤其 T2 是否真的应只期望 correctness，还是
  test-evidence 也成立），再决定是否加入 T20 主 corpus；
- 不把当前模型输出回写 expected；本轮只是候选材料。

复算：`script.py`、`result-pilot-2x.json`、`run-pilot-2x.log`（历史 pilot；
当时 T2 的 `gate_stdout` 误写为两文件合计的 `14 passed`）；源码/测试副本以
`.py.txt` 存在 `sources/`、`tests/`（避免触发仓库的 vendor-import 扫描）。

## 2026-12-30 复核（修复 gate_stdout 与 reviewer 截断重试后）

- 修正 T2 `gate_stdout`：`14 passed` → `4 passed`（该 case 的 evidence 只有
  `tests/test_tool_prune_recheck.py`，实际 4 个测试）。
- 修复 `reviewer_adapter.review_from_prompt`：`finish_reason=length` 时提高
  输出预算重试（2200→8000→16000），避免原固定预算下反复截断后抛
  `ReviewerOutputError`。
- 同一冻结候选、同标签口径下各跑 6 repeats：
  - `model`：完整匹配 6/12、定位召回 14/18；T1 4/6 完全匹配，T2 2/6；
  - `auto`：完整匹配 5/12、定位召回 13/18；T1 3/6 完全匹配，T2 2/6；
  - `auto` 在这两个候选上不触发额外证据预取（`needs_tool_evidence=False`），
    与 model 走同一 prompt 路径，差异按模型随机波动解释。
  - 证据：`result-model-6x.json`、`result-auto-6x.json`；修复前的截断统计
    见 `truncation-before-fix.json`。
- T2 的 `test-evidence` 在多次 model/auto 运行中仍频繁出现，继续保留为
  人工待确认项；不按输出修改 expected，不加入主 corpus。

## 2026-12-30 人工确认与待选候选

人工确认口径（仅记录，暂不冻结进 `review_qfp.py` 主 corpus）：

- T1 expected：`correctness` + `test-evidence`；
- T2 expected：仅 `correctness`；`test-evidence` 于 2026-12-31 复核确认不计入
  （见下节）；
- 两题的候选材料保留在本目录；2026-12-31 已加入主 corpus。

后续可选的候选（均**暂不加入**，等人工决定）：

1. **clean 负例**：`acceptance/t15-long-ac5/ws/reviews/` 的 T1–T4、
   `acceptance/t15-long-ac1/ws/reviews/` 的 T6、
   `acceptance/t15-long-ac4/ws/reviews/` 的 T9，共 6 个归档审查
   PROCEED/0 findings；可用于测误报，但都是小仓库单行改动，检测价值较低。
2. **特殊门禁失败题**：`acceptance/t15-long-ac5/attempts/attempt1-milestone-gate/`
   的 T1 NARROW/`test-evidence` major；源于已修复的 T15-F10 门禁层 bug，
   不建议作为普通 T20 题。
3. **新的真实项目 diff（尚无标签）**：agent-pap 6 任务的 T3–T6
   （executor allowlist、compiler、envelope、run_task/HINT）与 agent-longrun
   快照 4 任务（worker、llm、protocol、executor）；需先跑 reviewer 并由人工
   确认 expected 后才可成为候选。
4. 已有其他归档：B T3 的 `correctness` minor 已在主 corpus
   （`real_b_pricing`），不重复加；`acceptance/runs/a/reviews/R1.json` 的
   ASK_ME 旧结果与当前 A T3 clean 标签冲突，不选。

决定：以上待选项暂时只记录，不加入主 corpus；后续由人工选择。R2 两题已在
2026-12-31 从候选转为 20-case 主 corpus（见下节）。

## 2026-12-31 T2 test-evidence 复核结论（不计入）

复核原始任务与归档审查后，确认 **T2 expected 仍只有 `correctness`**，
不把 `test-evidence` 计入：

- `acceptance/t15-r2-agent-pap/task.txt` 的验收口径是
  `pytest tests/test_select_tools.py tests/test_tool_prune_recheck.py -q`
  通过；字段契约（顶层 `model/repeats/budget/conditions/stat/rows`）由
  源码静态核对，归档审查 `R-T2-4-...json` 已确认 payload 顶层键齐全；
- 归档审查只报 `correctness` minor（`main` 的 full 标签硬编码为
  `"全量12"`，与 `len(TOOLS)` 无绑定），没有报测试缺少字段断言；
  参考修复 `agent-pap c2ecdd2` 也只修该标签，没有要求补测试；
- 测试 `test_main_runs_three_conditions_without_model` 已校验三条件调用
  顺序与结果文件生成；没有逐字段断言是潜在硬化点，但不是该任务验收口径
  的缺项；
- 因此 model/auto 多次报出的 T2 `test-evidence` 记为 reviewer 过度报告，
  不按模型输出回写 expected。

20-case 固化后，T1 的 `correctness`/`test-evidence` 与 T2 的 `correctness`
均来自归档审查；两个 case 的 severity 均为 minor、expected verdict 均为
`PROCEED`。
