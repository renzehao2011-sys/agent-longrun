# 真实项目基线：agent-pap pre-R2 工具剪枝任务

## 任务选择

采用 T28 已有的真实参考任务：在 **agent-pap 旧版本快照**
`eb61947e9e5f8f43e463c2df494f91ddb077eac0` 上完成 R2 工具剪枝复核：

- 只改 `pap/select_tools.py` 和 `experiments/tool_prune.py`；
- 新增 `select_with_core`（核心 observe/act/verify 永不丢、limit 为总上限）；
- 实现 `tool_prune.py` 的 `condition_tools` / `condition_block` / `run` /
  `main` 三条件复核；
- 参考测试（当前 agent-pap 的 `tests/test_select_tools.py`、
  `tests/test_tool_prune_recheck.py`）放入临时任务工作区，原始 agent-pap
  仓库不修改。

## 设置

当前 T15 runtime：`review_mode=every_step`、`reviewer_kind=auto`、
`headless=True`、`paths=(pap/select_tools.py, experiments/tool_prune.py)`、
`allow_signature_change=True`（任务要改 `run` 签名）。

## Attempt 1：单 gate 配置错误

第一次只写一个合并 gate（同时跑两个测试文件）。T1 只完成
`pap/select_tools.py` 后，step gate 因 `tests/test_tool_prune_recheck.py`
的 4 个测试未实现而失败，导致 `run_status=gate_failed`、T2 未执行。
这不是任务实现的语义失败，是验收配置把两个任务的 gate 混在一起。
现场：`attempts/attempt1-combined-gate/`。

## Attempt 2：按文件拆 gate 后完成

- T1 `pap/select_tools.py`：`ok`，`verify=PASS(1.000)`；
- T2 `experiments/tool_prune.py`：`ok`，`verify=PASS(1.000)`；
- `run_status=completed`，`short planner returned no more tasks`；
- 最终 `python3 -m pytest tests/test_select_tools.py
  tests/test_tool_prune_recheck.py -q`：**14 passed**；
- 9 calls，tokens **36650 in / 26372 out**，errors=0；
  reviewer 2 次，均 `PROCEED`：
  - T1 2 条 minor：既有 `select_tools(limit=0)` 与新的
    `select_with_core(limit=0)` 语义不一致；测试缺 `limit=0` 直接断言；
  - T2 1 条 minor：`main` 中 `"全量12"` 标签硬编码。

## 结论与边界

- 在当前 runtime 上，T15 可以完成这条真实项目的 R2 参考任务，14 个参考测试
  全通过；这条基线主要证明真实项目任务可运行、可验收，不等于官方 T15 R2
  整体通过。
- 真实失败点是验收 gate 的 scope 拆分，而不是 executor；按文件拆 gate 后
  通过。
- reviewer 仍报 3 条 minor，后续应把“参考实现/T15 实现”的差异和
  `select_tools limit=0` 旧语义记录成后续小修项，不在本基线里改。
- 目标工作区在 `/tmp`，不提交 agent-pap 代码；原始 agent-pap 仓库未修改。

复算：`script.py`、`task.txt`、`gates.yaml`、`result.json`、`run.log`、
`final.patch`、`reviews/`、`attempts/`。

## Minor findings 候选修复

3 条 minor 都位于冻结的 agent-pap 参考实现/测试中（不是 agent-longrun
独有代码），按“原 agent-pap 仓库不修改”约束未改原仓。已在 agent-pap
`2f6f4b1` 的临时副本上验证候选 patch：

- `select_tools(limit=0)` 改为 `limit is not None`，并补测试断言；
- `tool_prune.main` 的 full 标签改为按 `len(TOOLS)` 生成；
- 验证：`tests/test_select_tools.py tests/test_tool_prune_recheck.py` →
  **14 passed**。

候选 patch：`followup-minor-fixes.patch`；验证日志：
`followup-minor-fixes-test.log`。是否应用到 agent-pap 由用户另行确认。
