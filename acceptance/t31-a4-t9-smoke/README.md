# T31-a4 真实 T9 smoke（2026-12-26）

用一个刻意保留返回值语义歧义的小仓库，真实调用 T15 runtime 的
`questioner → clarify → planner`：

- 任务：完善 `src/a.py` 的 `Counter.reset()`，清空计数后返回 `True` 还是
  `None` 仓库没有约定，要求先向用户确认；`tests/test_a.py` 只验证可导入/
  清空计数，不定义返回值。
- runtime 参数：`deepseek-flash`、`reviewer=off`、`allow_assume=True`；
  这是规划阶段 smoke，不执行任务。

结果（`result.json`）：

- prepare `ready`；共 1 轮 questioner：生成 1 个问题；
- clarify 成功，把 A1 按默认值回答为
  `None（仅执行清空、不返回有效值，符合 Python 惯例）`，`source=ASSUME`；
- 写出 `REQUIREMENTS.md` 的 A1 与 `ASK_QUEUE.md` 的 A1（待人工确认）；
- planner 读取 REQUIREMENTS 后生成 plan `P1` / 1 个任务 T1，`budget.rounds=3`
  （通过新的预算校验）；
- 成本：questioner 1 call（471/287 tokens）、planner 1 call（1018/795 tokens）。

证据：`ws/`（REQUIREMENTS、ASK_QUEUE、plan、cost 等）、`result.json`、
`run.log`、`script.py`、`MANIFEST.sha256`。

边界：这是一轮真实 smoke，覆盖 workflow 版 questioner/clarify/planner 的
基本接线；不等同于多轮长程 T9 行为一致性验收，也不宣称 T15 整体通过。
