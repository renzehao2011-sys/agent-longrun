# 关键节点与中规划统一设计（2027-01-02）

本文记录用户确认的语义：**关键节点是验收与审查边界，中规划的大步骤是
关键节点下的执行计划切片；大步骤必须绑定 `key_node_id`，不能独立存在。**
完整实现分阶段推进，见 [TODO.md](./TODO.md) 的 PLAN-NODE-* 条目。当前完成的
是 P0：`PLAN-NODE-1`、`PLAN-NODE-2`、`OBS-RUNTIME-LOG`。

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

### 中规划（已落地基础绑定，完整推进仍在后续）

- short planner prompt 现在展示关键节点/`current_key_node`，任务输出带
  `key_node_id`。
- `T15Driver.replan` 会把 short planner 的任务绑定到关键节点：优先当前节点，
  其次唯一匹配 `done_when` 的节点；无法唯一绑定时拒绝该提案。
- 仍待 P1/P2 实现：关键节点完成触发全量门禁 + O4、关键节点状态推进、
  只允许下一关键节点中规划、不在中规划中改变验收判据。

### 审查/门禁边界（待 P1）

目标：普通 step 只跑轻量门禁；关键节点完成时跑 milestone 层全量门禁，再交
独立 O4 审查，`PROCEED` 后标记关键节点 done 并允许下一关键节点中规划。
`review_mode`、`milestone_done` 进度触发和 `OBS-RUNTIME-LOG` 都要按关键节点
对齐；R6/R7 已删除的不可达 trigger 不能仅凭声明恢复。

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

当前限制：`every_step` 下 driver step 门禁与 O4 内部门禁会重复执行，
`runtime.events.jsonl` 会如实记录两次（`source=driver.step`/`o4.review`），
后续在 `PLAN-GATE-1` 处理复用；HITL 风险审查仍由 `hitl/` 单独记录，待执行前
接线时再统一。

## 验收与后续

- 新增 `tests/test_key_nodes.py`（关键节点校验、规划解析、prepare 持久化、
  replan 绑定、T22 交接）与 `tests/test_runtime_log.py`（artifact/gate/review
  日志、失败路径、脱敏/禁用）；
- 继续按 [TODO.md](./TODO.md) 的依赖优先级推进：
  `PLAN-NODE-3`（关键节点全量门禁→O4）、`PLAN-GATE-1`、
  `PLAN-NODE-4`、`PLAN-ASK-1/2`、`PLAN-WINDOW-1/2`、`PLAN-DECISION-1`。

