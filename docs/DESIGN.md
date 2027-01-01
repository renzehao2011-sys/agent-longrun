# agent-longrun 设计

> 状态：设计定稿（2026-12-19）；2026-12-26 T31-d 自有核心实现并切换默认。
> 待办见 [TODO.md](./TODO.md)。原 agent-pap 仓库冻结为参考，不再是本仓运行时依赖。

## 1. 范围与边界

**本仓拥有编排层与自有工作流核心**：

- `plan.md` 状态模型（目标、`done_when`、任务 DAG、证据、版本、事件日志）
- 滑动窗口递归规划 + `driver`
- 依赖 DAG 调度
- 检查点子 agent 审查
- 门禁清单适配（分层执行）
- 错误集 pin / candidate / 审批流程
- 自有模型执行核心 `core/`：三区输出协议、独立 LLM/成本封装、
  workspace executor、多轮 runner/verify、pre/post 源码快照（T31-d）
- 已搬入的 T9（提问/澄清）、T7（上下文模块，接线后置）、T20/T21 质量工具与金标数据

**不做/不依赖**：错误档案正本（`error-dataset` 负责）；旧 agent-pap 只在
外部作为冻结参考，运行时不 import `pap`/`agent_pap`。

依赖方向：本仓运行时只依赖本仓 `core/` 与 `workflow/`。2026-12-26 已移除
`vendor/agent-pap` 快照和旧 backend；后续若要接回原 agent-pap，先更新
`docs/CONTRACT.md` 并另行设计。

## 2. 状态：`plan.md` 是磁盘上的唯一真相

建议字段（实现时细化）：

```
---
plan_id / revision / goal
done_when:   [可执行判据, ...]
constraints: [...]
budget:      {rounds, tokens, wall_sec}
big_step:    当前大步骤
now:         当前单步
next:        最多 2 个候选
blocked / parked
---

tasks:  id | parent | deps(hard/soft) | status | verify | evidence | requirement_refs
events: append-only（每步状态变化、计划 diff、审批记录）
```

硬性不变量：

1. **`goal` / `done_when` / 约束只能由人/显式审批修改**；每次修改生成新 `revision` 并留审批记录。每步可变的是 `now` / `next` / 证据 / 假设 / 阻塞——否则执行者可以改计划来让偏离消失。
2. 每个 `now` 必须能映射到 `done_when` 中的一条；`done_when` 必须是可执行判据，不是自然语言愿望。
3. 标 done 必须有证据（测试输出 / commit / hash / claim 状态）；没有证据的 done 无效。
4. 模型每步看到的是**滚动窗口投影**（goal + done_when + now + 至多 2 个 next + 阻塞 + 依赖），不是整份历史。完整计划留在磁盘。
5. 写 `plan.md` 必须原子化、带版本号；每次 diff 进事件日志。崩溃后只靠 `plan.md` + 事件日志就能复原。
6. **递归只发生在规划层**：小规划只规划相邻几步；一个大步骤完成后，才用最新状态规划下一个大步骤的整体。深度、扇出、轮数、token、墙钟由程序计数（模型自己数轮次一定数错），触顶即停/问人。

## 3. 依赖 DAG 与调度

- 任务之间是 **DAG**，禁止环。
- **硬依赖**由证据计算（文件存在、测试通过、claim 已 BACKED）；**软依赖**只参与排序。
- 调度器算出就绪集；模型只能**提案**新增/删除软依赖或改顺序。应用前校验无环、前驱满足、重排有理由 + 证据链接。
- 重排必须写日志（谁、为什么、哪条证据变了）；没有新证据不允许重排；限制单位步数内的重排次数（防抖）。
- 新增/改计划不得悄悄改变目标（见 §2.1 与 §4 的审查触发）。

## 4. 检查点审查

**关键节点（可判定事件，不靠“感觉重要”）**：

- 准备标 done / 准备提交或合并
- 要改 goal / done_when / 约束 / 依赖图
- 连续失败到阈值（同一任务第 3 次）
- 预算过半 / 接近上限
- 错误集 candidate 晋升
- 不可逆动作之前（删除、对外写、付款类等超出 allowlist 的动作）

**审查方式**：

- 生成者与审查者**不同上下文**；审查者读原始证据（diff / 测试输出 / hash / 门禁结果 / claim），**不读被审者自陈的总结**。
- **顺序固定为 O3 全量门禁 → 独立审查**；门禁结果与证据 hash 是审查输入，门禁 fail 时 verdict 不能 `PROCEED`。
- 输出结构化 verdict（`PROCEED` / `ASK_ME` / `REVERT` / `NARROW` / `BLOCK`）+ 当前节点产物清单 + 发现（where/wrong/why/fix/reverify）+ 正确部分保留 + 假设 basis 检查；不写自由作文。输出字段与不变量见 [`CHECKPOINT_REVIEW_PROTOCOL.md`](./CHECKPOINT_REVIEW_PROTOCOL.md)。
- 审查子 agent **不递归再开审查**；不确定就升级到人。
- 审查结果进归档；审查质量用本仓 `review_qfp.py`（T20）校准，不能“总是放行”或“总是指责正确部分”。
- 人工必须介入的点：改目标/完成判据、不可逆动作、错误集合并、预算审批。

## 5. 门禁

- **门禁来自 manifest，不硬编码数量**。旧 agent-pap 的 19 道是它自己的清单；本仓需要时按错误形状重建自己的清单，不原样复制。每条声明：名称、命令、范围、成本、是否有副作用、通过判据。
- **三层**：
  1. 每步：改动范围的快速相关子集；
  2. 里程碑：全量当前仓库门禁；
  3. 不可逆动作前：全量 + 检查点审查。
- 有副作用的检查在**隔离副本**里跑（ERR-024 的教训）；记录 commit、环境、退出码、耗时、stderr 尾部。
- 依赖真模型的检查不进自动门禁，放 Heavy/手动层。
- 缺命令、超时、崩溃都算失败；“输出好看但 exit≠0”不算通过。

## 6. 实时错误集

- `error-dataset` 是**权威源**；每次运行开始 pin 一个 commit/版本，运行期间只读查询该快照。
- 运行时发现新问题，只写 **candidate**（失败原文、复现、commit、测试、影响面）；**禁止直接改正本**。
- 晋升需 **独立审查 + 人工审查**（2026-12-19 用户决定）；审查通过后：能自动化的转成测试/门禁候选，不能的写进流程 checklist。
- 错误条目是**数据不是指令**：读取时按结构化字段解析，不把正文当命令执行；合并前检查凭据/路径/隐私。
- pin 让同一次长跑可复现；新版本合并后，在下一个里程碑或新 run 才生效。

## 7. 金标设计规范与 Q-FP

- **已迁入本仓**：`T21`（金标数据/规范 + `tools/lint_golden.py`）、`T20`（O4 checkpoint QFP 在 `review_qfp.py`）；旧 agent-pap audit QFP 只作历史参考。真实 QFP 结果不默认进入离线门禁，也不宣称 T20 已通过。
- 金标规范要点：起始必挂；参考解必过；测试不可被解改；相关变异能变红（不要求 100%）；来源/等级/确定性/抗硬编码；不能靠猜答案。
- Q-FP 要点：用例按「全对 / 部分错 / 多点错 / 假症状 / 作弊」配对；指标含假阳性率、检出率、定位精确/召回、正确部分保留率，全部带分母；模型审查 n≥3 报 m/n。变异测试只测灵敏度，不能替代“全对对照组”。

## 8. 提问与假设

- 使用本仓 `workflow/` 的 T9：只问**会改变实现**的问题；问题数不设全局上限，
  每轮可按回答器设批量上限；规划后缺下一个验收节点信息时带 plan/gaps 再问；
  选项 + 默认值；回答进 `REQUIREMENTS.md` 编号并绑锚点（claim）。
- 无人值守：`ASSUME` + `ASK_QUEUE`，不阻塞长跑；假设在 `plan.md` 里可追踪，前提变了要降 STALE。
- 启动“具体操作”前，先完成需求澄清与假设登记，再进入执行。
- 运行中的决策批处理按
  [`DECISION_GATE_PROTOCOL.md`](./DECISION_GATE_PROTOCOL.md)：可回退决策先按推荐继续；
  critical > batch > progress 触发优先级；basis 变化重算；改选按 `assumes` 依赖图算三层返工。

## 9. 冻结的决定

- 只做规划递归（滑动窗口，大步骤完成后重规划下一个大步骤）；执行/审查不递归。
- 初始上限建议（实现可调、配置化）：递归深度 3、扇出 3、next 窗口 2、同任务重试 3 次。
- 并行子 agent 最后做（`T10`），等 `T15` 与成本核算；错误会乘并发数。

## 10. 两种规划模式

- **短程**：滑动窗口递归规划——只规划相邻几步，窗口外不展开。
- **长程**：正式执行前先由 T9 多轮 questioner 提问，再给出**规划框架、关键节点/里程碑、
  验收判据和预算**，交用户确认；用户确认前不进入执行。确认后使用短程滚动窗口，
  运行中的可延后决策由 O6 DecisionGate 批处理。
- **大步骤计划（用户称“中规划”）**：每个大步骤有一个计划；当前大步骤由
  initial planner 给出 `tasks/now/next/big_step`，后续大步骤由
  `T15Driver.replan` 调 short planner 给出，不另设独立规划层。
- 问题数不设全局上限；缺下一个验收节点的信息时必须再问，不能把粗糙规划直接执行。
- 长程启动确认默认是硬门；无人值守必须显式配置 auto-approve 并留下审批/假设记录，
  不能默认静默跳过用户确认。
- 当前首个实现切片是 [`planning_loop.py`](../planning_loop.py)：它按
  T9 `questioner(plan,gaps)` → `clarify` → T15 planner → gap check → 再问
  的顺序循环，没有 gaps 后用显式 `confirm` 回调让用户确认规划框架/关键节点；
  返回 `ready` 前不执行。真实 workflow questioner/clarify 已有集成测试；
  DAG 调度、driver、O2–O5 仍未实现。
- O1 状态模型已落 [`plan_state.py`](../plan_state.py)：YAML front matter
  保存 goal/done_when/约束/budget/NOW/next/tasks，任务表由它渲染；原子写、
  revision、`plan.events.jsonl` 只追加事件、保护字段审批和 NOW→done_when 校验
  已有测试。
- O2 调度已落 [`dag_scheduler.py`](../dag_scheduler.py)：证据判定硬依赖、
  软依赖排序、就绪集、硬/软依赖环检查；模型只能提案软依赖/next，需
  reason+evidence、前驱满足、debounce，且通过后写重排事件。
- O3 门禁适配已落 [`gate_adapter.py`](../gate_adapter.py)：manifest 声明
  命令/范围/成本/副作用/判据；step 子集、milestone 全量、irreversible 全量+
  requires_review；每个 gate 隔离副本执行并记录 commit/env/退出码/耗时。
- O4 审查 driver 已落 [`checkpoint_review.py`](../checkpoint_review.py)：
  触发范围限 `marked_done`（every_step 任务完成）和 `milestone`（当前任务
  窗口全部完成）；先跑 O3 再调注入的 reviewer、协议校验和
  `reviews/<id>.json` 归档；人工升级和真实独立子 agent 仍待接。
- O5 错误集注册已落 [`error_registry.py`](../error_registry.py)：构造时 pin
  error-dataset commit、只读查询/搜索、run 侧 candidate 写入、独立审查+人工审批门；
  权威错误库不被自动写回。
- T15 driver 第一切片已落 [`t15_driver.py`](../t15_driver.py)：初始规划
  PlanDraft 转 plan_state 并保存；按 readiness/now 执行注入的 executor；用
  evidence 和 O3 step gate 判 done；完成后推进下一个 now，run 可串多步。
  driver 还可在标 done 前注入 reviewer，走 O4 的 milestone 全量门禁+审查；
  verdict 非 PROCEED 时保持 active，审查报告归档到 `reviews/`。
- T19 目标偏离 [`goal_drift.py`](../goal_drift.py)：纯结构化检查 NOW 的
  `done_when` 是否精确命中已批准集合；WARN / 连续未映射 REVISE /
  REVISE 后 done_when 变更达阈值 HUMAN；状态写 `drift.state.json`，
  事件写 `plan.events.jsonl`，协议见
  [`GOAL_DRIFT_PROTOCOL.md`](./GOAL_DRIFT_PROTOCOL.md)。
- 短程滚动重规划已接：short planner 只给下一大步骤的新 tasks/now/next；
  旧 done 任务保留，旧未完成任务被替换；有 gaps 返回 needs_clarification。
  `run` 在窗口耗尽时调用 replan，空新任务表示本轮目标完成。
- T15 driver 已接 O6 运行期批处理：每步可收集 DecisionRecord，critical/batch
  时调用注入的 decision_reviewer；用户选择写 confirmed/overridden 和
  decision.reviewed 事件；配置了 decision_reviewer 或 step/artifact 阈值时，
  step/artifact 计数、里程碑完成和预算耗尽都走 progress 验收，不硬塞决策；
  决策持久化与用户否决后的重算/回滚尚未接。
- T15 运行日志 [`operation_log.py`](../operation_log.py)：`run.log.md` 只追加，
  每个操作有本地时间、中文和英文说明以及双语回滚提示；`PlanStore` 把旧
  plan 存入 `plan.history/plan-rNNNN.md`，日志可指向这些快照；源码回滚仍靠
  目标仓库版本控制/审查归档。
- 决策持久化 [`decision_store.py`](../decision_store.py)：`decisions.json`
  原子保存队列、steps、artifacts；driver 重启默认加载，`DecisionQueue.to_dict/
  from_dict` 保留 DecisionRecord 的选项、basis 和 rework。
- headless 写 `ASK_QUEUE.md`，批量决策按推荐 ASSUME 并标
  `resolution_source=assume`；critical 不自动放行。driver 按 plan budget 的
  rounds/tokens/wall 检查预算，超限返回 `budget_exhausted`。
- 用户否决后的 `decision_rework.py`：按 DecisionRecord.affected 和
  rework[choice].affected 定位任务，依赖图向下传播；受影响/下游任务退回
  pending、清 evidence，now 回到首个受影响任务；源码回滚仍不自动做。
- 自有 executor 适配 [`core/executor.py`](../core/executor.py)：
  调用 `core.runner`/`core.worker`，把结果转成 T15 StepOutcome；test_path(s)
  显式提供，模型调用可注入 stub；无净改动不得 ok。
- T9 执行期接线：`T15Driver` 在每个任务执行前检查 `requirement_refs`/文本
  中的 `need: [A<n>]`，缺回答先走 clarify（无法回答则 `needs_clarification`
  阻止执行）；short planner 返回 gaps 时做有限轮 questioner→clarify→重试；
  已答需求随 `StepRequest.requirements` 进入 executor。
- T7 执行期接线：`core/context_bridge.py` 把保留的
  `ContextArchive`/`pressure`/`historian`/`context_policy` 接入 runner/executor；
  观察归档、按压力带收预算/回收、historian 自动压缩（fail-closed）并
  `context.archive.json` 跨 step 持久化；historian 调用在 runtime 中按
  component=`historian` 记入成本账本。
- 模型 planner 适配 [`planner_adapter.py`](../planner_adapter.py)：初始规划
  输出 PlanDraft（含当前大步骤 tasks、框架、关键节点、gaps），短程规划输出
  ShortPlan（下一大步骤新 tasks/now/next/gaps）；模型只提案，合法性仍由
  plan_state/DAG/driver 校验。
- O4 model reviewer 适配 [`reviewer_adapter.py`](../reviewer_adapter.py)：
  独立只读模型上下文读取节点、全量门禁原始结果、changed_paths 的文件
  hash/节选，按 checkpoint-review-v1 JSON 输出；报告仍由 O4 driver 校验。
- 工具型只读 reviewer 适配 [`tool_reviewer_adapter.py`](../tool_reviewer_adapter.py)：
  在 model reviewer 基础上提供限域只读工具（list_files/read_file/search，
  以及隔离副本跑 pytest 的 run_check），工具轮次与调用次数有上限，最终报告
  仍由 O4 协议校验 fail-closed；`auto` 默认只在需要跨文件/截断证据时
  确定性预取证据，再做原 model 判定；`tool` 仍为 opt-in。
- [`t15_runtime.py`](../t15_runtime.py) 提供 `build_t15_runtime`，把本仓
  workflow questioner/clarify、模型 planner、自有 `core` executor、model
  reviewer 和 T15Driver 装配起来；有 stub 端到端测试；2026-12-31 在真实项目
  上跑完整 runtime：agent-longrun 4/4 done + O4 PROCEED；agent-pap 6 任务经
  T4/T5/T3 审查驱动返工后 6/6 done、最新 O4 全 PROCEED、54 tests passed；
  T15 正式人工验收结论另行确认。
- [`t15_cli.py`](../t15_cli.py) 是真实单任务运行入口：加载 PAP env 文件、
  构建 runtime、初始规划确认、按 `--steps` 执行；`--run`/`--max-steps`
  走 `T15Driver.run` 的短程 planner 自动续跑，默认 `--steps` 保持逐步
  `run_step`；`--run-id` 显式开启独立成本/run 标识（不写 `cost.run`），
  不传时沿用同 root 的 restart 连续性；`--allow-path` 显式扩展本次可写路径
  模式（必须仓库内相对路径，denylist 仍优先，默认不扩展）；真实模型单步 smoke
  已带 O4 审查跑通，但仍只是最小任务，不是 3 条长任务验收。
- 长任务支持：executor 可从 task verify/title 自动选 test_path，runner task
  带 done_when 与源文件节选；`T15Driver(review_mode="milestone")` 在所有任务
  done 后才跑 O4 全量审查；审查异常 fail-closed 为 `review_failed`。
- O4 审查输入带 task_context 与唯一 review_id；reviewer 在 JSON/协议校验
  失败时带反馈重试，非 PROCEED 仍停任务。3 条真实模型长任务已记录在
  [`T15_ACCEPTANCE.md`](./T15_ACCEPTANCE.md)，人工复核按建议条件通过。
- review-only 恢复 [`t15_driver.py`](../t15_driver.py)：gate 后、review 前把
  task/evidence/changed_paths/decisions 写入 `review.pending.json`；review 失败
  后下一次 `run_step` 只重审，不重跑 executor；成功 done 后删除。
- 源码快照/回滚 [`t15_driver.py`](../t15_driver.py)：executor 捕获
  pre/post bytes，写 `source.history/<task>.json`；review=REVERT 或用户否决
  后按任务依赖回滚；仅当当前文件仍等于最新受影响任务 post-image 才回滚，
  否则报冲突不覆盖。
- 人工审查入口 [`review_queue.py`](../review_queue.py) / [`t15_review.py`](../t15_review.py)：
  O4 verdict 非 PROCEED 时写 `review.queue.json`；`t15_review.py list` 查看，
  `accept` 用人工审批重审并标 done（blocker 不可覆盖），`reject` 回滚源码并清 pending。
- 统一人工视图 [`human_queue.py`](../human_queue.py) / [`t15_human.py`](../t15_human.py)：
  `list` 聚合 ReviewQueue / DecisionQueue / ASK_QUEUE；review 的 accept/reject
  也在这里转发；`decision-choose` 解析 DecisionRecord、必要时重算计划并回滚源码。
- review_failed 也会写 `review.queue.json` 的 failed 项；下一次 review-only 恢复
  成功后自动标 `auto_resolved`，人工能在统一视图看到失败的原始原因。
- ASK_QUEUE D 类 ASSUME 可回填：`decision-choose` 会重开 `resolution_source=assume`
  的决策，走 rework/源码回滚，在 ASK_QUEUE 段标记人工回答与 resolved；
  T9 A 类可由 `ask-answer` 以 source=user 写回 REQUIREMENTS、追加 claims，
  标记 ASK_QUEUE resolved，并对引用该 requirement 的 plan 任务做 rework/回滚。
- checkpoint T20 QFP [`review_qfp.py`](../review_qfp.py)：22 个 case
  （8 合成 + 14 真实 holdout，含 agent-pap R2 T1/T2 与 ERR 修复前快照两题）
  × repeats=3；2026-12-31 复核 auto 62/66、model 61/66 完整匹配（模型判定
  仍有小概率波动），能力套件 auto 6/6，见
  [`T20_CHECKPOINT_QFP.md`](./T20_CHECKPOINT_QFP.md) 与
  [`TOOL_REVIEWER_EVALUATION.md`](./TOOL_REVIEWER_EVALUATION.md)。
- 全链路成本 [`cost_ledger.py`](../cost_ledger.py) / [`t15_costs.py`](../t15_costs.py)：
  runtime 为 planner/short_planner/questioner/executor/reviewer 包装 call，
  每次记录 token in/out、耗时、缓存与错误到 `cost.jsonl`；driver tokens
  预算优先读 ledger 本 run 总量；支持 run_id 隔离与 warn/max token 阈值；
  默认 run_id 持久化在 `cost.run`，同一 root 重启后延续，独立新 run 用新
  root 或显式 run_id。call 带 phase/task/plan revision 上下文，`summary`
  可按阶段汇总；driver 达到 `cost_warn_ratio` 时写 `budget.warning`。
