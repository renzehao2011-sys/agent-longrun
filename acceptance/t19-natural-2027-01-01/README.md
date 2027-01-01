# T19 真实 runtime 目标偏离触发链（2027-01-01）

使用 agent-longrun `d70e62a` 的 4 任务真实 fullruntime：真实
`deepseek-flash` questioner/planner/executor + 真实 O3 gates；为避免 reviewer
返工混入本次目标偏离观测，`reviewer` 关闭。任务文本与 gates 来自
`acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/`。

人工通过真实的 plan 写盘、`PlanStore.save` 审批、`submit_revise`、
`reproject` 构造目标偏离；所有触发、审批和恢复都记入真实
`plan.events.jsonl` 与 `drift.state.json`，没有使用确定性 executor stub。

## 触发链

1. **WARN（已批准目标变更）**：初始计划 4 任务；人工追加并审批一个额外
   `done_when`（plan revision 2）。`run_step` 记录 `drift.warn`（目标已批准
   偏离基线）后继续执行 T1，T1 真实完成。代价增量：3 calls。
2. **REVISE（未批准编辑 → 连续 3 步未映射）**：人工手工改写 plan.md，把
   T2/T3/T4 的 `done_when` 改成未批准的标记并写入 revision 5，没有审批事件。
   连续调用：T2 ok、T3 ok、第三步在 T4 执行前返回 `revise_required`；
   记录 2 次未映射 `drift.warn` 和 1 次 `drift.revise_required`。执行 T2/T3
   的真实模型调用共 10 calls。
3. **HUMAN（REVISE 后两次审批目标变更）**：`submit_revise` 记录并退出
   REVISE 后，人工对 `done_when` 做两次带审批变更（revision 10、11）；
   下一次 `run_step` 返回 `human_reproject_required`，executor 调用 0 次，
   同时 `submit_revise` 在 HUMAN 状态被拒绝。
4. **reproject 与恢复**：`reproject` 重新立项（revision 11），随后真实
   executor 执行剩余的 T4，最终 4 个任务全部 done；全部任务完成后运行测试文件。

## 结果

- 4 个任务全部 done；最终 `pytest tests/test_core_worker.py`、`test_core_llm.py`、
  `test_core_protocol.py`、`test_core_executor_context.py` 共 **41 passed**。
- 构造链事件计数：`drift.warn` 3（1 次已批准目标变更 + 2 次未映射）、
  `drift.revise_required` 1、`drift.revise` 1、`drift.human_required` 1、
  `drift.reproject` 1；所有预期触发都出现，未见漏触发。
- 总成本：19 calls、tokens 274406/111886、weighted 5,868,706、errors 0；
  其中 questioner 1、planner 1、executor 15、historian 2 calls。
- 自然 fullruntime 观察：`agent-longrun-four` 与 `agent-pap-six` 各 0 个
  drift 事件；同批 `agent-pap-six-final` 有 1 个真实 `drift.warn`
  （revision 15，人工编辑后 `now` 为空，driver 报“未映射 1/3：没有可执行的
  NOW 任务”；人工随后设回 `now=T3` 恢复，属于真实未映射而非误报）。自然
  REVISE/HUMAN 在这 3 条终态轨迹中为 0 次；样本很小，不能据此估计总体频率。

## 边界

- 这条完整链是**构造触发**（人工 plan 变更/审批/重立项）叠加真实模型
  questioner/planner/executor；不是“模型自己随机产生三档偏离”的自然频率。
- 真实 runtime 的 0 漂移基线继续保留；`agent-pap-six-final` 的 1 个真实 WARN
  已单独记录，不把它改写成 0。reviewer 关闭是本次隔离变量，不代表完整
  reviewer runtime 验收。
- 自然样本里没有任何 REVISE/HUMAN，不能宣称真实任务中三档会自动出现；
  下一步仍需更多真实长轨迹或人工 HITL 样本。

证据：`result.json`、`plan.events.jsonl`、`plan.md`、`drift.state.json`、
`warn-*`、`revise-*`、`human-*`、`script.py`、`logs/`、`MANIFEST.sha256`。
