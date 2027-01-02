# 关键节点与中规划统一设计（2027-01-02）

本文记录用户确认的语义：**关键节点是验收与审查边界，中规划的大步骤是
关键节点下的执行计划切片；大步骤必须绑定 `key_node_id`，不能独立存在。**
完整实现分阶段推进，见 [TODO.md](./TODO.md) 的 PLAN-NODE-* 条目。当前完成的
是 P0（`PLAN-NODE-1`、`PLAN-NODE-2`、`OBS-RUNTIME-LOG`）与 P1
（`PLAN-NODE-3`、`PLAN-GATE-1`），以及 P2 的 `PLAN-NODE-4`。

## 问题

旧实现中长程规划与中规划是两条平行线：

- initial planner 的 `framework` / `key_nodes` 只用于确认展示，
  `T15Driver._plan_from_draft` 不写入 `Plan`；
- `Plan.big_step` 与 `ShortPlan.big_step` 是自由文本；
- `replan` 的边界是“当前任务窗口全部完成”，不是关键节点完成；
- `review_mode=every_step` 的 `node_kind=key_node` 审查跑 `step` 层门禁，
  只有 `milestone`（窗口全部任务完成）才跑全量门禁；
- planner 的 `key_nodes` 不触发任何中规划或 O4 审查。

## 统一后的模型

### 数据模型（已落地）

- `KeyNode`：`id`（K1/K2…）、`title`、`done_when`（引用 `plan.done_when`）、
  `status`（pending/active/done/blocked）。持久化在 `plan.md` front matter
  的 `key_nodes`，另有 `current_key_node`。
- `Task.key_node_id`：每个任务必须绑定所属关键节点。
- `validate_plan` 校验：
  - key node id 唯一、title 非空、至少一条验收判据；
  - key node 的判据都在 `plan.done_when` 中，且所有 `plan.done_when` 都被
    至少一个关键节点覆盖；
  - 有 key nodes 时任务必须绑定合法节点，且 `Task.done_when` 属于该节点；
    没有 key nodes 时 `Task.key_node_id` 必须为空；
  - 未完成的 key nodes 存在时必须有合法 `current_key_node`。
- `key_nodes` 进入 `PlanStore` 的 protected fields：修改必须带
  `PlanStore.save(..., approval=...)`，不会静默改验收边界。
- 兼容：旧 plan.md 没有 `key_nodes`/`current_key_node` 时按空值读取；
  没有 `key_nodes` 的旧夹具（accepted A/B/C 等）不修改。

### 初始长规划（已落地解析/持久化）

initial planner 的 `key_nodes` 推荐使用对象列表：

```json
[{"id": "K1", "title": "关键节点", "status": "active",
  "done_when": ["D1"]}]
```

同时要求：

- 所有 `plan.done_when` 都被关键节点覆盖；
- 每个 task 提供 `key_node_id`，且 `task.done_when` 属于该关键节点；
- `current_key_node` 指向当前节点（缺省取 active 或第一个节点）。

解析器仍接受旧字符串列表（仅保留显示，不生成持久化 KeyNode），以免破坏
已有夹具和旧脚本。`t15_cli.py` 的确认界面会输出 key node → done_when →
task 的映射。

### 中规划（已落地下一关键节点边界与 big_step 统一）

- short planner prompt 现在展示关键节点/`current_key_node`，任务输出带
  `key_node_id`。
- `T15Driver.replan` 会把 short planner 的任务绑定到关键节点：优先当前节点，
  其次唯一匹配 `done_when` 的节点；无法唯一绑定时拒绝该提案。
- key node 完成判定：当前节点的任务全部 done，且节点全部 `done_when` 判据
  被该节点 done 任务覆盖；完成后进入全量门禁 → O4 审查；通过后把节点标记
  done、激活下一节点并推进 `current_key_node`（protected 字段变更写入
  `approval="o4-review:<review_id>"`，无 reviewer 时为
  `driver:key_node_done:<id>:<revision>`）；仍未完成的关键节点存在时 short
  planner 返回空任务会被拒绝为 `needs_clarification`。
- short planner 顶层输出 `key_node_id`；中规划只能规划当前关键节点：顶层
  id 或任务绑定到其他关键节点会被拒绝，`task.done_when` 必须属于当前节点，
  且新任务必须覆盖当前节点尚未覆盖的验收判据；`replan` 要求窗口任务全部
  done，不能静默替换 pending/blocked/parked 任务；仍不允许在中规划中引入
  未批准的新 `done_when`（T19 漂移校验）。
- 关键节点计划下 `big_step` 由当前关键节点派生为
  `K<n>: <title>`，prepare、replan、关键节点推进统一维护；
  `validate_plan` 校验 `big_step` 归属当前关键节点。关键节点完成后，
  `_run_impl` 在任务窗口耗尽时调用 replan，由 short planner 为下一关键节点
  产出任务；所有关键节点完成后再以空任务结束。
- 仍待后续：初始 plan 是否禁止预置未来节点任务、窗口上下文/重规划审批与
  递归上限（PLAN-WINDOW-*）、提问机制（PLAN-ASK-*）等。

### 审查/门禁边界（P1 已落地）

- `review_mode` 支持 `auto` / `every_step` / `milestone` / `key_node`；
  `auto` 在 plan 有 key_nodes 时使用 `key_node`，否则保持 `every_step` 兼容。
- 普通任务：只跑 `step` 层门禁；`Gate.step=False` 的重门禁不进入 step 子集，
  但 milestone/全量仍会运行全部 gate；`GateManifest.step_requires_gate`
  为 true 时，step 没有匹配 gate 会返回 `required_missing=True` 并失败，
  默认 false 保持旧行为并显式记录 `no_matching_gates`。
- 关键节点完成：跑 `milestone` 层全量门禁（含 `step=False` 的 gate），再交
  独立 O4 审查（`node_kind=key_node`、`trigger=key_node_done`）；
  `PROCEED` 才标记关键节点 done 并推进 `current_key_node`，非 PROCEED 走
  review_blocked/review_failed 路径。无 reviewer 时仅跑全量门禁并按
  driver 来源推进。
- `every_step` 的 O4 直接复用 driver 的 step 门禁结果
  （`run_checkpoint_review(..., gate_result=...)`），不再重复执行同层门禁；
  key node 全量门禁与 step 门禁分层运行。R6/R7 已删除的不可达 trigger
  仍未恢复，`key_node_done` 是新增的真实可达 trigger。
- `DecisionGate` progress 的 `milestone_done` 在 key_nodes 计划里改为跟随
  关键节点完成，而不是“当前任务列表全部 done”。

## P0 已实现配套：运行时统一日志

新增 `runtime_log.py` 与 `T15Driver.runtime_log`（默认开启，fail-soft）：

- 输出 `<root>/runtime.events.jsonl`，append-only、JSONL、协议
  `runtime-log-v1`；
- 记录 `round.start`、`artifact.delta`（新增/修改/删除路径、sha256、
  `source.history` 引用，不复制文件内容）、`gate.run`（layer、命令、scope、
  passed/status/exit、耗时、输出尾部、commit/env）、`review.run`
  （reviewer/verdict/findings/归档路径；O4 与 T22 独立 reviewer 都记录）；
- 脱敏并限长；引用既有 `reviews/`、`source.history/`、`cost.jsonl`；
- `tools/run_summary.py` / `run.receipt.json` 读取 `runtime_log` 统计。

`every_step` 重复门禁已在 P1 复用解决；key_node 模式会真正产生两次不同
层的 gate 记录（`driver.step` 轻量、`driver.key_node` 全量）。
HITL 风险审查仍由 `hitl/` 单独记录，待执行前接线时再统一。

## 验收与后续

- 新增/扩展 `tests/test_key_nodes.py`（关键节点校验、规划解析、prepare
  持久化、replan 绑定、T22 交接、关键节点全量门禁→O4→推进、下一关键节点
  中规划与 `big_step` 统一）、
  `tests/test_runtime_log.py`（artifact/gate/review 日志、失败路径、
  脱敏/禁用、门禁复用/空匹配）、`tests/test_gate_adapter.py`（Gate.step 与
  `step_requires_gate`）与 checkpoint review 触发测试；
- 继续按 [TODO.md](./TODO.md) 的依赖优先级推进：
  `PLAN-GATE-2`、`PLAN-AMBIG-1`、`PLAN-ASK-1/2`、`PLAN-WINDOW-1/2`、
  `PLAN-DECISION-1`。
