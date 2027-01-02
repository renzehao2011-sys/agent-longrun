# 歧义 / 决策分类与优先级（PLAN-AMBIG-1）

> 目的：给“谁产生、何时问/记录/停机、谁审批、如何落盘”一张统一索引，
> 避免把同一件事同时路由到多个机制。触发点必须是真实代码事件，不能仅靠
> 声明一个不可达 trigger（R6/R7 的教训）。
> 统一元定义、未知/授权/异常拆分与三视图派生见
> [AMBIGUITY_META_DEFINITION.md](./AMBIGUITY_META_DEFINITION.md)。

## 1. 边界原则

1. **一个停止状态只有一个直接来源**：T15 `StepRecord.status` /
   `ReplanOutcome.status` / `PlanningResult.status` 是停止状态的载体；
   T22 只是对既定停止状态的可选恢复控制器，不另造停止源。
2. **审查/门禁有独立记录**：O4 审查写 `reviews/` 与 `review_queue`，门禁写
   `runtime.events.jsonl` 与 operation log；它们改变 StepRecord 结论，但不
   取代 T15 停止状态。
3. **人工审批边界**：HITL R3、protected 字段修改、不可逆 `DecisionRecord`
   不能被自动审批；T22 reviewer 也不能自动解决这些边界。
4. **稳定 `reason_type`**：停止状态附带稳定原因类型（见
   [ambiguity.py](../ambiguity.py)），`reason` 仍是可读补充；分类表不因为
   中英文文案或 reviewer 摘要改变。

## 2. 分类表

| 类型 / 来源 | 产生方 | 触发与边界 | 动作与路由 | 审批 / 授权 | 落盘 | 优先级 / 关联 |
|---|---|---|---|---|---|---|
| **A<n> 需求锚点** | questioner / clarifier | 初始规划或任务缺少需求引用、回答不具体、或用户未确认规划框架 | 写 `REQUIREMENTS.md` / claims；必要时返回 `needs_clarification`；T22 可 `assume_requirements` | 用户回答；`allow_assume` 需显式启用并记录 | `REQUIREMENTS.md`、`ASK_QUEUE.md`、planning rounds | 先于执行；T22 接管 `needs_clarification` |
| **短规划 gaps / 中规划缺口** | short planner / `replan` | `ShortPlan.gaps`、澄清轮次耗尽；关键节点下 short planner 返回空任务或任务不属于当前节点 | `needs_clarification`（`reason_type=midplan_clarification`）或拒绝提案；不静默改验收 | 澄清回答；不改变 `plan.done_when` | `replan.clarified` 事件、`REQUIREMENTS.md` | 在关键节点中规划边界触发；T22 可接管 |
| **D<n> DecisionRecord** | initial/short planner（已接）；executor text/JSON 输出（已接） | 影响方案/范围的选择；`mode=batchable/blocking/assumption`，`reversibility=local/module/irreversible` | `DecisionQueue` 批量/阻塞/假设；3 个 open decision 触发 batch；触发 `decision_review_needed` 或 `progress_review_needed`；否决触发 rework；任务 `assumes` 可追溯 | 人工或独立 decision reviewer；**irreversible 立即 critical，不得自动解决** | `decisions.json` / `ASK_QUEUE.md`、`decision.rework` 事件 | 任务完成后；不可逆项与 HITL/GATE-2 对齐 |
| **T19 目标偏离 WARN / REVISE / HUMAN** | `GoalDriftMonitor` | 新任务 `done_when` 未命中 approved 集合、连续偏移或阈值；在 `run_step` 开头检查 | WARN 记录后继续；REVISE → `revise_required`；HUMAN → `human_reproject_required`；T22 可 `revise`/`reproject` | REVISE 可自动记录；HUMAN 必须人工重新立项/审批 | `drift.state.json`、`drift.*` 事件 | 早于 idle/预算/执行；不恢复已移除的 O4 不可达 trigger |
| **T22 停点恢复** | `T22FullAuto` | 接管 8 个 stop：5 个可恢复状态 + `human_review_needed`/`review_blocked`/`review_failed`（后三者仅 stop） | 交接文档 → 独立无工具 reviewer → 主进程校验 → 既有 PlanStore/approval/DecisionQueue 接口；`stop` 兜底 | 只允许动作表；不能解决 irreversible 决策；human/O4 失败停点不能自动 apply；预算/无进展/轮次熔断 | `t22_auto/journal.jsonl`、`t22_auto/reviews/`、`t22_auto/handoff/` | 控制器，不是新增歧义来源；记录 `reason_type` |
| **HITL R0–R3** | `HitlGate` / `OperationRequest` | 执行前操作风险：R0 只读、R1 本地可逆、R2 本机操作、R3 硬红线（密钥、外部/未知副作用、不可逆、越界、畸形操作） | R3 必须阻断（不可自动批准）；Worker/executor 在 `file.write`/`command.verify` 前调用 `require`；pending 可人工 `hitl-approve` + `--hitl-resume` 或 `--hitl-interactive` | R1/R2 按 mode（shadow/ask/auto/full）；R3 永远人工/阻断；auto/full 可配 no-tool risk reviewer | `hitl/` journal、operation log、T22 handoff 的 HITL 待处理段 | 执行前最早边界；与 GATE-2 的不可逆层共用分类口径，触发链分开 |
| **O4 checkpoint review** | `checkpoint_review` | `every_step` 任务完成；`milestone` 任务窗口完成；`key_node_done` 当前关键节点完成；`irreversible` 不可逆决策包 | PROCEED/REPORT_ONLY/NARROW/REVERT/BLOCK；失败/阻塞 → `review_failed`/`review_blocked`；`human_required=true` → `human_review_needed`；REVERT 仅按现有回滚规则 | 独立 reviewer；非 PROCEED/人工要求需人工 review queue 或重新执行；不自动改测试 | `reviews/*.json`、`review_queue`、`runtime.events.jsonl` | 位于门禁之后；`key_node_done`/`irreversible` 是真实 trigger；T22 可配 full_auto 时避免双审 |
| **门禁失败** | `gate_adapter` | step / milestone / irreversible 层；`required_missing` 表示 step 强制匹配但无 gate | `gate_failed`；任务/key node 不推进；`no_matching_gates` 显式记录 | 修代码或显式调整 manifest；不能把空匹配当通过 | `runtime.events.jsonl`、operation log | 执行后、保存完成前；与 O4 gate 复用避免重复 |
| **执行失败 / 证据缺失** | executor | `ok=False` 或 `evidence` 为空（核心 executor 无净 diff 也失败） | `failed`；不标记 done | 重新执行/人工处理；不可跳过证据 | operation log、source history | 先于门禁 |
| **预算 / idle** | driver | 任务预算耗尽、无可执行任务、所有任务/key nodes 完成 | `budget_exhausted` / `idle`（完成或等待中规划） | 用户调预算或补任务；不是审批 | plan/事件/operation log | 晚于 drift，早于执行 |
| **protected 字段审批** | PlanStore | 修改 `done_when`、`key_nodes` 等 protected 字段 | 必须有 `approval` 来源；否则拒绝保存 | 人工、O4 review 来源、T22 自动动作需记录 | plan history、`plan.updated` 事件 | 跨阶段不变量；不能被默认值绕过 |
| **发布门禁 REL-GATE-1** | 发布流程（已实现 `release_gate.py`） | 每次发布前检查功能完整性/核心链路/回归/架构/错误集/文档/发布状态 | 每项 `done`/`not_run`/`blocked`；`not_run` 不得默认通过；总体未完成时不得报告通过 | 发布人填写真实证据；tag/push 仍需用户确认 | `release_gate.template.json` + 机器可读 JSON + checklist | 独立于运行期停止状态；见 [TODO.md](./TODO.md)、[RELEASE_CHECKLIST.md](./RELEASE_CHECKLIST.md) |

## 3. T15 停止状态 → 稳定 reason_type

来自 [ambiguity.py](../ambiguity.py)（`STEP_REASON_TYPES`）：

| 停止状态 | reason_type | 直接触发 |
|---|---|---|
| `needs_clarification` | `requirements_unclear` | 需求引用缺失/澄清失败、`_run_clarify` 失败 |
| `revise_required` | `goal_drift_revise` | T19 drift REVISE |
| `human_reproject_required` | `goal_drift_human` | T19 drift HUMAN |
| `human_review_needed` | `human_review_needed` | 待处理 review queue |
| `decision_review_needed` | `decision_review_needed` | DecisionQueue critical trigger |
| `progress_review_needed` | `progress_review_needed` | DecisionQueue progress trigger |
| `review_failed` | `review_failed` | O4/reviewer 失败 |
| `review_blocked` | `review_blocked` | O4 非 PROCEED（非 REVERT） |
| `gate_failed` | `gate_failed` | step/key node 门禁失败/required_missing |
| `failed` | `execution_failed` | executor 失败/无 evidence |
| `budget_exhausted` | `budget_exhausted` | 预算耗尽 |
| `rework_required` | `decision_rework` | 决策改选触发返工 |
| `idle` | `idle` | 无 ready 任务、全部完成、等待中规划 |
| `ok` | `""` | 正常完成 |

中规划 `ReplanOutcome` 默认映射为 `midplan_clarification` /
`goal_drift_revise` / `goal_complete` / `ready`；初始规划
`PlanningResult` 为 `planning_blocked` / `plan_rejected` / `ready`，并在具体
分支使用 `clarify_failed`、`planner_invalid`、`plan_gaps_remain`、
`planner_empty_plan`、`plan_not_confirmed`。`PrepareOutcome` / `RunResult`
也带默认 `reason_type`。

## 4. 同一 run_step 的路由顺序（代码现状）

1. 待处理 review queue → `human_review_needed`
2. T19 goal drift → `human_reproject_required` / `revise_required`
3. 全部任务已 done → `idle`（或关键节点未完成时等待中规划）
4. 预算耗尽 → `budget_exhausted`
5. 无 ready/active 任务 → `idle`
6. review queue 阻塞 → `human_review_needed`
7. 需求澄清 → `needs_clarification`
8. executor → `failed`
9. step gate → `gate_failed`
10. O4 / key node 全量门禁 → `review_failed` / `review_blocked` /
    `gate_failed`
11. 保存任务后 DecisionQueue → `decision_review_needed` /
    `progress_review_needed` / `rework_required`

这只是同一 `run_step` 的检查顺序，不是跨层审批优先级：HITL R3 与 protected
字段等硬边界仍不能被 T22/O4 自动越过。

## 5. 待做边界

- `PLAN-DECISION-1`（部分完成，2027-01-02）：initial/short planner 已能产出
  DecisionRecord，`assumes`/basis 重算/CLI 配置已接；`core.executor` 仍未
  产出决策记录，需后续补执行器协议端。
- `PLAN-GATE-2`：在执行前不可逆动作真实来源建立后，接 irreversible 层与
  O4/人工，避免再造不可达 trigger。
- `PLAN-ASK-1/2`：把 A<n> 问题/回答与关键节点/验收结构化绑定，减少文本
  reason 依赖。
