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

## 2. agent-pap pre-R2 `eb61947`：6 任务

- 工作区：`/tmp/t15-full-agent-pap-six`；快照 `eb61947`。
- prepare `ready`；planner 生成 6 个任务。
- T1–T3 done；**T4 被 O4 every-step 审查阻断**（run_status=`review_blocked`，
  T4 active，T5/T6 pending）。
- O4 审查：
  - T1 `PROCEED`（1 minor）；T2 `PROCEED`（2 minor）；T3 `PROCEED`（1 minor）；
  - **T4 `ASK_ME`（5 findings：2 个 correctness major + 3 个 minor）**。
  - T4 复审指出 `compile_intent` 只修了一半否定句保护、`_risk_safe` 否定窗口
    会把真实删除漏判为 L1、`_risk_safe` 未剔除引号代码、旧 `_intent/_risk`
    口径分叉、`verify=True` 关键字被误判为 verify。
- 未自动接受/驳回 ASK_ME；待人工审查项 `HR-b21dc73d` 保留在
  `review.queue.json`。
- 公开验收测试当前：**49 passed, 5 failed**（失败来自未执行的 T5/T6 验收
  文件，不是已验证 T1–T4 的测试文件）。
- 成本：21 calls，tokens_in/out **170526/66411**，weighted 3,491,076，
  errors=0，约 249s。
- 证据：`agent-pap-six/result.json`、`reviews/`、`review.queue.json`、
  `plan.md`、`run.log.md`、`cost.jsonl`、`final.patch`。

## 结论与下一步

- 完整 runtime 已在真实项目上跑通一条：agent-longrun 4/4 done + 4/4 O4
  PROCEED + 41 tests passed；可作为 T15 完整 runtime 的第一条成功真实项目
  证据。
- agent-pap 6 任务暴露了真实阻断：T4 reviewer 的 ASK_ME findings 是任务
  内的语义缺陷，不能当作通过；因此 **T15 整体验收仍未宣称通过**。
- 下一步需要人工决定 `HR-b21dc73d`（接受当前实现继续，或要求修改
  compiler 后重跑）；不接受时，T5/T6 也没在本轮执行。不要按模型输出改
  reviewer/gate 规则。
