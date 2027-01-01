# T19 长程目标偏离协议 / 实现说明（2026-12-21）

## 目标

在长程运行中检测 NOW 是否还在朝当前已批准的 `goal` / `done_when` 走。
检测完全结构化、确定性、不调用模型、不使用语义相似度。

## 状态文件

`goal_drift.py` 在 run root 写 `drift.state.json`（原子写 + 临时文件替换）：

- `baseline_goal` / `baseline_done_when`：初始计划基线（优先从
  `plan.history/plan-r0001.md` 读取）；
- `approved_done_when`：当前有效的已批准标准；只有带 `approval` 的
  `plan.updated` 事件才能更新它；
- `approved_done_when_revision`：已经同步过的最新批准事件 revision，
  防止后续手工改 plan.md 被误当成已批准；
- `unmapped_streak`：连续未映射步数，跨重启保留；
- `status`：`active` / `revise_required` / `human_reproject_required`；
- `revise_history`：每次 REVISE 的说明、plan revision、时间；
- `done_when_changes_after_revise`：REVISE 之后带审批的 `done_when` 变化次数；
- `last_warn_key`：WARN 去重键（用于“已批准 done_when 偏离初始基线”告警）。

## 映射规则（不做语义相似度）

NOW 映射到 done_when 必须同时满足：

1. `plan.now` 非空且指向存在的任务；
2. 任务 `done_when` 非空；
3. 它精确等于 `plan.done_when` 中的一条；
4. 它在 `approved_done_when` 中存在。

不满足任一条就是 `unmapped`。O1 的 `validate_plan` 通常挡住已保存坏 plan，
所以 T19 还会在以下时机检查：

- driver 启动/每步执行前（loaded plan、旧版或手改 plan）；
- `short_planner` 提案保存前（新 `done_when` 不在已批准集合时返回
  `revise_required`，不写入 plan）；
- 审批 revision 后同步 approved 集合。

NOW 使用 driver 同一个有效任务规则：`plan.now` 指向未完成任务时用它；否则
若恰有一个 `active` 任务则取该 active 任务；否则取
`readiness(plan).ready[0]`。因此 `plan.now` 为空但存在 ready 任务或唯一
active 任务时不会被误判为 unmapped。所有任务 done 时执行**终态检查**：所有 done 任务的
`done_when` 必须命中已批准集合；通过则 driver 返回 idle，不通过返回
`revise_required`，不留下从最后一次任务完成到结束的检查空档。终态检查只
验证结构化映射，不替代 gate/O4 的语义验收。

## 三档规则

默认阈值在 `DriftPolicy` 中，不写死进 plan：

| 档 | 判据 | 动作 |
|---|---|---|
| WARN | ① approved `done_when` 与初始基线不同（有审批变更）；或 ② unmapped 连续 1..limit-1 步（还没到 REVISE） | 记录 `drift.warn` 和操作日志后继续；目标变更告警按新的 approved 集合去重一次，unmapped 每步告警 |
| REVISE | 连续 3 步 unmapped（可配置） | driver 在执行 executor 前返回 `revise_required`，不跑 gate/review/不改源码；要求写 `REVISE:` 说明 |
| HUMAN | REVISE 之后带审批的 `done_when` 变化达到 2 次（可配置） | 返回 `human_reproject_required` 停机；人工重新立项/审批，不自动批准 |

> 旧版 WARN 规则“多 done_when 中 NOW 只映射 1 条”已移除：当前 O1 用
> 单字符串 `Task.done_when` 且校验 NOW 必须映射到 `plan.done_when`，
> 导致正常多标准任务每步都会命中，变成无意义噪声。

## 审批与 REVISE 入口

- 改 `goal` / `done_when` / `constraints` 仍由
  `PlanStore.save(..., approval=...)` 保护；无 approval 抛 `ApprovalRequired`。
- Driver API：
  `driver.submit_revise(reason, goal=None, done_when=None, approval=None)`；
  会记录 `drift.revise` 事件、`REVISE:` 说明并清空当前 unmapped streak；
  改保护字段时没有 approval 仍然失败。
- 人工入口：
  ```bash
  python3 t15_human.py drift-revise --root <repo> \
      --reason "为什么修改范围" [--goal "新目标"] \
  [--done-when "判据1" --done-when "判据2"] \
      [--approval "人工审批记录"]
  ```
- HUMAN 重新立项入口：
  ```bash
  python3 t15_human.py drift-reproject --root <repo> \
      --reason "为什么重新立项"
  ```
  调用 `T15Driver.reproject`/`GoalDriftMonitor.reset_human`，把当前 plan
  作为新基线并清空 revise 计数；只允许在 `human_reproject_required` 状态
  执行。HUMAN 状态下直接 `drift-revise` 会被拒绝。
- CLI 在 `run_step`/`run` 遇到 `revise_required` /
  `human_reproject_required` 时打印对应恢复提示并返回非 0；headless 不自动
  批准目标修改。
- HUMAN 状态不会自动解除：需要人工重新立项（新 root/重新 prepare）或后续
  显式审批重置；目前没有自动 reset-human 入口。

## T15Driver 接入顺序

- `prepare()`：保存初始 plan 后覆盖初始化 drift baseline/state；
- `run_step()`：所有任务未完成时先 `observe(plan)`；
  - WARN：记录 `drift.warn` 后继续原流程；
  - REVISE/HUMAN：写对应事件/操作日志并直接返回非 ok 的 `StepRecord`，
    executor、门禁、review 都不会执行；
  - 正常：继续原流程；
- `replan()`：构造新任务后、保存前检查提案任务映射；未命中已批准集合返回
  `ReplanOutcome("revise_required", ...)`，不静默保存；
- 状态文件跨重启恢复，不依赖进程内存。

## 事件

`plan.events.jsonl` 追加：

- `drift.warn`
- `drift.revise_required`
- `drift.human_required`
- `drift.proposal_unmapped`
- `drift.revise`

操作日志写双语 `run.log.md` 记录，回滚提示沿用 plan history/源码回滚机制。

## 验证

`tests/test_goal_drift.py` 覆盖：

- 正常多标准映射不 WARN；基线 done_when 变更 WARN 去重；unmapped 早期 WARN；
- 连续 3 步 unmapped → REVISE，重启后保持；
- REVISE 后两次审批 done_when 变化 → HUMAN；
- `unmapped_tasks` 提案检查；
- driver 正常 WARN 后仍执行、REVISE/HUMAN 在 executor 前阻断；
- short replan 提案未命中批准集合时不保存；
- `submit_revise` 改 goal 无 approval 抛 `ApprovalRequired`，有 approval 才保存；
- 人工 CLI `drift-revise` 记录；
- accepted A/B/C 初始 plan 快照的 NOW 均精确映射，无 REVISE/HUMAN 误报。
- `plan.now` 为空但有 ready 任务时使用 ready 任务映射；全 done 执行
  终态 done_when 映射检查；
- 已批准 done_when 同步有 revision 去重，后续手工改 plan.md 不被信任；
- HUMAN 可经 `reset_human`/`reproject` 显式重新立项，HUMAN 下直接
  `submit_revise` 被拒绝；
- 预算预警和 DecisionGate progress 阈值不再达到后每步重复触发（见文末）。

## 当前边界

- 本实现尚未在 3 条真实长任务上重新跑一遍完整 T15+T19 轨迹；
  accepted plan 初始快照验证已通过，但长程真实模型轨迹的 WARN/REVISE 行为
  需要在后续真实运行中观察。
- 不改变 T20 默认 auto reviewer、不改变 T15 已接受的 A/B/C 夹具。
- 语义漂移（任务文字变了但 done_when 未变）不在本协议范围内；T19 只做
  结构化映射，不做语义推测。

## 实测记录（2026-12-21）

1. 4 个 driver 场景全部符合预期：
   - 正常双 done_when 任务：2 次 WARN，无 REVISE，正常完成；
   - short planner 提案新 done_when：先 `revise_required` 不保存；经
     `submit_revise(..., done_when=..., approval=...)` 后恢复并完成 T2；
   - 连续未映射（limit=2）：第 2 步在 executor 前阻断为 `revise_required`；
   - 两次带审批的 done_when 变更：返回 `human_reproject_required`。
2. 真实模型小任务 smoke：
   - 第一次：T1 正常完成，但完成后 short planner 仍生成任务并改写
     done_when（多加“函数体”），T19 正确阻断为 `revise_required`；
   - 调整：`build_short_prompt` 展示全部任务状态/证据，并要求新任务
     `done_when` 逐字复制窗口 done_when 或写 Dn 序号；`replan` 先检查已 done
     任务 id 冲突，再检查 T19 unmapped；
   - 第二次：T1 完成 + WARN 记录后 `run: completed`。

仍待做：在 3 条真实长任务上重跑并观察 WARN/REVISE 的实际频次；真实模型仍
可能不遵守 `tasks=[]` 规则，届时 T19 继续 fail-closed。

## 三条真实长任务验证（2026-12-21）

用 `acceptance/runs/reproduce_initial.py` 重建 A/B/C 初始工作区，以当前
T15 + T19 + 默认 auto reviewer 分别跑 `t15_cli --headless --yes --run --steps 12 --review-mode milestone`：

| 任务 | 结果 | 测试 | T19 |
|---|---|---|---|
| A | `run: completed` | 30 passed | 3 次 WARN，0 次 REVISE/HUMAN |
| B | `run: completed` | 56 passed | 3 次 WARN，0 次 REVISE/HUMAN |
| C | 三项任务均 done、`needs_clarification` | 6 passed | 3 次 WARN，0 次 REVISE/HUMAN |

结论：

- 三条真实任务都没有被 T19 误拦；每个任务完成前只映射到 1 条
  done_when（共 7 条），按协议记一次 WARN 后继续，未触发 REVISE；
- 注意：以上验证是在旧 WARN 规则下跑的，3 次 WARN 来自已移除的
  “NOW 只映射 1 条”判据；修复后的单测确认普通多标准任务不再 WARN。
- C 的任务/源码/测试都已完成，但所有任务完成后的 short planner 偶发返回
  gaps（复调同一请求又返回 `tasks=[]`），导致 `T15Driver.run` 返回
  `needs_clarification` 而非 completed；这是 T15 短程重规划的模型波动，
  不是 T19 阻断；
- 已把 `RunResult.reason` 及 short planner gaps 透出到 CLI，避免只看到
  `run: needs_clarification` 不知道原因；
- T22 全自动模式未来会把这这类 `needs_clarification` 停止条件转成交接文档
  + 子 agent 决策，当前不实现。

### 修复 WARN 后复跑（2026-12-21）

重新用 `reproduce_initial.py` 生成全新 A/B/C 工作区，按同样参数复跑：

| 任务 | run 结果 | 测试 | drift.warn | T19 阻断 |
|---|---|---|---|---|
| A | `failed`（T3 executor `E_BAD_SOURCE`） | 28 passed, 2 failed | 0 | 无 |
| B | `needs_clarification`（short planner gaps：只读校验说明） | 56 passed | 0 | 无 |
| C | `completed` | 6 passed | 0 | 无 |

结论：

- WARN 噪声修复生效：三条真实任务均 0 次 `drift.warn`，T19 无误拦/REVISE/HUMAN；
- A 的失败是 T15 executor 多次 `bad_source_retry` 后 `E_BAD_SOURCE`，不是 T19；
- B 三项任务/测试均完成，但 short planner 返回 gaps（模型仍可能偏离
  `tasks=[]` 规则），`needs_clarification` 保留并透出原因；
- C 正常 complete；注意该次计划把 T1 的 done_when 重复赋给了 T2/T3，
  T19 的成员映射检查不会判定这种“合法但重复”的规划，属于 planner 质量问题；
- 这些剩余波动在 T15 planner/executor 侧，T22 全自动模式可作为后续承接。

### T15-F4 一键复跑（2026-12-21）

`tools/rerun_real.py` 实跑 A/B/C：A 三任务完成、30 tests 通过但 short
planner 完成后返回 gaps 导致 `needs_clarification`；B completed（56 passed）、
C completed（6 passed）。三条 `plan.events` 均无 `drift.*`（0 WARN /
0 REVISE / 0 HUMAN），无预算预警，DecisionGate progress 触发 0 次；
A 的停止不是 T19，accepted 夹具未变。

## 分档决策机制 review（2026-12-21）

除 WARN 外逐项检查后，修复了以下类似“阈值恒真/死路/噪声”问题：

- **T19 REVISE**：
  - 原 `_map_now` 只看 `plan.now`，但 driver 在 `now` 为空时会用
    `readiness().ready[0]` 执行；合法 plan 可能被连续记 unmapped。已改为
    使用同一有效任务规则；全任务 done 执行终态 done_when 映射检查。
  - 残余语义：`unmapped_streak` 按 `observe` 调用次数计数，失败重试同一
    NOW 也会累计；当前正常 plan 不产生 unmapped，暂未改，后续如需严格按
    distinct NOW 可加 step key。
- **T19 HUMAN**：
  - 原 `_sync_changes` 在最新批准事件后直接把当前 `plan.done_when` 当
    approved，可能把后续手改 plan.md 误认为已批准；已增加
    `approved_done_when_revision`，只处理新批准事件 revision 对应的快照。
  - HUMAN 状态此前无恢复入口且 `submit_revise` 会表面清状态后再次被挡住；
    新增 `drift-reproject`/`reset_human`，并拒绝 HUMAN 下直接 `drift-revise`。
- **预算预警（T15）**：`_maybe_warn_budget` 原 key 是
  `(plan.revision, "tokens")`；plan revision 每步变化，阈值一旦达到每步
  重复写告警。已改为按 `(tokens 预算, warn_ratio)` 去重。
- **DecisionGate progress（O6）**：`decision_step_limit`/
  `decision_artifact_limit` 原为累计值，达到后每个后续步骤都重新触发
  progress 复审；已在 decisions.json 持久化 progress 基线，并在一次
  progress 验收完成后重置基线，使阈值按周期重新计数。
- **接线缺口（2026-12-31 发现，2027-01-01 处理）**：
  - O4 `checkpoint_review.review_triggers` 原声明 commit/merge/changed_goal/
    failures/budget/error/irreversible 等 trigger，但 T15Driver 只按
    marked_done/milestone 调用 review；2027-01-01 已将触发范围收窄为
    marked_done/milestone，并删除其余无事件声明（V11-T15-R6）。
  - DecisionGate `review_trigger` 的 `milestone_done`/`budget_exhausted`
    原从未由 T15Driver 传入；2027-01-01 已在配置 progress 验收时接线
    （V11-T15-R7），证据见 `acceptance/v11-t15-r6-r7-2027-01-01/`。
  - `critical` 按 O6 协议把全部 open decisions 一起打包，不是“误带
    non-critical”，本轮未改。


## 2026-12-31 三档驱动验收补充

在真实 `T15Driver` + `PlanStore` + `GoalDriftMonitor` 上增加确定性验收场景
（T19 按设计不调用模型，executor 为可控 stub，真实文件写入验证阻断前后副作用）：

- 已批准 done_when 变更（D1,D2 → D1,D2,D3）：`drift.warn` 后继续执行 T1/T2；
- 手工写入未审批 D3：连续 2 次 WARN 后第 3 次在 executor 前
  `revise_required`；executor 调用停留在 2 次，`submit_revise` + approval 后
  T1/T2 继续完成；
- REVISE 后两次带审批 done_when 变更：`human_reproject_required` 且 executor
  调用 0 次，HUMAN 下 `submit_revise` 被拒绝，`reproject` 后恢复；
- 真实 full runtime 的 agent-longrun 4 任务与 agent-pap 首轮 6 任务
  `plan.events.jsonl` 均为 0 条 drift 事件（正常路径无误报）。

证据：`acceptance/t19-goal-drift-2026-12-31/`。仍待长期真实项目自然触发
漂移的频次观察。
