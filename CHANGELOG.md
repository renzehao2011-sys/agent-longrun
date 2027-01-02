# 变更记录

## [v1.2] - 2027-01-02

主题：**规划闭环、受控全自动与发布门禁**——T15 关键节点/滑动窗口/澄清/
决策生产、GATE-2 O4+HITL 审批与不可逆保护、T22 受控恢复、REL-GATE-1
发布门禁，以及真实模型小样本 smoke/校准和两轮合并前 review 修复。
默认执行栈（core/text、reviewer auto、historian 8/2、max_turns=12）不变，
WINDOW-1 prompt 上限 3/40/12000 保留，不移动旧 tag。

- 发布门禁 CI 与真实模型验收（2027-01-02，wip 分支）：新增
  `.github/workflows/release-gate.yml`（`v*` tag push/workflow_dispatch，
  读取 `release-gate.json`，缺失或未通过即失败）；真实模型
  `deepseek-flash` T15 smoke（prepare→executor→pytest，`f` 返回 2）与
  ASK/decision/replan/HITL risk reviewer 小样本校准完成，记录在
  `acceptance/real-smoke-2027-01-02/RESULT.md`；新增 workflow 测试，
  `./run.sh` 当前 **534 passed**。
- 增强批次（2027-01-02，wip 分支）：T22 handoff 增加 open review_queue
  与 HITL params 摘要；test basis 兼容 `test-result:PASS/FAIL <paths>`
  和空白分隔 `tests:` 路径；StructuredGap 增加
  `state_observation`/`state_recovery` 类别并纳入 T22 stop-only；同步
  DECISION_GATE_PROTOCOL；新增测试，`./run.sh` 当前 **533 passed**。
- 第二轮 postfix review 修复（2027-01-02，wip 分支）：`_write_pending_review`
  先按 id 去重以避免重复决策导致序列化 ValueError；不可逆 O4
  human_required 写 pending review 并加入 review_queue 以保留
  accept_review 恢复路径；planner 重复 id 不同内容记录
  decision.proposed_conflict 而不覆盖；补测试与文档参数说明；
  `./run.sh` 当前 **531 passed**。
- 合并前 review 修复（2027-01-02，wip 分支）：executor 产出重复 decision
  id 冲突在保存前 fail-closed，同内容幂等跳过；非法 rework 归入
  E_BAD_DECISION；不可逆 O4 human_required 转 human_review_needed；
  Worker file.write 授权参数加入 content_sha256 绑定审批内容；同步
  T22_HITL/T22_FULLAUTO 文档；新增测试，`./run.sh` 当前 **529 passed**。
- 批量收尾 T22 handoff/文档/测试（2027-01-02，wip 分支）：T22 handoff
  增加当前 HITL pending/blocked 请求列表与 approve/resume 提示；同步
  AMBIGUITY_DECISION_MAP/T22_FULLAUTO 到当前 8 个 stop、HITL 审批模式、
  executor 决策生产和 REL-GATE-1 已实现状态；release_gate 模板测试改用
  绝对路径；`./run.sh` 当前 **524 passed**。
- 规划 P2 `PLAN-GATE-2` T22 review_failed 停点（2027-01-02，wip 分支）：
  T22 SUPPORTED_STOP_STATES 增加 review_failed，ACTION_BY_STOP 仅 stop；
  handoff 增加审查失败人工重试提示；parametrized 测试扩为三类；
  `./run.sh` 当前 **523 passed**。
- 规划 P2 `PLAN-GATE-2` HITL pending 路由（2027-01-02，wip 分支）：
  executor note 含 `HITL pending` 时 driver 返回 `human_review_needed`
  并保留 request_id，不再落入普通 failed；记录 `step.hitl_pending`；
  新增测试，`./run.sh` 当前 **522 passed**。
- 规划 P2 `PLAN-GATE-2` T22 O4 停点路由（2027-01-02，wip 分支）：T22
  SUPPORTED_STOP_STATES 增加 human_review_needed/review_blocked，
  ACTION_BY_STOP 两者仅 stop；handoff 增加状态根因与候选菜单；新增
  parametrized 测试，`./run.sh` 当前 **521 passed**。
- 规划 P2 `PLAN-GATE-2` O4 human_required 路由（2027-01-02，wip 分支）：
  driver 在 step/key-node 的 O4 报告中，即使 verdict=PROCEED，只要
  `human_required=true` 也返回 `human_review_needed` 并加入 review_queue，
  不标记任务完成；新增测试，`./run.sh` 当前 **519 passed**。
- 规划 P2 `PLAN-GATE-2` 不可逆来源统一（2027-01-02，wip 分支）：新增
  `irreversible.py`（IrreversibleSignal 与 decision/operation 分类/collect）；
  HITL classify_operation、DecisionRecord.critical、driver irreversible
  门禁/O4 触发与 T22 resolve 守卫改用共享判断；operation 信号交执行前
  HITL、decision 信号交 O3/O4/human，触发链分开但分类口径统一；新增
  `tests/test_irreversible.py`，`./run.sh` 当前 **518 passed**。
- 规划 P2 `PLAN-GATE-2` HITL 交互审批（2027-01-02，wip 分支）：
  `hitl.make_operation_authorizer` 支持可选 approver，对 pending 仅在
  显式 true 时 approve 并重新 require；runtime 增加 `hitl_approver`；
  CLI 增加 `--hitl-interactive`（需 ask/auto/full 且不能与 headless 同用）
  提示 y/N；拒绝/异常保留 request_id；新增 approve/deny 测试，
  `./run.sh` 当前 **516 passed**。
- 规划 P2 `PLAN-GATE-2` HITL 审批模式（2027-01-02，wip 分支）：
  runtime/CLI 增加 `hitl_mode`（off/shadow/ask/auto/full）、
  `hitl_resume`、`hitl_risk_reviewer_model`；执行前按模式调用
  `HitlGate.require`，shadow 预记录放行；pending/blocked 的 request_id
  进入 executor 失败 note；auto/full 可用 no-tool risk reviewer 模型；
  人工 approve 后可用 `--hitl-resume` 复用同一 run/epoch；新增
  runtime/CLI/executor 测试，`./run.sh` 当前 **514 passed**。
  同进程阻塞等待交互与不可逆来源统一仍待。
- 规划 P2 ASK-2 gap 类别守卫（2027-01-02，wip 分支）：T22
  `GAP_STOP_ONLY` 扩展为 boundary/state/goal/priority，这四类
  needs_clarification 结构化缺口禁止自动 apply、只能 stop；其余类别继承
  既有 T22 动作白名单；扩展守卫测试，`./run.sh` 当前 **511 passed**。
- 发布门禁 `REL-GATE-1`（2027-01-02，wip 分支）：新增
  `release_gate.py` 与 `release_gate.template.json`；校验 7 个强制项
  （功能完整性/核心链路/回归测试/架构一致性/错误集/文档/发布状态），
  每项显式 `done`/`not_run`/`blocked`、reason、evidence；done 必须有
  evidence，缺项/重复/未知状态 fail closed；总体 blocked > not_run > done，
  `passed` 仅全部 done；CLI 输出 JSON/exit 0/1/2；新增 6 条测试；
  RELEASE_CHECKLIST 增加结构化段，`./run.sh` 当前 **511 passed**。
  未接入 run.sh/CI，发布推送仍需用户确认。
- 规划 P2 `PLAN-DECISION-1` test basis 语义（2027-01-02，wip 分支）：
  `_observe_basis_ref` 对 `kind=test` 支持 `snapshot=pass` 时读取已完成任务
  evidence 的 `verify:PASS/FAIL` 与 `tests:` 列表，PASS→intact、
  FAIL→invalidated、缺失→unknown；`sha256:` 保持测试文件哈希语义；
  新增测试，`./run.sh` 当前 **505 passed**。
- 规划 P2 `PLAN-DECISION-1` requirement basis 语义（2027-01-02，wip 分支）：
  `_observe_basis_ref` 对 `kind=requirement` 解析 `REQUIREMENTS.md#A<n>`
  （或 A 锚点），按 section SHA-256 snapshot 比对；缺失/变化/来源 STALE
  返回 invalidated，无 snapshot 返回 unknown；新增 requirement anchor 重算
  测试，`./run.sh` 当前 **504 passed**。test 结果语义仍待后续。
- 规划 P2 ASK-1 预算精确化（2027-01-02，wip 分支）：抽出
  `workflow.clarify.question_key`；`run_initial_planning` 用
  REQUIREMENTS.md 已有 A 锚点初始化已见问题集合，按 field+规范化 question
  去重本轮/跨轮问题，只把新的唯一问题计入 `max_total_questions`；新增唯一
  问题预算测试，`./run.sh` 当前 **503 passed**。
- 规划 P2 `PLAN-DECISION-1` 执行期生产端（2027-01-02，wip 分支）：
  text DELTA 增加可选 `- decision: <JSON>`，JSON 协议增加可选顶层
  `decisions` 数组；runner 收集、executor 用 `decision_from_dict`
  校验/去重并写入 `StepOutcome.decisions`，非法记录 `E_BAD_DECISION`
  fail-closed；协议 prompt/schema 增加说明；新增 executor→driver 队列/
  `decision_review_needed` 端到端测试，`./run.sh` 当前 **502 passed**。
- 规划 P2 `PLAN-GATE-2` HITL 执行前切片（2027-01-02，wip 分支）：
  `Worker`/`make_step_executor` 增加 authorize 回调，在 `file.write` 与
  `command.verify` 副作用前调用；runtime 构造 `HitlGate(mode="off")`
  预检，默认允许本地可逆写/测试、阻止 R3 硬红线；`hitl_shadow` 后置影子
  记录保持独立；新增 Worker 写入/verify 未授权不产生副作用测试，
  `./run.sh` 当前 **496 passed**。ask/auto/full 审批流程与不可逆来源统一
  仍待后续。
- 规划 P2 `PLAN-GATE-2` O4 部分（2027-01-02，wip 分支）：
  `checkpoint_review.ReviewTriggerInput` 恢复真实的 `irreversible` 触发
  （来源为开放 `reversibility=irreversible` 的 DecisionRecord）；driver 在
  irreversible 层门禁通过且未启用 T22 full_auto 时立即跑 O4
  （layer=irreversible、node_kind=irreversible_decision、trigger=
  irreversible，复用 gate_result），非 PROCEED 返回 review_blocked；T22
  启用时跳过 driver O4 避免双审；新增 O4 不可逆审查测试，`./run.sh` 当前
  **494 passed**。HITL 执行前真实触发仍未接。
- 规划 P2 `PLAN-WINDOW-2` 收尾（2027-01-02，wip 分支）：新增
  `replan_reviewer.py` no-tool 模型 reviewer（严格 approved/reason JSON）、
  runtime `replan_reviewer_model`、CLI `--replan-reviewer off|model` 与
  `--replan-reviewer-model`；`replan.applied` 增加 `scope_diff`（任务增减、
  big_step/key_node 变化、新增 requirement_refs/done_when）；成功 step 写
  `replan.reset`，重启从 plan events 恢复 `_replan_streak`；新增模型
  reviewer/scope/跨重启等测试，`./run.sh` 当前 **493 passed**。
- 规划 P2 ASK 收尾（2027-01-02，wip 分支）：`run_initial_planning` 增加
  `max_total_questions`（CLI `--max-total-questions`），超过总预算在 clarify
  前 blocked（`reason_type=question_budget`）；T22
  `validate_auto_decision` 对 `needs_clarification` 的 boundary/state
  structured gap 禁止 apply、只能 stop；`_run_impl` 将 replan gap_details
  包装为 StepRecord 交给 T22，`RunResult` 增加 gap_details；新增总预算与
  gap 守卫测试，`./run.sh` 当前 **489 passed**。预算精确化、其他 gap 类型
  的差异化动作仍待后续。
- 规划 P2 `PLAN-ASK-2`（部分完成，2027-01-02，wip 分支）：新增
  `StructuredGap`（text/category/key_node_ref/acceptance/task_id/source），
  `PlanDraft`/`ShortPlan` 增加 `gap_details`，initial/short planner
  schema/prompt/解析支持 gap_details（无 gaps 文本时由 details 派生）；
  planning context 带 gap_details；执行期 needs_clarification 附
  task/key_node/acceptance 绑定 gap；T22 handoff 展示结构化缺口；
  ReplanOutcome 保留 short gaps 的 gap_details；新增解析/交接/执行期测试，
  `./run.sh` 当前 **487 passed**。总提问预算与 gap 类型到 T22 auto decision
  的按类型动作仍待后续。
- 规划 P2 `PLAN-ASK-1`（部分完成，2027-01-02，wip 分支）：问题元数据
  `category`/`key_node_ref` 校验并写入 REQUIREMENTS/ASK_QUEUE；field 单字段
  名约束；同轮/已有问题规范化去重并复用 A 编号；initial planning 向
  questioner/planner 传 structured framework/key_nodes/tasks/gaps 上下文
  （兼容旧回调）；questioner/planner prompt 显示结构化上下文；新增
  metadata/去重/上下文测试，`./run.sh` 当前 **485 passed**。总提问预算与
  typed gap/T22 路由留给 ASK-2。
- 规划 P2 `PLAN-WINDOW-2`（部分完成，2027-01-02，wip 分支）：可按配置传
  `replan_reviewer`（拒绝/异常不保存，返回 needs_clarification）；新增
  `max_replans`/`max_replan_streak`（默认 None，超限
  `budget_exhausted`）并在 runtime/CLI 暴露上限；replan 写
  `replan.applied` 审计事件（big_step/next/task ids/key_node/
  window_task_ids/replan_count/scope_changed/reviewed）与 reviewed/rejected
  事件；成功 step 重置连续计数。另按用户确认恢复 WINDOW-1 的 prompt
  3/40/12000 上限（此前误删已 revert）；historian 8/2 未改，prompt 上限
  后续再测再改。新增 review/audit/limit/runtime/CLI 测试，`./run.sh` 当前
  **481 passed**。
- 规划 P2 `PLAN-WINDOW-1`（2027-01-02，wip 分支）：`project_window` 增加
  `window_task_ids`；short planner prompt 按窗口投影，窗口内保留最近 3 条
  evidence，窗口外给 compact 摘要（最多 40 个任务），requirements 限 12000
  字符；replan 记录 `window.projected` 事件；新任务校验 id 非空/不重复、
  依赖走 DAG、验收购 T19/key node 校验、`requirement_refs` 必须存在且
  已答；新增窗口摘要/裁限/需求校验测试，`./run.sh` 当前 **477 passed**。
  WINDOW-2 重规划审批/递归上限仍待后续。
- 规划 P2 接线（2027-01-02，wip 分支）：`ambiguity_from_decision` 将
  DecisionRecord 投影为统一歧义记录；T22 交接展示 open decisions 的 gate
  路由与 subagent_view，`resolve_decisions` 增加 route=human 守卫；
  driver 在保存任务完成前对开放不可逆决策运行 `irreversible` 层全量门禁
  （`source=driver.irreversible`，失败返回 `gate_failed` 不标 done，通过
  仍走人工/T22 不自动 resolve）；补投影/交接/门禁测试，`./run.sh` 当前
  **475 passed**。通用 driver/HITL/O4 路由与 GATE-2 其余闭环仍待后续。
- 规划 P2 `PLAN-AMBIG-2`（部分完成，2027-01-02，wip 分支）：`ambiguity.py`
  增加 `AmbiguityCandidate`/`AmbiguityRecord` 及
  `condition_class`/`route_ambiguity`/`human_view`/`subagent_view`/
  `gate_view`，校验候选≥2 且可辩护、`safe_default` 合法且跨边界/不可逆
  禁止；新增 `tests/test_ambiguity_meta.py` 3 条；`./run.sh` 当前
  **472 passed**。尚未接入 driver/T22/HITL/O4 运行时；边界授权门/异常恢复
  真实事件仍待 GATE-2。
- 歧义元定义确认（2027-01-02，wip 分支）：新增
  `docs/AMBIGUITY_META_DEFINITION.md`，明确歧义元定义与未知/授权/异常拆分、
  目标/路径/状态/边界/验收/优先级场景及人工/子agent/门禁三视图；确认
  `decision_batch_size=3` 统计 open DecisionRecord（不是关键节点），
  不可逆决策立即 critical（独立审查或人工，不能自动 resolve），T22 每次
  停点独立审查、`max_cycles=3` 仅循环上限；补不可逆即时 critical 测试；
  `./run.sh` 当前 **469 passed**。
- 规划 P2 `PLAN-DECISION-1`（部分完成，2027-01-02，wip 分支，未推送、未发布）：
  initial/short planner JSON 支持顶层 `decisions`（DecisionRecord 数组）并在
  prepare/replan 入 `DecisionQueue`/`decisions.json`；`Task.assumes` 持久化并
  接入 decision rework；driver 在 run_step/replan 前用
  `compute_basis_status` 重算 snapshot/decision 引用 basis；新增
  `decision_reviewer.py` no-tool 模型 reviewer；runtime/CLI 增加
  decision reviewer model、batch size、step/artifact 阈值参数（默认 off 保守）；
  任何 decision reviewer 遇到 irreversible 决策拒绝自动解决并返回
  decision_review_needed/progress_review_needed；新增
  `tests/test_decision_production.py` 6 条及 runtime/CLI 各 1 条；`./run.sh`
  当前 **468 passed**。`core.executor` text 协议决策生产端仍未接。
- 规划 P2 `PLAN-AMBIG-1`（2027-01-02，wip 分支，未推送、未发布）：新增
  `ambiguity.py` 与 `docs/AMBIGUITY_DECISION_MAP.md`，统一 A<n> 需求澄清、
  短规划 gaps、D<n> DecisionRecord、T19 drift、T22 停止恢复、HITL、O4、
  门禁/执行失败、预算/idle、protected 审批与发布门禁分类及同一 run_step
  路由顺序；`StepRecord`/`ReplanOutcome`/`RunResult`/`PrepareOutcome`/
  `PlanningResult` 增加稳定 `reason_type`（默认映射、可显式覆盖），
  `PlanningResult` 具体分支使用 clarify_failed/planner_invalid/
  plan_gaps_remain/planner_empty_plan/plan_not_confirmed；T22 交接与
  cycle.start journal 记录 `reason_type`；新增 `tests/test_ambiguity_map.py`
  3 条；`./run.sh` 当前 **460 passed**。
- 规划 P2 `PLAN-NODE-4`（2027-01-02，wip 分支，未推送、未发布）：`ShortPlan`
  增加顶层 `key_node_id`（schema/prompt/解析）；中规划只能规划当前关键节点，
  顶层/任务绑定其他节点或 `done_when` 不属于当前节点会被
  `needs_clarification` 拒绝；新任务必须覆盖当前节点未覆盖的验收判据；
  `replan` 要求窗口任务全部 done，不再静默替换 pending/blocked/parked 任务；
  关键节点计划下 `big_step` 统一由当前关键节点派生为 `K<n>: <title>`
  （prepare/replan/推进），`validate_plan` 校验归属；新增 4 条关键节点测试，
  `./run.sh` 当前 **457 passed**。其余 P2 项仍待后续。
- 规划 P1（2027-01-02，wip 分支，未推送、未发布）：`Gate.step` 将重门禁
  排除在 step 轻量子集之外、`GateManifest.step_requires_gate` 支持 step
  空匹配失败（`LayerResult.required_missing`，默认仍允许但 runtime log 显式
  记录 `no_matching_gates`）；`every_step` 审查通过 `gate_result` 复用
  driver step 门禁不再重复执行。`review_mode` 新增 `auto`/`key_node`（默认
  `auto`：有 key_nodes 用 key_node，否则保持 legacy every_step）；关键节点
  任务全 done 且 done_when 覆盖后跑 milestone 全量门禁 → O4
  （`trigger=key_node_done`，新增真实 trigger），`PROCEED` 后标记节点 done、
  激活下一节点并推进 `current_key_node`（protected `key_nodes` 变更带
  `o4-review:<id>` 或 driver 审批来源）；progress `milestone_done` 跟随
  关键节点完成；`is_plan_complete` 防止关键节点未完成误报完成。测试新增/
  更新 `tests/test_gate_adapter.py`、`tests/test_runtime_log.py`、
  `tests/test_key_nodes.py`、checkpoint review 触发断言；`./run.sh` 当前
  **453 passed**。完整中规划推进/提问窗口/DecisionGate 生产接线仍待后续。
- 规划 P0（2027-01-02，wip 分支，未推送、未发布）：新增 `runtime_log.py` /
  `runtime.events.jsonl` 默认开启的运行时统一日志（每轮 `round.start`、
  `artifact.delta`、`gate.run`、`review.run`；driver/O4/T22 reviewer 交叉
  记录；脱敏、限长、引用 `source.history`/`reviews`；`run_summary`/
  `run.receipt.json` 可读取）。`plan_state` 增加 `KeyNode`、
  `Plan.key_nodes`、`current_key_node`、`Task.key_node_id` 及覆盖/绑定校验，
  `key_nodes` 进入 protected fields；initial/short planner 支持结构化关键
  节点与 `key_node_id`，`replan` 绑定任务，T15 确认界面/T22 交接展示关键
  节点；新增 `docs/KEY_NODE_PLANNING.md`、`tests/test_runtime_log.py` 4 条、
  `tests/test_key_nodes.py` 8 条、T22 交叉日志 1 条；`./run.sh` 当前
  **448 passed**。关键节点全量门禁→O4、step 门禁分层/去重与完整中规划推进
  仍待后续（PLAN-NODE-3/4、PLAN-GATE-1）。
- V11-T22-FULLAUTO-DECIDE（2027-01-02，wip 分支，未推送、未发布）：在最小
  闭环上扩展接管 `decision_review_needed` 与 `progress_review_needed`。新增
  `resolve_decisions`（choices 必须覆盖全部 open decisions 且是合法 option
  id；`reversibility=irreversible` 的决策禁止自动解决，必须 stop）与
  `accept_progress`（接受进度检查点、重置基线、不消费未到期 decisions）。
  `T15Driver.resolve_decision` 支持 actor/source/approval 来源，自动解决记录
  `decision.resolved`（actor/source=t22_fullauto）与 ASK_QUEUE 自动审查标签；
  新增 `T15Driver.accept_progress` 与 `decision.progress_accepted` 事件。交接
  文档加入 open decisions 的选项/推荐/依据/影响/可逆性/rework 详情；修复
  `run()` 终态优先级，任务已完成但最后一步仍是未恢复的 decision/progress/
  review 停止时不再误报 completed。新增 4 条离线测试；`./run.sh` 当前
  **435 passed**。
- V11-T22-FULLAUTO-MIN 最小受控全自动（wip 分支，未推送、未发布）：新增
  `t22_fullauto.py` / `t22_reviewer.py` / `tests/test_t22_fullauto.py` 与
  `docs/T22_FULLAUTO.md`。默认关闭、显式 opt-in（`build_t15_runtime(...,
  full_auto=True)` 或 `t15_cli.py --full-auto --run`）；初始接管
  `needs_clarification` / `revise_required` / `human_reproject_required`。
  停止后生成脱敏交接文档 `handoff/AUTO-*.md`，由独立子进程、无工具、只读
  reviewer 给出结构化决策，主进程校验后仅通过既有 `PlanStore`/approval/
  driver 接口应用（`assume_requirements`/`revise`/`plan_update`/`reproject`/
  `stop`），再继续执行。记录 reviewer 身份与 session、decision 哈希、
  每轮审查文件 `t22_auto/reviews/`、事件 `t22_auto/journal.jsonl`、
  `cost.jsonl` 的 `t22_reviewer` 组件，以及自动审批来源
  `t22-fullauto:<session>:<cycle>:<action>`（不伪装 human）。保留
  `max_cycles`、审查 token 预算、同一停止状态/同一 plan revision 的无进展
  熔断、反馈轮次上限与保密/不可逆/不可改 constraints/已完成任务/测试等红线。
  本轮不做执行前 `HitlGate.require()` 接线、真实并行子 agent/T10 台账、自动
  修改测试/外部工具/联网搜索或跨 run 授权；真实模型实验未进入离线门禁；
  随后扩展见上条。
- V11-T22-HITL 安全前置（wip 分支，未推送、未进入 v1.1）：从 v1.1 拆出
  HITL 内核/风险审查/CLI 与测试，新增 `shadow` 仅记录模式与可选的
  `t15_cli.py --hitl-shadow` / `T15Driver(hitl_shadow=...)` 执行后影子审计
  （changed paths 的 `file.write` + 内容摘要、成功 verify 的
  `command.verify`）；影子失败只记操作日志，不改变执行结果。默认 off；
  12 条 HITL 测试。真实执行前审批接线与 T22 全自动仍待后续。

## [v1.1] - 2027-01-01

主题：**核心优化与证据补齐**——工程护栏、T15-R6/R7、独立只读 O4
reviewer（opt-in）、T24/T9/T19 真实证据、运行工具/摘要/OBS-RECEIPT。
后续候选实验（实验性文件判据、T7 archive 扩展、T22 HITL）不纳入本版。

- 工程护栏：新增 `.github/workflows/ci.yml`（Python 3.12、安装
  `requirements.txt`、运行离线 `./run.sh`，push/PR 触发）；新增
  `tools/check_links.py` 文档链接检查并接入 `./run.sh`（覆盖 README、
  README.en.md、CHANGELOG、docs、notebooks 的相对链接与本地标题锚点）；
  新增 `docs/RELEASE_CHECKLIST.md`。push 后 GitHub Actions 首次失败暴露
  两个 evidence manifest 依赖未入库 `app.db`，已修复（`a240483`），Actions
  随后通过；当时未发布新 tag，v1.0 tag 不移动。
- 完成 T15-R6/R7（2027-01-01）：O4 触发范围收窄为 `marked_done` /
  `milestone`，删除 commit/merge/changed_goal/changed_deps/failures/budget/
  error/irreversible 等无 T15 事件的 trigger 声明；DecisionGate
  `milestone_done` / `budget_exhausted` 在配置 progress 验收时由 driver 接线，
  不重复打包、不消费 `pending_not_due`。新增 driver/checkpoint 集成测试与
  受控证据 `acceptance/v11-t15-r6-r7-2027-01-01/`。`./run.sh` 当前
  **357 passed**（含文档链接检查与 R6/R7 测试）。
- 记录 DeerFlow 2.0 参考笔记 `docs/DEERFLOW_REFERENCE.md`：只借机制
  （类型化 blocker/续跑控制、sub-agent 委派与 isolated/snapshot 上下文、证据
  receipt、上下文回查、安全信任边界、累计消耗 vs 当前占用），不引入
  LangGraph/deer-flow 依赖，不把模型 evaluator 当完成判定权威。
- V11-O4-INDEP 独立进程只读 reviewer 机制（2027-01-01）：新增
  `independent_reviewer.py`（父进程审查根目录快照、子进程 worker、JSON 行
  协议代理模型调用、父进程成本记账、只读工具/隔离 pytest、凭据不传入 worker、
  失败/超时/非法报告 fail-closed）；T15 runtime/CLI、QFP、rerun_real 支持
  `reviewer_kind="independent"`，默认仍为 `auto`。新增测试与受控证据
  `acceptance/v11-o4-indep-2027-01-01/`。真实 T20 21-case 对比：independent
  61/63、假阳性 0/36、action 63/63、112 calls/446252/148997、errors=0；
  首次完整运行因 `finish_reason=length` 截断 fail-closed，修复 tool reviewer
  预算重试后重跑（失败现场保留在 `acceptance/t20-21case-indep-2027-01-01/attempt1-truncation/`）。
  两条真实项目复核（`acceptance/v11-o4-indep-recheck-2027-01-01/`）：auto
  两个最终节点都 PROCEED；independent 首次两个节点都在默认 6 轮内 fail-closed，
  修 tool reviewer 增加“轮次用尽后一次无工具最终报告机会”后重跑，auto 与
  independent 在两个节点都 PROCEED、0 findings（失败现场保留在
  `attempt1-max-turns/`）。V11-O4-INDEP 机制完成，但默认仍为 `auto`，切换需
  另立证据/用户确认。`./run.sh` 当前 **387 passed**。
- T24 agent-pap 6 任务补 8/2 vs 4/2 第 2 次重复采样（2027-01-01）：两组均
  6/6 done；8/2 两次 22/18 calls、weighted 3,906,796/2,704,396，4/2 两次
  27/22 calls、weighted 6,262,086/3,274,773，8/2 仍更低成本；n=2 仍小，
  V11-T24-REAL2 继续跟进，默认 historian 8/2 不改。证据
  `acceptance/t24-agent-pap-threshold-repeat-2027-01-01/`。
- T24 新阈值探索（2027-01-01）：agent-pap 6 任务补 8/4、16/4、32/4 各 1 次
  （均 6/6；8/4 触发 2 次 compaction，16/4/32/4 未达 min_entries=16 均 0
  compaction）；agent-longrun 4 任务补 8/4、32/4 各 1 次（均 4/4；8/4 1 次
  compaction、32/4 0 次）。新阈值每项目 n=1，默认 historian 8/2 保持；
  证据 `acceptance/t24-agent-pap-thresholds-2027-01-01/`、
  `acceptance/t24-real-thresholds-2027-01-01/`。
- T24 新独立任务集（2027-01-01）：从 agent-longrun `d70e62a` 抽 6 个新任务
  （runner+executor、goal_drift、reviewer_adapter、tool_reviewer_adapter、
  checkpoint_review、t15_driver），真实 deepseek-flash + 118 冻结测试。
  8/2 基线 6/6、archive 24/3 compactions、weighted 9,940,512；8/4 和 16/4
  在 T5 因 `E_EMPTY_DELTA` 失败，32/4 在 T6 因 `E_OBSERVE_LOOP` 失败；
  每阈值 n=1，默认 8/2 不改。V11-T24-REAL2 完成并记录前置失败现场，证据
  `acceptance/t24-real-newtasks-2027-01-01/`。
- T19 真实 runtime 触发链（2027-01-01）：agent-longrun 4 任务、真实
  questioner/planner/executor + gates（reviewer 关闭）；人工构造
  WARN→REVISE→HUMAN→reproject→恢复完整链，4/4 done、41 tests passed、19 calls、
  tokens 274406/111886、weighted 5,868,706、errors=0。构造链事件 3 WARN、
  1 REVISE、1 HUMAN、1 reproject；自然 fullruntime 中
  `agent-pap-six-final` 另有 1 个真实 WARN（人工 now 为空，设置 now=T3 恢复；
  不是误报）。证据 `acceptance/t19-natural-2027-01-01/`。
- T9 真实项目自然两轮（2027-01-01）：agent-longrun `goal_drift.py` 任务，
  真实 questioner/planner/executor（reviewer 关闭），不设 `max_questions`/
  不受控 gap；真实 planner gap 触发第二轮。A1 ASSUME + A2 user 保留，T1 refs
  A1/A2，executor 完成，test_goal_drift.py 19 passed；额外行为检查通过。
  证据 `acceptance/t9-natural-2027-01-01/`。
- P3 可观测性/复跑工具（2027-01-01）：新增 `tools/run_real_project.py`
  （git archive 快照重建、task/gates/overlay/文件覆盖，默认 dry-run，
  `--real` 才调用真实 T15 runtime，输出 plan/cost/review/test 摘要）与
  `tools/run_summary.py`（只读摘要：plan/steps/cost/context/review/tests/
  failures/unknowns；缺失用量记 unknown）。新增 5 条离线测试；V11-RUN-TOOL
  与 V11-OBS-1 完成。
- V11-OBS-RECEIPT（2027-01-01）：新增 `run_receipt.py`，driver `run` 返回前写
  `run.receipt.json`（status、done tasks、gates/reviews、变更文件、cost、
  缺失用量、trace_id）；`ensure_receipt`/`tools/run_receipt.py` 支持幂等回填；
  `run_summary`/`run_real_project` 已并入回执。真实 `--real` 复跑
  agent-longrun 4 任务成功（4/4 done、20 calls、weighted 4,359,509，回执
  completed）；证据 `acceptance/v11-run-tool-real-2027-01-01/`。

发布状态：离线门禁 **387 passed**；tag `v1.1`；T15 后置项和后续候选实验
不在本版范围。

## [v1.0] - 2027-01-01

主题：**T15/官方 R2 真实项目验收通过、T20 21-case 基线收口、T9/T19/T24 证据补齐。**

- 用户 2027-01-01 确认 **T15/官方 R2 通过**：基于 2026-12-31 完整 runtime
  两条真实项目证据（agent-longrun 4/4 done/4 O4 PROCEED/41 tests；
  agent-pap 6/6 done/最新 O4 全 PROCEED/54 tests）。T15 其他后置项
  （T15-R6/R7、T22/T10/T26 等）仍不在本版本范围。
- 用户确认 agent-pap R2 T2（`real_agent_pap_r2_t2_tool_prune`）的任务契约
  本身存在 `test-evidence`/`scope` 歧义，移出 T20 主 corpus；主 corpus 现为
  21-case（8 合成 + 13 真实 holdout）。重新独立运行 auto/model 各 3 repeats：
  auto 完整匹配 62/63、model 61/63，假阳性均 0/36、action 均 63/63。证据
  `acceptance/t20-21case-2026-12-31/`。离线门禁 350 passed。
- **T20 收口**：用户确认基线验收线（假阳性 0、action 100%、完整匹配
  ≥90%）；21-case auto 62/63、model 61/63 均达标，剩余失败按 known
  variance 保留；不再扩题、不按模型输出改标签；T15/R2 随后由用户于
  2027-01-01 确认通过。
- 并入 error-dataset ERR-062–068（经独立审查 + 人工审批；7 条 T15-F11–F17：
  runner/reviewer 截断处理、worker 类方法/常量 mut、密钥子串误报、
  HTTPException 传输重试、协议 fenced code 分区头、T20 gate_stdout 数据错误）：
  error-dataset 61→68 条，pap-longrun S1 13→19、S3 0→1、合计 18→25，
  lint 68 entries / index synced；合并 commit `6b84ce2`。审阅与审批记录在
  `acceptance/error-candidates-review-2026-12-30/`。离线门禁：**350 passed**。
- T20 主 corpus 扩到 **22-case**（agent-pap R2 T1/T2 + ERR-065/066/067
  修复前快照两题加入；T2 的 `test-evidence` 复核确认不计入，新增两题按
  `correctness/blocker` 冻结）；auto/model 各 3 repeats：auto 完整匹配
  62/66、model 61/66，假阳性均 0/36、action 均 66/66。证据：
  `acceptance/t20-expansion-2026-12-31/`。
- 完成 T15 完整 runtime 真实项目验收（questioner/planner/short_planner/
  executor/auto reviewer + 按文件 scope gates + O4 every-step；经审查驱动返工）：
  - agent-longrun `d70e62a` 4 任务：4/4 done、4/4 O4 PROCEED、41 tests
    passed、28 calls/342476/113390 tokens；
  - agent-pap `eb61947` 6 任务：初轮 T4 O4 `ASK_ME`（2 correctness major）、
    T5 首轮 `BLOCK`（monkey-patch 替换 parse/check）、T3 `security major`；
    按 findings 返工后 6/6 done、最新 O4 全 PROCEED、54 tests passed；
    attempt2 全程 57 calls/583690/305698 tokens、errors=0；
  - 证据 `acceptance/t15-fullruntime-2026-12-31/`。T15/官方 R2 于 2027-01-01
    由用户确认通过。
- T24 真实 4 任务阈值集补到 4 个阈值各 3 次重复：8/2 3/3 completed
  （均值 weighted 3.89M/calls 14.67）；4/2 3/3（4.30M/18.67）；16/4 2/3
  （一次 `E_OUTPUT_TRUNCATED`）；2/1 2/3；默认 8/2 保持。另在 agent-pap
  6 任务集对照 8/2 与 4/2（均 6/6，8/2 3.91M/22 calls vs 4/2 6.26M/27
  calls）。证据 `acceptance/t24-real-repeats-2026-12-31/`、
  `acceptance/t24-agent-pap-threshold-2026-12-31/`。离线门禁 349 passed。
- 完成 T19 目标偏离三档驱动验收（真实 T15Driver/PlanStore/GoalDriftMonitor +
  确定性 executor）：WARN 继续、连续 3 步未映射 REVISE 阻断并恢复、
  REVISE 后两次审批变更 HUMAN 停机并 reproject；真实 full runtime 两条轨迹
  0 drift 误报。证据 `acceptance/t19-goal-drift-2026-12-31/`。离线门禁
  349 passed。
- 修复 T15 两个恢复边界：唯一 active 任务在 `plan.now` 为空时由
  T15Driver/T19 自动接续，不再返回 idle/仅记 WARN；source history 只保留
  `changed_paths`，避免后续任务改无关文件导致早期任务 rollback 假冲突；
  新增 4 条回归测试。离线门禁 349 passed。
- 完成 T9 真实多轮验收：单轮 questioner→clarify→planner→executor 达到
  ready/completed；执行期 short planner 的 gap 触发第二轮真实 questioner，
  A1/A2 均保留且 T1/T2 分别引用，真实 executor 完成 reset 与 snapshot。
  证据 `acceptance/t9-multiturn-2026-12-31/`。离线门禁 349 passed。

## [v0.9.6] - 2026-12-30

主题：**T20 reviewer 截断重试修复 + auto/model 复核；R2 候选标签口径与待选项记录。**

- T20 reviewer 复核与截断重试修复：`reviewer_adapter.review_from_prompt`
 在 `finish_reason=length` 时把输出预算 2200→8000→16000 重试（完整合法 JSON
  仍直接接受）；修复前 model 6x 出现 7/19 次 length，auto 6x 因连续 3 次
  length 后 JSON 不合法而中断。修复后 T20 R2 候选 model 6/12、auto 5/12
  完整匹配；QFP 主 suite 双方 53/54（同一 case 波动）；tool suite auto
  5/6、model 2/6（auto 确定性预取补充证据符合设计）。详见
  `acceptance/t20-r2-candidates/`、`acceptance/t20-qfp-recheck-2026-12-30/`；
  未改主 corpus 标签或默认 reviewer。离线门禁：**336 passed**。
- 记录 T20 R2 候选标签口径：T1 expected = `correctness` + `test-evidence`，
  T2 expected = 仅 `correctness`（`test-evidence` 待确认）；记录 6 个 clean
  归档、AC5 NARROW 特殊门禁题、agent-pap/agent-longrun 新真实 diff 等后续
  待选项。两题仍留候选区，不冻结进 `review_qfp.py` 主 corpus。

## [v0.9.5] - 2026-12-30

主题：**T15 真实长任务稳定性修复 + 两条真实项目长轨迹 + T24 真实阈值采样。**

- 修复 T15 真实长任务稳定性并完成两条真实项目长轨迹：
  - `core/llm.py`：返回 `finish_reason`/`reasoning_tokens`，密钥检查按
    token 边界与当前配置 key 匹配，`http.client.HTTPException` 归为可重试
    传输错误；
  - `core/runner.py`：识别 `finish_reason=length` 的截断响应（不执行半截
    动作，提高预算重试，`E_OUTPUT_TRUNCATED` 兜底）；观察结果在 prompt 明示、
    拒绝时列出全部目标、大文件标 `no_replace`；格式重试默认 2 次，单任务
    `max_turns` 默认 12；
  - `core/worker.py`：支持类内缩进方法、`Class.method`、已存在的模块/类级
    常量赋值替换；
  - `core/protocol.py`：忽略代码块内分区头、容忍相邻重复分区头、提示补充
    变量级 mut 与 150 行 replace 限制。
  - agent-pap pre-R2 6 任务真实轨迹完成：6/6 done、54 tests passed、21 calls
    （235310/70618 tokens）、archive 13（8 compacted/5 live/1 compartment）、
    historian 1 次；agent-longrun 快照 4 任务真实轨迹完成：4/4 done、39 tests
    passed、archive 8（6 compacted/2 live/1 compartment）、historian 1 次；
    T24 真实阈值采样（4 任务，8/2、4/2、2/1、16/4）中默认 8/2 完成且
    weighted 成本最低，2/1 失败 `E_OUTPUT_TRUNCATED`，默认 8/2 保持不动。
  - 证据：[agent-pap long](./acceptance/t15-agent-pap-long/README.md)、
    [agent-longrun long](./acceptance/t15-agent-longrun-long/README.md)、
    [T24 real threshold](./acceptance/t24-real-threshold/README.md)。
    离线门禁：**333 passed**。
- 尝试把 agent-pap pre-R2 真实项目基线扩展到 4 任务（R2 + T27 allowlist +
  compiler fixes）：三次尝试均未完成；T3/T2 卡在 `E_OBSERVE_LOOP`/
  `E_MAX_TURNS`。R2 2 任务基线（14 tests passed）仍有效；该失败表明 T24 真实
  长轨迹前需先解决 T15 observe-loop/长任务稳定性。证据：
  [acceptance/t15-agent-pap-long/](./acceptance/t15-agent-pap-long/README.md)。
  离线门禁：**312 passed**。

## [v0.9.3] - 2026-12-29

主题：**真实项目 T15 基线 + T24/T20 实验证据 + 成本加权设计 +
planner/reviewer 默认 json_object。**

- 动态 system 槽位 pilot：按金标 level 选择（L1→空 system，L2/L3→
  `executor_role`），26 金标×3 组（role/none/dynamic）×1 repeat=78 次；
  role 26/26、none 26/26、dynamic 25/26（g11 `E_UNPARSABLE`，走 role 分支，
  单 repeat 随机失败）；none token 最低，动态规则没有收益，不接生产。
  证据：[acceptance/dynamic-slot-ab/](./acceptance/dynamic-slot-ab/README.md)。
  离线门禁：**305 passed**。
- 代码约束 pilot（测试只读保护）：normal_fix 6/6 成功；冲突测试下
  code_enforced/prompt_only 均报告 need/fail 且不改测试，no_guard 2/2 把测试
  改绿；代码只读保护未在本样本被触发，现有测试只读/writable scope 继续保留。
  证据：[acceptance/code-enforce-ab/](./acceptance/code-enforce-ab/README.md)。
  离线门禁：**306 passed**。
- planner/reviewer 结构化输出：初版 planner 8/8、reviewer 4/4；扩大
  4 planner 案例+2 reviewer 案例 ×2 组×2 repeats=24 次全成功；输出减少、输入
  略增；按实际输出权重 r=50，json_object 更省，T15 runtime 的
  planner/short_planner/reviewer（model/auto）默认切 `json_object`；tool
  reviewer 保持文本、QFP 路径未改。证据：
  [acceptance/planner-reviewer-ab/](./acceptance/planner-reviewer-ab/README.md)。
- 真实项目 T15 基线：用 agent-pap pre-R2 快照（`eb61947`）+ R2 参考测试，2/2
  任务 done、最终 14 tests passed、9 calls/36650/26372；2 次 reviewer PROCEED
  （3 条 minor 已应用到 agent-pap `c2ecdd2`）。首次单 gate 合并导致 T1
  gate_failed，按文件拆 gate 后完成。
  证据：[acceptance/t15-r2-agent-pap/](./acceptance/t15-r2-agent-pap/README.md)。
  离线门禁：**308 passed**。
- T24 historian 阈值 pilot：12 任务长轨迹上 4/2、2/1 均 12/12 done，但
  historian calls/总 calls/token 随阈值降低显著上升；默认 8/2 最省，暂不降
  默认；补 16/4 点也 12/12（55 calls/61680/30284），未改默认；仍是合成长轨迹
  初步校准。证据：
  [acceptance/t24-threshold-pilot/](./acceptance/t24-threshold-pilot/README.md)。
  离线门禁：**309 passed**。
- 新增实验决策索引：
  [docs/EXPERIMENT_DECISIONS_2026-12-29.md](./docs/EXPERIMENT_DECISIONS_2026-12-29.md)，
  集中记录默认行为、实验结论、证据入口与处置原则。
- T20 候选真实 case：用 agent-pap R2 两节点生成候选 holdout（未加入
  `review_qfp.py` 主 corpus）；模型 review 完整匹配 1/4、定位 4/6，
  T1 1/2、T2 0/2；需要人工确认 expected/上下文后再决定是否冻结。
  证据：[acceptance/t20-r2-candidates/](./acceptance/t20-r2-candidates/README.md)。
  离线门禁：**310 passed**。
- 按“输出 token 单价远高于输入”重算成本并补扩大实验（planner/reviewer
  24 次全成功）：T15 runtime 的 planner/short_planner/reviewer（model/auto）
  默认切到 `json_object`；tool reviewer 保持文本 tool-call；QFP 路径未改。
  T24 8/2 在输出加权下明显优于 16/4。证据：
  [acceptance/planner-reviewer-ab/](./acceptance/planner-reviewer-ab/README.md)、
  [experiment decisions](./docs/EXPERIMENT_DECISIONS_2026-12-29.md)。
  离线门禁：**311 passed**。
- 成本口径固定为 `weighted_tokens = tokens_in + 50*tokens_out`：默认缓存
  命中≥95%、峰价×0.6+谷价×0.4 算得 r≈57.97，取 50 留缓冲；`CostLedger`
  汇总与 `t15_costs.py` 输出该字段。
- 增加非实际的对照权重 `r=4`（`reference_weighted_tokens`，供未来换模型/
  通用工作流设计参考）；当前实际权重仍是 `r=50`。

## [v0.9.2] - 2026-12-28

主题：**executor_role 默认 + 结构化输出/system/报告层/tool calling 实验 +
金标修复。**

### Executor system

- 经用户批准，生产 executor 默认 system 从 legacy `v_lean` 槽切换为
  276B 的 `executor_role` 角色提示词；格式/验证继续由 user 侧
  `PROTOCOL_HINT`、协议 parser、verifier 与 gates 承担。
- legacy `v_lean` 686B 槽与哈希保持不变，可用显式 `slot="v_lean"` 复现/
  A/B；`t15_runtime`/`t15_cli` 默认槽改为 `executor_role`，golden 记录同步。
- 证据：[docs/EXECUTOR_SYSTEM_2026-12-27.md](./docs/EXECUTOR_SYSTEM_2026-12-27.md)、
  [acceptance/executor-system-ab/](./acceptance/executor-system-ab/README.md)。
- 离线门禁：**304 passed**（v0.9.2 发布时）。

### 结构化输出实验

- 新增可选 JSON 输出协议与 `response_format` 支持
  （`core.json_protocol`、`core.llm.call`、`core.runner`、`core.executor`），
  默认仍走文本三区信封。
- 4 组 × 4 金标 × 2 repeats 的真实 A/B 32/32 通过；`text` 总 token 最少，
  `json_prompt`/`json_object` 更啰嗦，`json_schema` 增加 schema 输入开销。
  证据：[acceptance/structured-output-ab/](./acceptance/structured-output-ab/README.md)。
- 扩展到全 26 金标×4 组 + 自写 6 任务×4 组；修复 g11（签名变更标志）与
  g17（测试路径）两个 golden/harness bug 后全部通过，`text` 总 token 仍最低。
  证据：[acceptance/structured-output-ab-all/](./acceptance/structured-output-ab-all/README.md)、
  [structured-output-ab-long](./acceptance/structured-output-ab-long/README.md)。
- 追加 system 策略对照（role / v_lean / 无 system 两种），48 次全通过；
  无 system 仅 PROTOCOL_HINT 成本最低但样本小，默认仍保留 `executor_role`。
  证据：[acceptance/system-strategy-ab/](./acceptance/system-strategy-ab/README.md)。
- 报告层 A/B/C/C-epistemic pilot：发现单一 test_status 无法表达混合
  passed/not_run，改为 per-test `tests[]`；C_fields/C_epistemic 完整但对
  C_epistemic 每轮强制过于啰嗦。证据：
  [acceptance/report-format-ab/](./acceptance/report-format-ab/README.md)。
- 报告层第二轮加入 short_failed/long_blocked：32/32 抽取、wrong=0、31/32
  完整；C_epistemic token 3–10x，暂不接生产。证据：
  [acceptance/report-format-ab2/](./acceptance/report-format-ab2/README.md)。
- 报告交接下游决策：32 份报告单独驱动下一轮模型，32/32 决定正确、四组无
  差异；C_epistemic 的结构字段主要利审计，真实代码交接质量仍待测。证据：
  [acceptance/report-handoff-ab/](./acceptance/report-handoff-ab/README.md)。
- 真实代码交接：20/20 executor 成功、pytest 全过、已完成文件未误改；
  no_report 对照也全过，简单任务上报告格式无区分度。证据：
  [acceptance/report-handoff-exec/](./acceptance/report-handoff-exec/README.md)。

### Tool calling

- 新增可选 `protocol_hint` 参数；tool calling pilot 使用单个
  `emit_response` 工具、强制 `tool_choice`，JSON 响应仍由原 parser 解析。
- 首轮因 JSON 协议提示词包含“不要输出 tool_call”导致冲突；专用 tool 提示词
  后重跑。text/json_object/json_schema/tool ×6 金标×2 repeats=48/48 通过，
  tool 组 15/15 实际使用 tool_calls；`text` 仍最省，tool token 最高。
  证据：[acceptance/tool-calling-ab/](./acceptance/tool-calling-ab/README.md)。
- 决策：默认仍文本协议，tool calling 不接生产；多工具行动循环后置。

离线门禁：**304 passed**。

## [v0.9.1] - 2026-12-27

主题：**长轨迹证据补强 + 人工审查/恢复路径 + 审查层修复 + 错误集候选并入。**

这是 v0.9 之后的补丁预发布；`v0.9` tag 保持不动。

### 长轨迹验证

- T24-T7 三条：默认窗口基线（8 任务/16 observations、2 次 historian 压缩）、
  显式小窗口 pressure/reclaim/omitted probe、12 任务默认窗口长轨迹
  （archive 23 条、3 次 historian 压缩、3 compartments）。
- T15-LONG-AC1..AC5：新 6 任务链路、8 任务 multi-big-step、人工 accept/reject/
  回滚/重启、真实 planner 10 任务、真实 O4 **every-step** + gates +
  SIGKILL 恢复。证据固定在 `acceptance/`。

### 修复

- T15-F7：planner `next` 超过 2 个时在解析期报错并带反馈重试，不再等到
  prepare 校验失败（`3ad26dd`）。
- T15-F8：planner 把“不要改测试”写进 `done_when` 导致任务完成后 short
  planner 返回 gaps；prompt 明确约束只放 `constraints`（`3ad26dd`）。
- T15-F9：`accept_review` 人工 accept 后未恢复原 reviewer，后续任务被强制
  PROCEED；现在 `finally` 恢复，并补异常/非 ok 失败路径回归（`a1b4d4d`）。
- T15-F10：every-step 审查误用 milestone 全量门禁，未来任务未完成会阻塞当前
  任务；现在按 `review_mode` 使用 `step` 或 `milestone` 层（`2937b53`）。

### 错误集

- error-dataset 从 55 条补齐到 **61 条**：复核 55 条并做 23 条修正/加注；
  并入 T15-F5/F6/F7/F8/F9/F10 为 ERR-056..061（`c16481d`、`78f4387`、
  `6ccc663`）。
- agent-pap 的 ERR-019/020/021 文档残留清理（`2f6f4b1`，独立旧仓库）。

### 验证与边界

- 离线门禁：`./run.sh`，**288 passed**。
- 汇总入口：[docs/EVIDENCE_SUMMARY_2026-12-27.md](./docs/EVIDENCE_SUMMARY_2026-12-27.md)。
- 仍未宣称：T15 R2、T19/T20、T15 整体长程验收、T24 阈值校准；
  T15-F1/F2/F3、T31-b3、T31-c10 仍后置。
- 新增长轨迹仍是自造小仓库；AC2 初始计划固定、AC3 reviewer/gates 为受控
  设置、AC5 SIGKILL 点固定；T24 阈值仍需真实项目数据。

## [v0.9] - 2026-12-26

主题：**自有长程核心 + T31 收口 + T9/T7 执行期接线。**

这是 agent-longrun 的 v0.9 发行版（1.0 之前的预发布）。本版不再依赖
`vendor/agent-pap` 或旧 backend；默认 T15 执行路径、planner/reviewer 模型
调用、golden/验收夹具都已切到本仓自有实现。

### 核心

- `core/` 自有协议、系统、LLM/成本、worker、runner、executor：
  三区信封、`v_lean` 686B 固定 system、多轮 verify、pre/post 源码快照、
  no-diff 不算成功。
- `planner_adapter.py` / `reviewer_adapter.py` 默认走 `core.llm`；
  golden runner、repeat 与 A/B/C 初始工作区重建改读本仓数据。
- 移除 `vendor/agent-pap`、旧 backend、旧 `tools/qfp.py`；O4 审查正本
  （checkpoint_review/reviewer/review_queue/t15_review/t15_human）保留。

### T9 / T7 执行期

- T31-a1..a3：执行期 clarify/need/gap 接线；`requirement_refs` 与任务文本
  `need:` 缺回答时阻止执行并澄清，short planner gaps 进入
  questioner→clarify→重试闭环。
- T31-a4：真实模型 T9 smoke 通过（questioner 生成问题 → clarify 写
  REQUIREMENTS/ASK_QUEUE → planner prepare=ready）。
- T31-b1/b4：`core/context_bridge.py` 接入 T7 ContextArchive、pressure、
  context_policy retention 与 historian；archive 跨 step 持久化到
  `context.archive.json`；historian 成本单独记账，失败 fail-closed。
- D13/TTL：不恢复旧固定步数 TTL；answer claim 按证据哈希/显式
  invalidate_requirement 失效（见 `docs/TTL_D13_DECISION.md`）。

### 真实模型验证（证据固定在仓库）

- A/B/C 三轮同题：每轮 30/56/6 passed、9/9 O4 PROCEED；
  `acceptance/t31d_smoke/`、`acceptance/t31d_validation/`。
- 接线后 smoke：A/B/C 30/56/6 passed；定向 clarify/archive/historian；
  `acceptance/t31d_wired_smoke/`。
- T15-F6：planner `budget.rounds` 必须覆盖待执行任务数，不足时报错并带
  反馈重试；真实 C smoke 6 passed、O4 PROCEED，强制重试链路另行验证；
  `acceptance/t31-f6-fix/`。
- T31-a4 真实 T9 smoke：`acceptance/t31-a4-t9-smoke/`。
- 错误集审查：55 条 ERR 全部复核，23 条修正/加注，错误集仓库 commit
  `fa6a189`（独立仓库，不随本发行版代码部署）。

### 验证与边界

- 离线门禁：`./run.sh`，**273 passed**；不调用真实模型、不跑真实长任务。
- 仍未宣称：T15 R2、T19/T20 整体验收、T15 整体长程验收；T24 阈值/参数
  校准未开始；真实多轮长程 T9 行为未完整验收；T15-F1/F2/F3 仍 deferred。
- 已知限制：historian 默认阈值（8 条/keep 2）尚未用真实长轨迹校准；
  `docs/T15_ACCEPTANCE.md` 的 3 条真实长任务是旧 backend 历史证据，
  不能直接作为新核心验收结论。
- 运行产物：执行工作区会生成 `context.archive.json`（T7 archive）；
  accepted A/B/C 夹具数据未修改。
