# T15 完整 runtime 真实项目验收（2026-12-31）

本轮用完整 T15 runtime 在两条真实项目快照上重跑真实任务：真实
questioner/初始 planner/short planner/executor/auto reviewer + 按文件 scope
的 O3 gates + O4 every-step 审查。不是之前“指令固定、reviewer/gates 关闭”
的 executor 基线。

## 1. agent-longrun `d70e62a`：4 任务

- 工作区：`/tmp/t15-full-agent-longrun-four`；快照 `d70e62a`。
- prepare `ready`；planner 生成 4 个任务；4/4 done。
- run `completed`（`short planner returned no more tasks`）。
- O4 every-step 4/4 审查 `PROCEED`：
  - T1 findings=0；T2 findings=1 minor；T3 findings=0；T4 findings=1 minor。
- 最终 `pytest` 4 个验收测试文件：**41 passed**。
- 成本：28 calls，tokens_in/out **342476/113390**，weighted 6,011,976，
  errors=0，约 502s。
- 证据：`agent-longrun-four/result.json`、`reviews/`、`plan.md`、
  `run.log.md`、`cost.jsonl`、`final.patch`。

## 2. agent-pap pre-R2 `eb61947`：6 任务（经 O4 返工后完成）

- 工作区：`/tmp/t15-full-agent-pap-six-attempt2`；快照 `eb61947`。
- prepare `ready`；planner 生成 6 个任务。
- **首次尝试**（`agent-pap-six/`）：T1–T3 done，T4 被 O4 every-step 审查
  `ASK_ME`（5 findings：2 correctness major + 3 minor）阻断；T5/T6 未执行；
  49 passed/5 failed（失败来自未执行的 T5/T6 验收文件）。证据保留。
- **返工过程**（`agent-pap-six-attempt2*`）：
  - 按 T4 findings 修改任务要求后重跑：T4 审查先因 reviewer 输出校验异常失败，
    review-only 重试后 T4 `PROCEED`（3 条 minor）。
  - T5 审查 `BLOCK`（3 findings：emit monkey-patch 替换 parse/check 等）；
    按 findings 增加“模块级实现、不得 monkey-patch、保留原 META/E_EMPTY_OK
    校验、统一 NOTE 截断口径”后返工，T5 `PROCEED`（2 条 minor）。
  - T3 审查带 1 条 `security major`（set_docstring 绕过 `_allowed`）但当时
    verdict 为 PROCEED；仍按 findings 返工，T3 重新审查 `PROCEED`（1 条
    test-evidence minor）。
- **最终状态**：6/6 done，run `completed`；各节点最新 O4 verdict 均
  `PROCEED`（T1/T2/T6 0 findings；T3 1 minor；T4 3 minor；T5 2 minor）；
  最终验收测试 **54 passed**。
- attempt2 全程成本（含 T4/T5/T3 返工）：57 calls，tokens_in/out
  **583690/305698**，elapsed ≈1,341,920ms，errors=0。
- 最终汇总证据：`agent-pap-six-final/result.json`、`reviews/`、`plan.md`、
  `run.log.md`、`cost.jsonl`、`final.patch`；各次失败/恢复/返工证据保留在
  `agent-pap-six-attempt2*`。

## 结论与下一步

- 完整 runtime 两条真实项目均已跑通：agent-longrun 4/4 done + O4 PROCEED
  + 41 tests；agent-pap 6/6 done + 最新 O4 全 PROCEED + 54 tests（经 T4/T5/T3
  审查驱动的返工）。
- T4/T5/T3 的返工说明 O4 审查真实拦截了“测试绿但语义不完整”“monkey-patch
  绕过模块契约”“写路径绕过 allowlist”等问题；不是靠改 reviewer 规则或
  expected 过关。
- 仍存在的 minor：T3 test-evidence、T4 correctness×2+test-evidence、T5
  correctness×2，均已是最终 `PROCEED` 下的非阻断项；不宣称 T15 整体/官方
  R2 正式验收已经审批完成，正式结论仍需人工复核与 T20/T24/T19 等 v1.0
  未宣称项一起收口。
