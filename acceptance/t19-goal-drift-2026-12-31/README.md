# T19 目标偏离三档验收（2026-12-31）

T19 的映射/分档是确定性状态机（不调用模型）。本验收用真实 `T15Driver` +
`PlanStore` + `GoalDriftMonitor` + 真实文件写入和可控 executor，实际触发
WARN / REVISE / HUMAN 三档，并验证阻断、恢复和人工重新立项。executor 为
确定性 stub（为了可重复、避免模型随机性）；真实模型 full runtime 的 T19
正常路径另有两只 0 漂移事件基线（见末尾）。

## 1. WARN：已批准目标变更后继续执行
- 计划基线 `done_when=(D1,D2)`；批准追加 `D3` 后，`driver.run_step()` 记
  `drift.warn`（已批准 done_when 偏离初始基线），然后继续执行 T1。
- 结果：steps `["ok","ok"]`，executor 调用 `["T1","T2"]`，真实文件写入
  `T1/T2`；drift state `active`、approved_done_when 含 `D3`。

## 2. REVISE：连续 3 步未映射 → 阻断 → REVISE+审批恢复
- 手工写入未审批的 `done_when=D3`（不在 approved 集合）后，连续
  `run_step()` 得到 `failed`、`failed`、`revise_required`；
  executor 只被调用 2 次（第三次在 executor 前阻断），产生 2 次
  `drift.warn` 和 1 次 `drift.revise_required`。
- 状态文件跨调用保留 `unmapped_streak=3`、`status=revise_required`。
- 调用 `driver.submit_revise(..., done_when=(D1,D2,D3,D4), approval="human-ok")`
  记录 `drift.revise` 并恢复；随后 steps `["ok","ok"]`、executor 执行 T1/T2，
  状态回到 `active`。

## 3. HUMAN：REVISE 后两次审批变更 → 停机 → 人工重新立项
- REVISE 后两次带审批的 `done_when` 变更触发
  `human_reproject_required`；`run_step()` 返回该状态且 executor 调用为 0；
  同时 `submit_revise` 在 HUMAN 状态下被拒绝。
- `driver.reproject("人工重新立项")` 清除 HUMAN，重新建立基线；之后
  `run_step()` 恢复为 `ok` 并执行 T1；记录 `drift.human_required`、
  `drift.reproject`。

## 真实 full runtime 基线
以下真实模型完整 runtime 的 `plan.events.jsonl` 中 T19 事件数为 0（正常
路径无误报/误拦）：
- `acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/plan.events.jsonl`
- `acceptance/t15-fullruntime-2026-12-31/agent-pap-six/plan.events.jsonl`

## 边界

- 本节三档场景用确定性 executor 验证 T19 驱动行为，不重复调用真实模型；
  T19 本身按设计不调用模型。
- 这不等于“所有真实长任务都会自然触发三档漂移”；真实项目长期运行仍需
  持续观察。T15/R2 正式人工验收与 T20/T24/T9 仍按 TODO 推进。
- 结果：`result.json`、`run.log`、`script.py`。
