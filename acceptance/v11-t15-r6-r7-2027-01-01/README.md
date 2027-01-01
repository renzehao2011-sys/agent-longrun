# V11-T15-R6/R7 受控触发验收（2027-01-01）

本证据用真实 `T15Driver` + `PlanStore` + `GateManifest` 和确定性
executor/reviewer stub，检查 O4 key-node trigger 与 O6 DecisionGate
progress trigger 的接线；**不调用真实模型**。结果可重复生成：

```bash
python3 acceptance/v11-t15-r6-r7-2027-01-01/script.py
```

## R6：O4 触发范围收窄为 marked_done / milestone

- `every_step` 模式：T1/T2 标 done 后各生成一次 O4 审查，请求为
  `node_kind=key_node`、`layer=step`、`trigger=marked_done`；共 2 份归档。
- `milestone` 模式：T1 完成后不审查；T2 完成且当前任务窗口全部 done 后才审查，
  请求为 `node_kind=milestone`、`layer=milestone`、`trigger=milestone`。
- 未配置 reviewer 时完全不调用 O4，也不创建 `reviews/`。
- 早期草稿列出的 commit/merge/changed_goal/changed_deps/consecutive_failures/
  budget_threshold/error_promotion/irreversible 没有对应 T15 事件或节点，
  已从 `ReviewTriggerInput`/`review_triggers` 删除；`review_triggers` 现在只覆盖
  `marked_done` / `milestone`。协议文档已同步说明范围。

## R7：DecisionGate milestone_done / budget_exhausted 接线

- 配置 progress 验收（`decision_reviewer` 或 step/artifact 阈值）后：
  - 当前任务窗口全部 done 的最后一步传入 `milestone_done=True`，触发
    `progress` 包，reason 为 `milestone done`；未到期的 open decision（D1）
    只进 `pending_not_due`，不被当作必答决策打包；再次 `run_step()` 返回
    `idle`，不重复打包。
  - 某一步完成后预算变为耗尽时传入 `budget_exhausted=True`，触发
    `progress` 包，reason 为 `budget exhausted`；下一步直接返回
    `budget_exhausted`，不重复触发。
- 未配置 progress 验收时默认运行行为不变：不会只因 milestone/budget 打断执行。
- 两种 progress 触发都记录 `decision.progress_reviewed` 事件；D1 仍是 tentative，
  说明 progress 验收没有消费未到期的 open decisions。

## 边界

- 这是受控 driver 场景，不是真实模型长程验收；不替代 T15/T19/T20/T24 整体证据。
- 只验证本次触发接线，不声称 O4 reviewer 已独立、真实工具型或新模型质量提升。
- 证据：`result.json`、`run.log`、`script.py`、`MANIFEST.sha256`。
