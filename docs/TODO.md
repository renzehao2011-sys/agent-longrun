# TODO · agent-longrun

> 本仓唯一执行清单。状态：未开始 / 进行中 / ✅。
> 当前执行核心：本仓 `core/` + `workflow/`（2026-12-26 T31-d 完成）；原
> agent-pap 仓库冻结为外部参考，不再是本仓运行时依赖。

> **2026-12-26 T31-d5**：默认运行时已切到自有 `core/`；`vendor/agent-pap`
> 快照、旧 `agent_pap.py`/`agent_pap_executor.py`、旧 `tools/qfp.py` 已移除；
> fixtures/金标 runner 改为读本仓数据。原 agent-pap 仓库仍冻结参考，未修改。
> 详见 `docs/T31D_CORE.md`、`docs/CONTRACT.md`、`docs/VENDORED_AGENT_PAP.md`。

> **2026-12-24 架构决定**：先完成 agent-longrun v1；agent-pap 暂冻结为参考，
> v1 后评估整理/接回；工作流统一在 longrun 开发，原优化模块可继续。

<!-- handoff
step: agent-longrun-v1-t31d-2026-12-26
progress: T31-c5 legacy 逐项分析完成（docs/REVIEW_LEGACY_ANALYSIS.md）；T31-c1/c2/c5..c10 已收口，workflow legacy T13/T14（reviews*、inspect）与旧 tools/qfp.py 已删除；T31-d 自有协议/LLM/executor/runner/verify 已实现并接默认路径（core/），planner/reviewer 默认模型调用切到 core.llm；golden/run.py、golden/repeat.py 已按 core 重写；acceptance/runs/reproduce_initial.py 改读本仓 golden/cases 并重算 manifest；vendor/agent-pap、旧 backend 已移除；新增 tests/test_vendor_independence.py 守卫；新核心真实模型 A/B/C 已跑 3 轮，9/9 O4 PROCEED、测试 30/56/6 全过、测试未修改，证据固定到 acceptance/t31d_smoke/ 与 acceptance/t31d_validation/；golden runner g01×3 真实通过（p1/P3=1.00）；用户要求的旧门禁挑选与错误集新回归已加；T31-a1..a3 执行期 clarify/need/gap 与 T31-b1/b4 T7 ContextArchive/pressure/historian（含 context_policy retention、historian 成本记账）已离线接线并有测试；接线后真实模型 A/B/C 与定向 clarify/historian smoke 通过（修复 planner requirement_refs 非 A<n> 误拦），证据在 acceptance/t31d_wired_smoke/；D13/TTL 决定不恢复固定步数 TTL（docs/TTL_D13_DECISION.md）；T15-F6 已修（budget.rounds 覆盖待执行任务数校验 + 反馈重试）并重跑 C 真实验证 6 passed，证据 acceptance/t31-f6-fix/；T31-a4 真实 T9 smoke（questioner→clarify→planner）通过，证据 acceptance/t31-a4-t9-smoke/；./run.sh 273 passed。
decision: 自有协议保留三区信封但 META 只要求 s，不继承旧七行/旧 compiler 关键词推断；v_lean system 686B 字节与哈希固定；executor 可写范围 = 任务 paths ∪ 显式 allow_paths，denylist 优先、测试默认不可写；verify 跑任务列出的全部测试，无净改动不得 ok；旧 backend 在离线门禁通过、默认切换后移除。
why: T29 旧证据不支持继续在 vendor 核心上堆改动；自有核心与 fixture 自持才能保证离线门禁不依赖外部快照，同时保留 O4 审查正本和用户全部初始设计。
pitfall: T9/T7 接线只做了离线测试，接线后的真实模型 smoke 未重跑；D13/TTL、T15 R2、T15 整体验收、T19/T20 整体验收仍未做/未宣称；新核心 A/B/C 真实模型 smoke 证据在 acceptance/t31d_smoke/，不能替代长程整体验收；旧 accepted A/B/C 与历史真实运行记录仍是旧 backend 证据；workflow legacy T13/T14 模块（reviews*、inspect）与旧 tools/qfp.py 已按 T31-c5 删除；不用 model 自称 verify/token。
constraint: 不改 accepted A/B/C 任务数据、不改 v_lean/默认 system；不宣称 T15/R2/T19/T20 通过；保留 O4 审查正本；保留 T7 上下文栈（workflow.context/context_policy/pressure/historian/progress，用户 2026-12-26 明确要留）；D13/TTL 等未接线项继续后置；agent-pap 原仓库不修改。
-->

<!-- handoff
step: keep-runsh-o4-and-select-old-gates-2026-12-26
progress: 用户确认保留当前 ./run.sh 与 O4 审查门禁；旧 pap 门禁按需挑选后保留 mutation_check（tools/mutation_check.py + tests/test_gate_mutation.py 抽样 g01/g02/g12）、ledger honesty（tests/test_gate_ledger_honesty.py）、side-effect（tests/test_gate_side_effects.py）、handoff 字段完整性（tests/test_gate_handoff.py）；从错误集新增 ERR-043 关键词风险、ERR-055 HINT 模板、ERR-008 内部键泄漏回归（tests/test_gate_error_shapes.py）；./run.sh 255 passed。
decision: 不恢复旧 vendor/旧 19 道脚本原样；只保留对自有 core 仍适用的门禁方法和测试，所有检查进离线 run.sh；当前 ./run.sh 与 O4 正本不动；旧 19 道里依赖旧 pipeline/profile/experiments 的不搬。
why: 用户要保留当前门禁/O4，同时旧 pap 门禁“挑需要的保留”并能从错误集继续长；把门禁收敛成对自有 core 有意义的回归，避免 resurrect 旧核心依赖。
pitfall: mutation 抽样只覆盖 3 条金标、非完整 26 条基线；concurrency/chain_audit 静态扫描未恢复；新门禁不跑真实模型；不得用这些离线测试宣称 T15/T19/T20 验收通过。
constraint: 保留当前 ./run.sh 与 O4 审查正本；保留 T7 上下文模块；不重新引入 vendor/T13/T14 legacy 归档；所有门禁离线、可重复；不改 accepted A/B/C 任务数据与 v_lean/默认 system。
-->

<!-- handoff
step: t31d-multiround-validation-2026-12-26
progress: 新核心 A/B/C 真实模型共 3 轮复跑（第 1 轮 acceptance/t31d_smoke/，第 2/3 轮 acceptance/t31d_validation/）：每轮 A/B/C 均 30/56/6 passed、9/9 O4 PROCEED、测试文件未修改；合计 73 次执行调用、tokens in/out 175275/57773、账本 0 errors；人工核验 9 份报告仅第 1 轮 B 有已知 peak_surcharge minor，无新 findings/人工升级。golden runner 真实验证 g01×3 全过（p1/P3=1.00），证据在 acceptance/t31d_validation/golden-g01/。./run.sh 255 passed。
decision: 用多轮同题复跑+人工核验作为新核心稳定性证据，不覆盖旧 accepted；golden runner 用 g01 小样本真实验证；仍不把同题 3 轮当成 T15 整体长程验收。
why: 用户要求按第二步补新核心真实模型验收证据；三轮可观察执行/审查/cost 稳定性，并确认重写后的 golden runner 真能跑通。
pitfall: 仍是同 3 条简单任务、单一模型、一次执行设置；第 1 轮 B 的 peak_surcharge minor 是旧 T15-F3 已知口径；golden 只验证 1 条金标 ×3 次；不能用这些结果宣称 T15 整体、T20/T19 或模型能力提升。
constraint: 不覆盖 acceptance/runs/{a,b,c}；不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文模块与 O4 正本；离线门禁不跑真实模型；所有新证据固定到仓库并带 MANIFEST。
-->

<!-- handoff
step: t31-a-t7-execution-wiring-2026-12-26
progress: T31-a1/a2/a3 与 T31-b1/b4 已离线接线：T15Driver prepare 保存 questioner/clarifier/answerer/allow_assume；run_step 对 requirement_refs 与任务文本 need:[A1] 做执行前置检查，缺回答时走 clarify，无法回答/锚点不存在返回 needs_clarification 且不执行；replan 对 short planner gaps 做有限轮 questioner→clarify→重试；已答需求通过 StepRequest.requirements 进入 executor prompt。新增 core/context_bridge.py 接入 T7 ContextArchive/pressure/historian/context_policy；executor 跨 step 加载/保存 context.archive.json；观察归档、压力 band 预算/回收、historian 自动压缩（fail-closed）与 runtime 的 historian 成本记账已接；新增 tests/test_execution_clarify.py、tests/test_execution_context.py，./run.sh 265 passed。
decision: 执行期 clarify 复用本仓 workflow.questioner/clarify（不另写协议），T9 的 need 语义映射为 Task.requirement_refs + 文本 need，已答需求随 StepRequest 传给 executor；T7 用 core/context_bridge 桥接保留模块，archive 由 executor 落在 T15 root；historian 用独立 tracked_call(component="historian") 记账。
why: 用户确认 T7 上下文模块必须保留并要求继续原计划；执行期前置检查避免“缺需求回答仍执行”，short planner gaps 不再只停 needs_clarification；archive/pressure/historian 接线让长跑观察可回收、可压缩、可计费。
pitfall: 真实模型 smoke 未在接线后重跑；historian 触发默认阈值（8 条/压力带）尚未用真实长轨迹校准（T24）；模型 core runner 自身的 E_MODEL_NEED 仍是失败路径，未接成执行期 clarify；D13/TTL/旧 claims 老化仍未做；context.archive.json 是新运行产物，不影响 accepted 夹具。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；离线门禁不跑真实模型；不宣称 T15/R2/T19/T20 验收通过；D13/TTL 等未接项继续后置。
-->

<!-- handoff
step: post-wiring-real-smoke-2026-12-26
progress: T31-a/b 接线后真实模型验证完成：A/B/C 重跑 30/56/6 passed、O4 PROCEED（B 为已知 peak_surcharge minor；A 产生 1 条 observation archive）；定向 smoke 以假 planner+真实 executor/historian 验证执行期 clarify 写回 A1、REQUIREMENTS 传入 executor、预置 archive 2 条触发 historian 压缩成 1 compartment，成本账本记录 executor 与 historian；修复真实运行发现的 planner requirement_refs 非 A<n> 误拦执行（planner adapter/T15Driver 过滤 + 回归测试）；C 曾因 planner budget.rounds=2 按设计 budget_exhausted，重跑通过；证据固定 acceptance/t31d_wired_smoke/（含 MANIFEST/attempts/targeted），./run.sh 269 passed。
decision: 真实 smoke 证据也固定到仓库并带 manifest；requirement_refs 只接受 A<n> 锚点；planner budget 过小不改 driver 预算语义，只记录为 planner 校准问题；historian 定向验证把阈值人为降到 2/1，默认阈值仍保留。
why: 接线后真实模型运行能暴露离线测试看不到的 planner 输出形状；修复后用 A/B/C 与定向场景验证 clarify/T7/historian/cost，不把同题 smoke 当整体验收。
pitfall: A/B/C 本次 B/C 无 observe，未触发 historian；定向 smoke 的 planner 是固定假 planner；C 首次尝试因 planner budget rounds=2 未完成（非接线失败）；真实长程 T9/T7 行为、T15 整体验收、T20/T19 仍未宣称；D13/TTL 未做。
constraint: 不覆盖 acceptance/runs/{a,b,c}；不改 accepted 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；真实 smoke 证据不进入离线门禁实跑；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: d13-ttl-decision-2026-12-26
progress: D13/TTL 决策落盘 docs/TTL_D13_DECISION.md：不恢复旧 claims_ttl_steps=8/固定步数 TTL；当前只产生 answer claims，按 REQUIREMENTS 锚点证据哈希 verify 失效，并走显式 invalidate_requirement/rework/人工回答；workflow.claims.due() 空、debt_line()“无”保持有意设计；未来若引入 behavior/verification claims，再另立证据新鲜度设计并经 T24 校准，默认关闭，不沿用 8。
decision: 不把未标定的旧 TTL 搬到新 workflow；answer claim 不按步数老化；D13 不阻塞 T9 执行期接线；行为 claim TTL 是新设计而非迁移。
why: 旧 TTL 默认 8 是估算；用户回答/需求不应因走 N 步静默过期；当前代码证据由 gate/verify/pre-post 快照/O4 审查承担，无行为 claim。
pitfall: 未来引入行为 claim 时不能直接复用此决定或旧 8；需要哈希/门禁证据与 T24 数据；当前 due 空意味着 context_policy 的 due pin 不生效，这是预期而非漏接。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；D13/TTL 变更需另立设计与证据。
-->

<!-- handoff
step: t15-f6-planner-budget-fix-2026-12-26
progress: T15-F6 已修（commit f569b23）：planner_adapter initial prompt 要求 budget.rounds >= 待执行任务数；parse_initial_plan 对不足预算抛 PlannerOutputError；make_initial_planner 重试时把上次错误反馈给模型；不静默放宽 driver 预算语义。新增测试 tests/test_planner_adapter.py 两条（拒绝不足/带反馈重试），./run.sh 272 passed；真实 C 重跑 6 passed、O4 PROCEED、plan budget.rounds=3、7 calls/tokens 8737/3632；另用真实模型强制第一次 budget.rounds=0（1 任务）验证 2 次真实调用、第二次带错误反馈后通过，证据 acceptance/t31-f6-fix/（含 retry-real-smoke、MANIFEST 与测试守卫）。同轮完成错误集审查与更正：23 条 ERR 加复核注记/纠正，ERR-004/006 状态改 Mitigated，错误集 lint 通过，error-dataset push 成功。
decision: 把“planner 预算必须覆盖任务数”作为 planner 输出契约和解析校验，重试带错误反馈；不在 driver 里偷偷把预算调大；C 真实验证只证明修复后通过，重试路径由离线测试覆盖。
why: 真实 smoke 暴露 planner rounds=2/3 tasks 会让任务被预算提前截断；预算本应由 planner 负责且用户确认，driver 静默改预算会改变语义；带反馈重试让模型能修正格式/约束错误。
pitfall: 真实 C 首输已给 rounds=3，重试链路靠 retry-real-smoke 人为注入第一次预算不足来验证；若未来模型持续给不足预算，4 次重试后仍会报错（预期），不能把“修了校验”说成“永不 budget_exhausted”；错误集里 020/021 提到 agent-pap 文档/注释残留旧结论，未在本次改动 agent-pap。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；planner 预算语义改动需保持 driver 显式预算检查。
-->

<!-- handoff
step: t31-a4-t9-real-smoke-2026-12-26
progress: 真实模型 T9 smoke 完成（acceptance/t31-a4-t9-smoke/）：小仓库任务故意保留 Counter.reset() 返回值歧义，真实 runtime 调用 questioner→clarify→planner；questioner 提出 1 个 A1 问题，clarify 按默认值回答 None（source=ASSUME）并写 REQUIREMENTS.md 与 ASK_QUEUE.md，planner 读取 REQUIREMENTS 后 prepare=ready、生成 plan P1/T1、budget.rounds=3；成本 questioner 1 call(471/287)、planner 1 call(1018/795)。./run.sh 273 passed。
decision: 用真实模型 + 明确歧义任务做一轮 questioner→clarify→planner smoke；只把这一次 smoke 标为 T31-a4 证据，不把它外推为多轮长程 T9 行为一致或 T15 整体验收。
why: 之前 A/B/C 与定向 clarify smoke 没有完整覆盖“真实 questioner 生成问题→clarify 写 A1/ASK_QUEUE→planner 读取需求”的链路；本次补上真实模型证据，且复用了 T15-F6 的预算校验。
pitfall: 这是单轮、单模型、受控小仓库；questioner 只产生 1 个问题；ASK_QUEUE 的 A1 是 ASSUME，需要人工确认；不能宣称 T31-a4 的“长程行为一致”全部完成。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；真实 smoke 证据不进入离线门禁实跑。
-->

<!-- handoff
step: v0.9-release-2026-12-26
progress: 发布 agent-longrun v0.9：新增 CHANGELOG.md（v0.9 - 2026-12-26）并更新 README 顶部状态；发行内容覆盖自有 core/、T9/T7 执行期接线（T31-a1..a4、T31-b1/b4）、T15-F5/F6 修复、T31-d fixtures/O4 保留、真实模型 A/B/C 与接线后/定向/T15-F6/T9 smoke 证据；./run.sh 273 passed。错误集 55 条复核与 23 条修正在独立 error-dataset 仓库 fa6a189，不包含在本仓发行代码内。
decision: v0.9 作为 1.0 前预发布，按当前 HEAD 打 annotated tag；README/CHANGELOG 如实保留未完成边界，不把 smoke 写成 T15 整体验收。
why: 核心与 T31 收口、T9/T7 接线和真实模型证据已能形成一个可回看的预发布基线；先冻结版本便于后续 T24/长程验收在独立证据上继续。
pitfall: 未包含 T24 阈值校准、T15 R2、T19/T20、真实多轮长程 T9 验收；historian 默认阈值未用真实长轨迹校准；T15-F1/F2/F3 仍 deferred；错误集候选 T15-F5/F6 仍为 run-side candidate，未合并；错误集修正与 agent-pap 文档残留不在本发行版。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；发行 tag 推送后不重写已发布 tag。
-->

<!-- handoff
step: next-backlog-organized-2026-12-27
progress: 按用户要求整理下一批待办：主线先做 T24-T7-BASE（真实长轨迹下默认 historian/pressure 采样，默认 8/2 不触发则 4/2、2/1 对照，不改默认），再做 T15-LONG-AC1（非 A/B/C 的更长 T15 验收）；额外记上 O5-F5F6（run-side candidate 需独立+人工审查后合并）、REL-V0.9-POST（tag 不移动，README 在 tag 后更新，必要时另发 v0.9.1）、ERR-PAP-RESIDUAL（agent-pap 旧文档残留，可选）。当前推荐路径与 T24 段已同步；./run.sh 273 passed；README 重写 commit 0cca027，tag v0.9 仍指向 62e60a6。
decision: 主线顺序定为 T24-T7-BASE → T15-LONG-AC1；候选合并和旧仓库残留不混入主线；v0.9 已发布 tag 不重写，README 收尾作为后续可选发布决定。
why: 测试/接线/发布已经形成基线，下一步缺的是真实长轨迹数据而不是继续加未验证机制；候选合并需要独立与人工审查，不能由实现者自行合并。
pitfall: T24-T7-BASE 只是基线采样，不能直接宣称 T24 完成；如果默认阈值不触发，4/2、2/1 对照只是收集边界，不能悄悄改默认；T15-LONG-AC1 也不等于 T15 整体验收；O5-F5F6 不能自动写入 error-dataset。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；真实长轨迹采样不进入离线门禁；已推送 tag 不移动。
-->

<!-- handoff
step: t24-t7-baseline-2026-12-27
progress: 完成 T24-T7-BASE 默认参数受控真实轨迹采样（acceptance/t24-t7-baseline/）：8 个固定小任务全部 ok，真实 executor 按任务要求先 observe 源/测试再修改，archive 16 条 observation；默认 historian 8/2 在 T4 第一次压缩 6 条，T7 第二次压缩 6 条，最终 12 compacted/4 live/2 compartments；executor 32 calls（45041/9792）、historian 2 calls（1068/2356），errors=0。pressure 全部 defer（默认 context_window=None 的 128k 假设窗口），无回收/omitted；新增 T24-T7-PRESSURE 后续可选采样。./run.sh 274 passed；下一主线 T15-LONG-AC1。
decision: 只把本轮作为默认 historian 计数阈值和成本基线，不据此改任何默认；pressure 未触发是默认窗口下的观测结果，不能宣称 pressure 已验证；新增可选 T24-T7-PRESSURE。
why: 之前 T7 只有单测/定向人工阈值（2/1）和短 smoke，缺少真实执行链上默认 8/2 的实测；8 任务受控计划保证 16 条观察，真实 executor/historian 调用提供可复算成本。
pitfall: 计划是脚本固定、reviewer/gate 关闭、仅 executor/historian 真实调用；pressure 全是 defer，无 omitted/reclaim；模型多次重复 observe 触发 observe_refused；这是基线采样，不是 T24 完成或 T15 整体验收。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20/T24 验收通过；真实模型采样不进入离线门禁。
-->

<!-- handoff
step: t15-long-ac1-2026-12-27
progress: 完成 T15-LONG-AC1 新的 6 任务跨文件长验收（acceptance/t15-long-ac1/）：真实 questioner 提 A1（shipping 负重量）→ clarify 写 REQUIREMENTS/ASK_QUEUE（source=ASSUME）→ planner 生成 6 任务并引用 A1 → executor 6/6 done、6 tests passed（T6 一次 fmt_error 后重试）→ O4 milestone 审查 T6 PROCEED，0 findings；短程 planner 返回 tasks=[]，run completed，CLI exit 0。总成本 11 calls、tokens 14456/5875、errors=0（questioner 1、planner 1、executor 7、reviewer 1、short_planner 1）；plan budget.rounds=8；A1 待人工确认；无 rollback/人工队列触发；无 T7 archive（无 observe）。途中两次失败：next>2 prepare 失败、纯验证 done_when 导致 short planner gaps（needs_clarification）；拆分修复（commit 3ad26dd：next 上限校验 + prompt 约束）后第三次 completed；两个缺陷均登记 run 侧 candidate（T15-F7/F8）。./run.sh 277 passed。
decision: 把这次真实 6 任务完成作为 T15-LONG-AC1 证据，不改 T15 整体验收口径；两个 planner 缺陷用 prompt/解析校验修复而非放宽 driver/plan 校验；A1 的 ASSUME 保持待人工确认，不在脚本里伪装人工回答。
why: A/B/C 之外的新 6 任务、真实 questioner/planner/executor/reviewer 才能暴露 planner 输出字段和结束条件的真实问题；修复后完成链路，且保留了两次失败尝试可复核。
pitfall: 单模型、单条自造小仓库任务；O4 只在 milestone 节点 T6 一次、不是逐任务审查；人工队列未触发；A1 是 ASSUME；没有 T7 observe/historian；不能宣称 T15 整体或长程一般性通过。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；真实 smoke 不进入离线门禁；已推送 tag 不移动。
-->

<!-- handoff
step: t24-t7-pressure-2026-12-27
progress: 完成 T24-T7-PRESSURE 显式小窗口 probe（acceptance/t24-t7-pressure/）：context_window=2000/context_budget=2000、大源文件每条约 2932 tokens；两条受控真实 executor 轨迹都出现 defer/execute/force。historian-on（默认 8/2）20 executor calls、pressure 下 historian 6 次压缩/6 compartments、无 dropped/omitted；no-historian 隔离 20 executor calls、4 条 dropped、8 live、pending_reclaim=[5,6,7]，验证 force 回收与窗口 omitted（非默认组合）。./run.sh 278 passed；之前 T15-LONG-AC1 6 任务已 completed（next>2 与纯验证 done_when 修复 commit 3ad26dd，T15-F7/F8 candidate）。T24 仍未完成，不改默认。
decision: 把两条 probe 分别记为默认 historian 行为与非默认回收隔离行为；不把 no-historian 回收结果外推到默认组合，不据单条小窗口采样改 T24 阈值。
why: 默认 context_window=None 永远 defer；小窗口下 historian 先压缩会掩盖回收/omitted 路径，必须用隔离 probe 才能验证 force drop 与 pending_reclaim；这也解释了默认长任务中为何只看到 historian 压缩。
pitfall: 源文件故意放大、计划固定、reviewer/gate 关闭、historian no-historian 是非默认设置；只能作为 T7 pressure 路径数据，不是真实长项目阈值校准或 T15 整体验收；T24 仍需更长真实项目轨迹。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20/T24 验收通过；真实 probe 不进入离线门禁。
-->

<!-- handoff
step: t15-long-ac2-2026-12-27
progress: 完成 T15-LONG-AC2 多 big-step 验收（acceptance/t15-long-ac2/）：8 任务，初始计划由脚本固定 T1–T4 且 done_when 含 8 条；真实 short planner 3 次调用——T4 后生成 T5–T6（阶段 1，revision 10），T6 后生成 T7–T8（阶段 2，revision 15），T8 后返回 tasks=[]；8/8 任务 done，run completed，12 calls/12854/1930 tokens，errors=0（questioner 1、executor 8、short_planner 3）；plan revision 19；无 requirements/T7 archive/人工队列；reviewer 关闭（AC1 覆盖 O4）。./run.sh 279 passed。
decision: AC2 用受控初始计划（脚本固定 T1–T4）专门验证 short planner 接续；真实 questioner/clarify、short planner、executor 调用；reviewer 关闭并在证据中注明，不重复 AC1 的 O4 验证。
why: AC1 只走了一个 big step、短程规划直接收敛，没有覆盖“所有当前任务完成→short planner 生成下一批→再收敛”的滑动窗口路径；AC2 用 3 批任务验证了这个路径。
pitfall: 初始计划不是真实 initial planner 输出；单模型、单条自造小仓库；无人工/恢复路径；short planner 一次只生成 2 个任务（T5–T6、T7–T8）可能受窗口限制，不能外推到任意长项目；不能宣称 T15 整体验收通过。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；真实 smoke 不进入离线门禁。
-->

<!-- handoff
step: error-candidate-review-packet-2026-12-27
progress: 整理并合并 T15-F5/F6/F7/F8 四条错误候选（acceptance/error-candidates-review-2026-12-27/）：candidates.json、候选快照、proposed/ERR-056..059 与审阅清单；修正测试基线 279→280、SPEC 必填项口径、ERR-059“仅 prompt 约束未加机制兜底”边界。2026-12-27 经独立审查（reviewer=lead）与人工确认（用户“我都看过了”）后合并进 error-dataset：新增 ERR-056..059，errors/README、CATEGORIES、根 README 同步到 59 条，合并 commit c16481d；同提交修复原错误集根 README 索引错位、7 条缺 `## 现场`、ERR-015 级别格式、ERR-019/020/021 文档残留（agent-pap 2f6f4b1）、ERR-045/047 表述，并给 lint 增加现场/级别/根 README 位置/分类计数检查。error-dataset ./run.sh 通过；./run.sh 280 passed。
decision: 审阅者 lead 与候选作者 agent 区分，人工审批为用户；合并与错误集遗留修复放同一 error-dataset commit c16481d，agent-pap 文档残留单独 commit 2f6f4b1；审批记录写入 candidates.json/README 后保持 merge_approved=true。
why: 四条候选的失败尝试、修复 commit、回归测试与真实运行证据已逐条核实；审阅发现原错误集存在索引错位、必备章节缺失和状态/说明冲突，用户明确要求一并修复；合并前记录双审批以满足 require_merge_approval。
pitfall: error-dataset 编号只增不减，下一条从 ERR-060 起；原条目历史叙述保留，新增事实用 2026-12-27 复核注记；agent-pap 工作区仍有既有未提交的 concurrency.json，不属于本轮；不要移动或复用 ERR-056..059。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；error-dataset 后续修改仍需遵守 SPEC 并跑 ./run.sh。
-->

<!-- handoff
step: t15-long-ac3-2026-12-27
progress: 完成 T15-LONG-AC3 人工审查/拒绝回滚/重启恢复验收（acceptance/t15-long-ac3/）：3 个 calc 任务，真实 deepseek-flash executor，受控 ASK_ME reviewer，计划固定、gates 关闭。T1 executor 1 次→review_blocked→新 driver 实例 accept_review 成功、不重跑；T2 executor 1 次→ASK_ME→reject_review 回滚 src/calc_b.py、task active、pending 清空→第 2 次 executor→PROCEED；T3 再次新 driver 实例重启后完成；3/3 done、4 calls/2304/330 tokens、errors=0、review queue 空、pending 不存在。首次尝试暴露 T15-F9（accept_review 未恢复原 reviewer，T2 被强制 PROCEED 跳过审查）；已修 `accept_review` finally 恢复 reviewer，新增 test_human_accept_restores_reviewer_for_later_tasks，修复 commit a1b4d4d；首次失败现场保留 attempts/attempt1-reviewer-leak/，候选 CAND-2026-12-27-human-accept-reviewer-leak.md 未合并 error-dataset。./run.sh 282 passed。
decision: 用受控计划 + 受控 ASK_ME reviewer 专测人工/恢复路径；真实 executor 保留；gates 关闭、reviewer 不是真实 O4，边界写入 README；新 driver 实例模拟重启；T15-F9 立即修复并保留 fail 证据，候选不自动写权威错误集。
why: AC1/AC2 全是正常路径，未覆盖人工 accept/reject、源码回滚、review-only 恢复和跨实例续跑；受控 reviewer 才能稳定触发 ASK_ME；首次运行正好暴露了 accept_review 的真实状态泄漏。
pitfall: reviewer 是 stub、人工动作是 driver API 模拟、重启不是 kill -9、gates 关闭；不能宣称真实 O4/人工 UI/崩溃恢复；单模型、自造小仓库；T15 整体验收仍未完成。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；真实 smoke 不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: more-long-trajectories-2026-12-27
progress: 补两条长轨迹。T15-LONG-AC4（acceptance/t15-long-ac4/）：真实 questioner + initial planner + 10 任务 executor + O4 milestone（节点 T9）+ short planner；10/10 done、run completed、budget rounds=10、revision 21；1 次 O4 PROCEED/0 findings；14 calls/16800/4403 tokens、errors=0；无 requirements/ASK/T7 observe。T24-T7-LONG2（acceptance/t24-t7-long2/）：12 任务默认 context_window=None 长轨迹，真实 executor/historian；archive 23 条（18 compacted/5 live/3 compartments）、historian 3 次；43 executor calls、共 46 calls/72770/19442 tokens、errors=0。另整理 T15-F9 待审包（acceptance/error-candidates-review-2026-12-27-t15-f9/）：候选快照、拟 ERR-060、candidates.json、README、MANIFEST，merge_approved=false，等待用户批量审阅；未写 error-dataset（当前 pin 7b444aa，59 条）。./run.sh 284 passed。
decision: 在 AC1/AC2/AC3 之外补真实 planner 长轨迹和默认窗口 historian 长轨迹两条；前者补真实初始规划/10 任务/O4 成本数据，后者补默认 historian 多次压缩数据；不改任何阈值。T15-F9 单独做待审包，不并入已合并的 ERR-056..059 包。
why: 之前 T24 默认窗口只有 8 任务 16 obs、T15 只有 6/8/3 任务；更长轨迹能暴露 task 顺序、预算、historian 压缩次数与成本差异；T15-F9 是新缺陷，必须先走独立+人工审批再进权威错误集。
pitfall: AC4 仍是自造小仓库、一个 big-step、O4 只审节点 T9；T24-LONG2 计划固定、reviewer/gate 关闭、未采集 pressure 明细；默认窗口仍不代表真实项目阈值；两条都不能宣称 T15/T24 验收通过。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20/T24 验收通过；真实长轨迹不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: t15-f9-review-merge-2026-12-27
progress: 完成 T15-F9 批量审查后的 3 项修正并并入 error-dataset ERR-060：F9 审阅包 README 审批门补上独立审查必须提供 evidence；AC3 失败现场补存 attempts/attempt1-reviewer-leak/attempt1-error.log（IndexError traceback）；新增 `test_human_accept_restores_reviewer_on_failure_paths` 覆盖 run_step 抛异常/返回非 ok 后 reviewer 恢复。用户给出“基本通过，可作为独立审查材料；建议修 3 个小点”，修完明确“改好了以后写进错误集就行”。error-dataset 新增 ERR-060，同步 errors/README、CATEGORIES（pap-longrun S1 11→12、总数 59→60）、根 README；lint 60 entries index synced；合并 commit `78f4387`。F9 审阅包记录独立审查 reviewer=lead APPROVE + 人工审批=user，merge_approved=true；`./run.sh` 285 passed。
decision: 按用户审查意见只修 3 个具体点再合并，不扩大条目；ERR-060 保持 S1/Fixed；独立审查 reviewer=lead、人工审批=user，按既有 O5 角色记录；合并 commit 写回 F9 审阅包。
why: 用户明确基本通过但要求补齐 evidence 要求、失败 traceback、失败路径回归后才写入；这三项直接对应 O5 审批门和 reviewer 恢复的回归风险。
pitfall: 错误集编号 060 已占用，后续从 ERR-061 起；failure-path 测试是通过 monkeypatch run_step 模拟异常/非 ok，不是实际内部异常；AC3 的 reviewer 仍是 stub、gates 关闭、重启仍是新 driver 实例；不要把这些证据外推为真实 O4/崩溃恢复。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；error-dataset 后续修改仍需 SPEC + ./run.sh；真实 smoke 不进入离线门禁。
-->

<!-- handoff
step: t15-long-ac5-2026-12-27
progress: 完成 T15-LONG-AC5：4 任务、真实 O4 every-step、4 条 gates、两子进程（kill/resume）。kill 进程在 T1 executor 后、真实 O4 前 SIGKILL 自己（returncode -9）；现场 review.pending.json 存在、T1 active、T2–T4 pending、T1 executor 1 次。resume 进程重新构建 runtime，T1 不重跑，T1–T4 真实 O4 every-step 全 PROCEED/0 findings、4/4 done、pending 清空；11 calls/14546/6338 tokens、errors=0。首次尝试暴露 T15-F10：every_step 仍用 milestone 全量门禁，尚未执行的 T2–T4 测试 fail 导致 T1 被 NARROW 卡住；修 `review_layer = step if every_step else milestone`，加测试 test_every_step_review_uses_step_gate_layer，commit 2937b53；T15-F10 待审包 acceptance/error-candidates-review-2026-12-27-t15-f10/（拟 ERR-061，merge_approved=false）待用户批量审阅。./run.sh 288 passed。
decision: 用实际子进程 SIGKILL + 新进程恢复，不再用新 driver 实例模拟；kill 点固定在 T1 执行后、真实 O4 前以覆盖 pending review；保留真实 gates 和真实 O4 every-step；T15-F10 立即修复并保留首个 NARROW 证据，不自动写 error-dataset。
why: AC4 只有 milestone、AC3 是 stub reviewer/gates off/新 driver 实例；AC5 才能验证真实 every-step O4、step 门禁与 SIGKILL 后的 pending review 恢复。首次运行正好暴露 every-step 层选择错误。
pitfall: SIGKILL 是 reviewer wrapper 在确定点自杀，不是随机时刻崩溃；T1 resume 的 recovery 覆盖 pending review，不证明任意写入中断安全；单模型、自造小仓库；T15-F10 待审、未合并 error-dataset；不宣称 T15 整体验收。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；真实 smoke 不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: t15-f10-review-merge-2026-12-27
progress: T15-F10 经用户批量审查通过；按两个可选精确化建议修：候选/拟条目现象改为“首次尝试（kill→resume 后）”，审阅包合并说明补 pap-longrun 合计 17→18。error-dataset 新增 ERR-061，同步 errors/README（共 61 条）、CATEGORIES（pap-longrun S1 12→13，合计 17→18）、根 README；lint 61 entries index synced；合并 commit `6ccc663`。F10 审阅包更新 merge_approved=true（reviewer=lead / human=user），记录两个精确化；AC5 manifest 与 F10 包 manifest 已更新；./run.sh 288 passed。
decision: 按用户“通过”直接合并；保留原候选发现记录，仅精确现象时点；错误集计数按 CATEGORIES 同时更新 pap-longrun 合计；审批记录沿用 reviewer=lead、human=user。
why: 用户核验确认修复与证据链、计数、SPEC 都正确，仅建议两处措辞/计数精确化；合并后 error-dataset 才成为权威记录。
pitfall: 错误集编号 061 已占用，后续从 ERR-062 起；下次合并仍需按 CATEGORIES 分主分区合计同步；AC5 的 SIGKILL 是受控点，不是随机崩溃；F10 修复只影响 T15Driver review layer 选择。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20 验收通过；error-dataset 后续修改仍需 SPEC + ./run.sh；真实 smoke 不进入离线门禁。
-->

<!-- handoff
step: v0.9.1-release-2026-12-27
progress: 完成 v0.9.1 发布准备：新增 docs/EVIDENCE_SUMMARY_2026-12-27.md 汇总 T15-LONG-AC1..AC5、T24-T7 三条、error-dataset ERR-056..061 与未覆盖边界；CHANGELOG 新增 v0.9.1；README 状态/文档入口更新；REL-V0.9-POST 关闭。离线门禁 288 passed；v0.9 tag 保持不动；新建 annotated tag v0.9.1 指向发布提交并推送。
decision: v0.9.1 作为 v0.9 后的证据/修复补丁预发布，不移动 v0.9 tag；发布说明明确不宣称 T15 R2/T19/T20/T24 验收或整体长程通过；证据汇总只做索引不新增验收结论。
why: v0.9 之后积累了大量真实模型证据与两个审查层/恢复缺陷修复，旧 tag 内容已落后；单独打 v0.9.1 保留已有 tag 可复现性，同时让 README/CHANGELOG 与最新证据对齐。
pitfall: v0.9.1 仍是 pre-1.0、仍以自造小仓库为主；AC2/AC3/AC5 的受控边界、T24 阈值未校准必须保留；不要移动或重建 v0.9 tag；不要宣称 T15 整体验收。
constraint: 不改 accepted A/B/C 任务数据与 v_lean/默认 system；保留 T7 上下文栈与 O4 正本；不宣称 T15/R2/T19/T20/T24 验收通过；真实 smoke 不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: executor-role-system-2026-12-27
progress: 用户问 v_lean 是什么/有哪些替代并批准修改后，生产 executor 默认 system 从 legacy v_lean 槽切换为 276B `executor_role` 角色提示词：只保留角色边界，格式/验证由 user PROTOCOL_HINT、parser、worker/gates 承担；新增 `core.system.build_executor_system()`，`make_step_executor`/`t15_runtime`/`t15_cli` 默认 slot=executor_role，显式 slot=v_lean 仍使用 686B 冻结 legacy system；golden assemble 记录同步。4 任务真实 deepseek-flash A/B：executor_role 与 v_lean 都 4/4 done、4 calls，system 112 vs 290 字符（276 vs 686 字节）、本地估算 tokens_in 1860 vs 2268；evidence acceptance/executor-system-ab/。`./run.sh` 290 passed。v0.9.1 tag 仍指向旧发布提交（288 passed）；本轮主分支未打新 tag，README 已标注当前 main 未发布改动。
decision: 采用“角色作用域 system + 代码/HINT 执行约束”替代通用 v_lean 槽；不做无 system、结构化输出、动态槽选择（风险/改造成本/当前单角色不需要）；v_lean 保留作为可复现 legacy 对照，不移动 v0.9.1 tag。
why: v_lean 的 control law 与精简槽说明大部分已由 PROTOCOL_HINT、协议 parser、worker.verify、gates 和 O4 承载；executor 只需要明确的角色边界。276B 角色 prompt 更短且与 legacy 协议槽解耦；真实 A/B 验证默认路径与旧槽都能完成相同 4 任务，未见回归。
pitfall: A/B 只有 4 个简单独立任务、每边 n=1，不能宣称质量或长期稳定性更优；v_lean 仍是 686B 冻结 legacy，历史证据/文档中 v_lean 记录不要改写；当前 main 与 v0.9.1 tag 不同（290 vs 288），发新版本前需明确。
constraint: 不改 accepted A/B/C 任务数据；保留 legacy v_lean 686B 字节与 T7 上下文栈、O4 正本；不宣称 T15/R2/T19/T20/T24 验收通过；真实 smoke 不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: structured-output-ab-2026-12-27
progress: 完成结构化输出四组 pilot（acceptance/structured-output-ab/）：text / json_prompt / json_object / json_schema ×4 金标（g01/g03 短、g21/g23 长文件）×2 repeats=32/32 通过；每次独立 workspace、真实 deepseek-flash、executor_role system。无 format retry/abort/bug；text 总 tokens 最少 21834，json_prompt 24145、json_object 23982、json_schema 23931（schema 增输入、prompt/object 增输出）。新增可选 JSON 协议/response_format 支持与单测；默认仍 text 信封；扩大实验（全金标/多任务/planner/reviewer/strict schema）记 TODO STRUCTURED-OUTPUT-AB2。./run.sh 294 passed。
decision: 只做 pilot 不改默认协议；4 组条件分别为 text、JSON prompt（不开 response_format）、json_object、json_schema；选择 2 短+2 长文件金标，每 case 2 repeats；结果全部通过但样本 ceiling effect 明显，暂不迁移默认，保持 text。
why: 用户要求结构化输出/非结构化输出对照并细分条件；金标已有可复算 harness，但 4 个简单金标不足以证明结构化输出质量优势；先测出格式/成本方向，再决定是否扩大。
pitfall: 32 次全部通过可能是任务容易而非组无差异；tokens 是 provider 本地返回/本地估算混合口径，不能直接外推成本；JSON schema 为宽松 schema；planner/reviewer 未测；不能以此改默认协议或宣称结构化输出更优。
constraint: 不改 accepted A/B/C 任务数据；保留 legacy v_lean 686B 与 T7 上下文栈、O4 正本；默认文本信封；真实 smoke 不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: structured-output-expanded-2026-12-27
progress: 扩大结构化输出实验并修复两个金标/harness bug。全 26 金标×4 组=104 次；initial 7 个失败全部是 g11（任务要求加 sorted 参数但 golden runner 不允许签名变更；text 组靠 replace 绕过，3 个 JSON 组模型拒绝/失败）与 g17（任务写 tests/test_coupon.py，harness 实际写 tests/test_case.py，四组都 E1）。已修 case 支持 allow_signature_change 并在 golden/run.py 透传；g17 任务路径改 tests/test_case.py；commit 74fbd9d；修复后 g11/g17×4 组 8/8 通过。自写 6 任务×4 组=24 次全 6/6；text 总 token 仍最低。用户新提出 A/B/C 三档与短/长策略；已修正为动作通道保持严格 C，A/B/C 用于报告/交接层，并沉淀 docs/OUTPUT_CONSTRAINT_LEVELS_2026-12-27.md、TODO OUTPUT-AB-C-REPORT（未跑）。./run.sh 296 passed。
decision: 动作通道（executor DELTA/actions）不能做 A/B/C 试验，必须精确可执行；A/B/C 只用于报告/交接/审查摘要等语义可读层；关键字段允许 not_run/unknown+reason，不能强制填满产生虚构；报告层实验作为独立任务，不阻塞当前默认协议。
why: 用户框架解决的是“固定信息接口、不固定信息表达”；现有 text/json 对照都是 C 级动作协议序列化，与报告层 A/B/C 不是同一问题；全金标实验的失败也说明先修 harness bug 才能比较协议；短任务 ceiling effect 说明需要 harder/报告层指标。
pitfall: 26 金标不是长程真实项目；g11/g17 修复只影响 golden harness/case，不证明模型能力；A/B/C 报告实验尚未实现；不能根据本轮数据断言 A/B/C 优劣；当前 main 仍未发布新 tag（v0.9.1 指向 bfa1a86）。
constraint: 不改 accepted A/B/C 任务数据；保留 legacy v_lean 686B 与 T7 上下文栈、O4 正本；默认文本信封；真实 smoke 不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: system-strategy-ab-2026-12-27
progress: 补 system 策略对照（acceptance/system-strategy-ab/）：role/v_lean/no_system_hint（role 文本放 extra_user）/no_system_only_hint ×6 金标（2 短+4 长文件）×2 repeats=48 次全 12/12 通过。总 tokens：role 22890/7853，v_lean 24318/11658，no_system_hint 24577/10274，no_system_only_hint 22036/6575；无 system 仅 PROTOCOL_HINT 最低，role 低于 v_lean；空 system 被 provider 接受。默认仍保留 executor_role（48 次小样本不足以切无 system）。用户问的其他可改项已拆 TODO：OUTPUT-TOOL-CALLING、OUTPUT-DYNAMIC-SLOT、OUTPUT-CODE-ENFORCE 未做；OUTPUT-AB-C-REPORT 设计已记录未跑。./run.sh 298 passed。
decision: 按实验轴拆分而不是一次大杂烩：动作通道序列化、system 策略、报告层 A/B/C 分开；tool calling/动态槽/更多代码约束单列。无 system 结果只作为候选，不改默认；不把 no-system 的 HINT 简化外推到长程复杂任务。
why: 这些可改项作用于不同层，混在一起会造成不可归因；当前 48 次实验足以说明“简单金标上无 system 也可工作且更省”，但不足以证明长程安全；显式记录未做项，避免看起来已经全部验证。
pitfall: 6 个金标×2 repeats 样本小；role 和 no_system 差距也可能来自波动；空 system 仍是 provider 收到空 system 消息，不是彻底移除消息；tool calling 未实现；默认不是 no-system。
constraint: 不改 accepted A/B/C 任务数据；保留 legacy v_lean 686B 与 T7 上下文栈、O4 正本；默认文本信封/executor_role；真实 smoke 不进入离线门禁；error-dataset 只由独立+人工审批后合并。
-->

<!-- handoff
step: output-ab-c-report-pilot-2026-12-27
progress: 完成报告层 A/B/C/C-epistemic pilot（acceptance/report-format-ab/）：短成功+长 partial/not_run 两状态×4 组×2 repeats=16 次报告生成+下游 JSON 抽取。第一版单 test_status 无法表达 5 passed+1 not_run，C/C_epistemic 出现 wrong claim；第二版改 per-test tests[] 后 15/16 抽取成功；C_fields/C_epistemic 各 4/4 完整且 wrong=0；报告输出 token 短任务 A346/B132/C_fields252/C_epistemic1666，长任务 A1025/B755/C_fields730/C_epistemic5024。A_free 长状态一次抽取器把测试路径误填 files；B 短状态一次抽取 JSON 解析异常；抽取器/任务质量/更多状态待下一轮。已更新 docs/OUTPUT_CONSTRAINT_LEVELS_2026-12-27.md、README、CHANGELOG、EVIDENCE_SUMMARY；TODO OUTPUT-AB-C-REPORT 标 pilot 部分完成、新增 OUTPUT-AB-C-REPORT2。./run.sh 299 passed。
decision: 报告中多值字段必须用列表（tests[]）而不是强迫聚合单状态；C_fields 作为较平衡候选，C_epistemic 只在关键节点/交接使用；暂不接入生产报告层；下一轮先修抽取器可靠性并补任务质量/更多状态，再决定。
why: 用户原则强调固定结构、关键字段严格语义、允许空状态、区分事实/推断/计划；第一版实验正好证明“字段粒度选错会制造错误”，第二版验证了 per-test 列表。
pitfall: 16 次 pilot 样本小；下游抽取器与报告生成同模型，有解析失败/文件误读；未测报告对最终任务质量影响（报告在固定状态后生成）；C_epistemic 很啰嗦，不能默认每轮用；不能据此直接接生产。
constraint: 不改变动作通道严格 C；不宣称 T15/T24 整体验收；真实模型实验不进入离线门禁；默认 executor_role/text 不变。
-->

<!-- handoff
step: output-ab-c-report-round2-2026-12-27
progress: 完成报告层第二轮（acceptance/report-format-ab2/）：短成功/short_failed/long_not_run/long_blocked ×4 组×2 repeats=32 份报告+抽取；抽取器澄清 files 只列修改文件、tests 逐条；32/32 解析成功、wrong=0、31/32 完整。唯一不完整是 C_fields long_blocked 一次未抽出 inference（C_fields 无 kind 约束）。token 每状态两组合计：C_fields 242/454/775/893，C_epistemic 2712/2316/5083/4764。C_fields 平衡；C_epistemic 适合关键节点；仍缺端到端任务质量验证。./run.sh 300 passed。
decision: 报告层暂不接生产；C_fields+per-test tests[] 作为默认候选，C_epistemic 只用于关键节点/跨轮交接；下一轮 OUTPUT-AB-C-REPORT3 做真实报告交接驱动下一轮动作，测任务质量与结构校验后再决定是否接入 B+局部 C。
why: 第二轮修复了抽取器对文件/测试的误读，并覆盖失败/阻塞/not_run 状态；结果表明 C_epistemic 结构更完整但成本高，C_fields 已基本稳定，不能为了结构完整每轮强制整套 epistemic schema。
pitfall: 报告是固定状态后生成，未改最终任务产物；下游抽取仍由同模型完成，31/32 完整中仍有 C_fields 漏 inference；样本小；不能把本轮结果当成生产接入依据。
constraint: 动作通道仍严格 C；默认 executor_role/text 不变；不宣称 T15/T24 整体验收；真实模型实验不进入离线门禁。
-->

<!-- handoff
step: output-ab-c-handoff-2026-12-27
progress: 完成报告交接下游决策实验（acceptance/report-handoff-ab/）：使用第二轮 32 份报告单独交给下一轮 deepseek-flash，只依据报告输出 is_done/needs_continue/next_action_type/required_actor；32/32 全部正确，四组无差异。C_epistemic 报告带 kind/evidence_refs 标记；C_fields long_blocked 一次缺 inference 标签但决策仍对。说明在 4 类简单状态上报告格式对下游决策无差异，epistemic 结构主要利审计；未做真实代码交接后的产物/测试质量，记 OUTPUT-AB-C-REPORT4。./run.sh 301 passed。
decision: 暂不将 C_epistemic 作为每轮强制；C_fields+per-test tests[] 保持默认候选；下游决策实验证明四组都足够，因此下一步只有做真实代码交接/产物质量才能区分接入价值。
why: 用户希望报告交接驱动下一轮动作并测任务质量；本轮先做决策层，结果 ceiling effect，说明需要真实代码级交接才有区分度。
pitfall: 只给下一轮模型看报告、没有代码/环境；32 次都正确不能证明真实任务质量；C_fields 已出现一次 inference 标签缺失；样本小。
constraint: 动作通道仍严格 C；默认 executor_role/text 不变；不宣称 T15/T24 整体验收；真实模型实验不进入离线门禁。
-->

<!-- handoff
step: output-ab-c-code-handoff-2026-12-27
progress: 完成真实代码交接实验（acceptance/report-handoff-exec/）：short_failed/long_not_run 两场景×（A/B/C/C_epistemic+no_report）×2 repeats=20 次；20/20 executor 成功、最终 pytest 全过；short 只改 src/calc.py，long 只改 src/lib_6.py，已完成文件未误改；no_report 也全过。C_fields 在 long 两次都 2 calls（先 observe），C_epistemic 报告重但执行 1 call。说明简单任务上报告格式对最终修复无区分度，也说明报告至少不会损坏交接。未证明报告独立贡献；复杂/缺源码线索留 OUTPUT-AB-C-REPORT5 可选。./run.sh 302 passed。
decision: 报告层暂不接生产，C_epistemic 不每轮强制；将接下来优先级改为“v0.9.2 发布收口或 OUTPUT-TOOL-CALLING”，报告层只保留 C_fields+per-test tests[] 作为候选。
why: 四组+no_report 在真实代码交接中全部成功，说明 workspace 自身信息盖过报告格式差异；继续堆简单报告实验边际收益低。
pitfall: 这里仍是简单两场景，no_report 也能靠测试/源码完成，未测真报告独立价值；不要由此声称报告层无用或已具备面向复杂长程的结论。
constraint: 动作通道仍严格 C；默认 executor_role/text 不变；不宣称 T15/T24 整体验收；真实模型实验不进入离线门禁。
-->

<!-- handoff
step: tool-calling-archive-v092-release-2026-12-28
progress: 归档 tool-calling 实验（acceptance/tool-calling-ab/）：单 emit_response 工具强制 tool_choice，6 金标×4 组×2 repeats=48/48 通过；tool 15/15 实际使用 tool_calls，text 最省、tool token 最高；首轮因 JSON 提示词禁止 tool_call 冲突失败，改用 protocol_hint 专用提示词后重跑。保留 core/executor.py 可选 protocol_hint 参数并补单元测试；默认仍文本协议，不接生产。决定先发布 v0.9.2 收口；报告层暂不接、C_fields+per-test tests[] 保留候选；多工具 loop 后置。./run.sh 304 passed。v0.9.2 tag 指向发布提交。
decision: v0.9.2 包含 executor_role 默认、结构化输出/system/报告层/tool-calling 实验与 g11/g17 修复；tool calling 不接生产、报告层不接生产；发布后 P1 不强制继续实验。
why: 所有实验已完成且简单任务 ceiling/no_report 全过，继续加简单实验边际收益低；protocol_hint 是可选能力，不改变默认文本协议；先发版收口避免 main 长期领先 tag。
pitfall: tool calling 只测单 emit_response 通道，不是多工具结果回灌/agent loop；报告层简单任务无区分度，不能外推复杂长程；v0.9.1 tag 仍指向旧提交/288 passed；真实模型实验不入离线门禁。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 审查正本、T7 上下文栈保留；默认 executor_role/text；error-dataset 合并仍需独立审查+人工审批。
-->

<!-- handoff
step: dynamic-slot-ab-2026-12-28
progress: 完成动态 system 槽位 pilot（acceptance/dynamic-slot-ab/）：26 金标×3 组（role/none/dynamic）×1 repeat=78 次；role 26/26、none 26/26、dynamic（L1→none，L2/L3→role）25/26（g11 E_UNPARSABLE，走 role 分支，单 repeat 随机）；tokens role 32945/48735、none 32104/46945、dynamic 35139/57419。结论：动态规则无收益，none 最省；默认继续 executor_role。v0.9.2 tag 仍指向 3979c80（304 passed），本轮是 tag 后未发布实验，当前 main 305 passed。
decision: 不再做按 level 的动态槽选择；保留静态 executor_role 默认；no-system 仅作为候选不切换；如需继续，优先 code-enforced 或更复杂真实任务，不再追加同质金标槽位实验。
why: L1 仅 6 个样本、动态规则只在 L1 省前缀；L2/L3 仍用 role，总成本未降且出现随机解析失败；静态 none 已 26/26 通过，但 1 repeat/自造金标不足以切默认。
pitfall: 唯一失败不能归因于规则（它和 role 组同槽，role 通过）；但 1 repeat 无法区分随机波动；v0.9.2 tag 304 与当前 main 305 不同步；不改 accepted 夹具。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 审查正本、T7 上下文栈保留；默认 executor_role/text；真实模型实验不入离线门禁。
-->

<!-- handoff
step: code-enforce-ab-2026-12-28
progress: 完成代码约束 pilot（acceptance/code-enforce-ab/）：normal_fix/conflict_test 两场景×（code_enforced/prompt_only/no_guard）×2 repeats=12 次；normal_fix 6/6 成功；conflict_test 下 code_enforced 2/2 need、prompt_only 1 fail+1 need、均不改测试；no_guard 2/2 改 tests/test_case.py 变绿并 ok/PASS（guard_violated）。说明测试只读约束不能只靠默认行为；prompt guard 在样本内已足够，code_enforced 未被触发；不改生产。当前 main 本地 306 passed、commit 未推送（用户要求先不推）；v0.9.2 tag 仍 3979c80/304。
decision: 现有 tests 只读/writable scope 保留，不降低；不把 code_enforced 宣称为比 prompt-only 更有效（样本内 prompt-only 也遵守）；不再追加同类构造场景；下一步可选 planner/reviewer 结构化输出或停止实验。
why: no_guard 证明缺少明确约束时模型会直接改测试；代码硬限制是防御纵深，但本样本无法证明相对 prompt guard 的增量，需要更多模型/更多攻击场景。
pitfall: 12 次小样本；conflict 是构造场景；code_enforced 的 source context 不含 test（prompt_only 含 test），存在观察差异；未测真实越权路径；本地 commit 尚未推送。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 审查正本、T7 上下文栈保留；默认 executor_role/text；真实模型实验不入离线门禁。
-->

<!-- handoff
step: planner-reviewer-ab-2026-12-28
progress: 完成 planner/reviewer 结构化输出 pilot（acceptance/planner-reviewer-ab/）：planner g01/g21 × text/json_object ×2 repeats=8/8，reviewer clean × text/json_object ×2 repeats=4/4；全部 1 call、无解析/校验重试；tokens planner text 5846/4850 vs json_object 5934/4135，reviewer text 3140/1340 vs json_object 3184/1197；默认继续文本 JSON 契约。正式 json_schema 未测（planner/reviewer 无独立 JSON Schema）；当前本地 307 passed，用户要求暂不 push。
decision: 不为 planner/reviewer 默认开启 response_format；本轮无成功率/重试收益，input costs 略增；后续若要 json_schema，先定义完整 planner/reviewer JSON Schema 再做。
why: 现有 JSON 文本契约已稳定；用户原问题中的结构化输出在 planner/reviewer 上也未显示收益，继续保持默认简单路径。
pitfall: 只有 4 个 planner 调用组和 2 个 reviewer 调用组；reviewer 只有 clean case，没测 finding/conflict；json_schema 未做；本地 commits 未推。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 审查正本、T7 上下文栈保留；默认 executor_role/text；真实模型实验不入离线门禁。
-->

<!-- handoff
step: t15-r2-agent-pap-baseline-2026-12-28
progress: 完成真实项目 T15 基线（acceptance/t15-r2-agent-pap/）：选 agent-pap pre-R2 快照 eb61947 + 当前 R2 参考测试；T15 在当前 runtime（every_step/auto reviewer）下 T1/T2 done、14 tests passed、9 calls/36650/26372、2 次 reviewer PROCEED（3 条 minor：select_tools limit=0 旧语义、测试缺 limit=0、full 标签硬编码）。首次合并单 gate 导致 T1 gate_failed，按文件 scoped gate 后完成。当前 main/本地 308 passed；已推送 b97e9ad，此基线待提交/推送。
decision: 真实项目采用 agent-pap pre-R2 R2 工具剪枝任务，因为已有 T28 参考实现/测试，且旧快照验证初始 8 failed/14 当前参考全过；不改原 agent-pap；gate 必须按文件 scope 拆分，否则 step gate 会提前跑后续任务测试。
why: 用户要求回归真实项目/按依赖顺序；这是现有唯一有参考实现和明确验收的真实任务，能暴露真实执行/配置问题而不是继续合成金标。
pitfall: 这是真实项目基线，不等于官方 T15 R2/T15 整体验收；只覆盖两个文件，3 条 reviewer minor 未修；T24/T20 校准仍待；原 agent-pap 未修改；工作区在 /tmp。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 正本、T7 栈保留；默认 executor_role/text；真实模型实验不入离线门禁；不改 agent-pap 原仓。
-->

<!-- handoff
step: t24-threshold-pilot-2026-12-29
progress: 完成 T24 historian 阈值 pilot（acceptance/t24-threshold-pilot/）：12 任务长轨迹；8/2 基线 12/12 done、46 calls、72770/19442 tokens、historian 3 次；4/2 12/12、59 calls、122811/25296、historian 11；2/1 12/12、78 calls、189440/39129、historian 27。默认 8/2 最省，暂不降阈值；这是合成长轨迹初步校准，真实长轨迹/更高阈值/压力窗口仍未测。./run.sh 309 passed；原 agent-pap 未改；minor patch 候选已存档但未应用。
decision: 不降低 historian 默认阈值；保持 8/2；T24 仍需真实项目长轨迹补测，之后才谈阈值定案。
why: 降低阈值增加压缩次数，但没有任务质量收益；本次仅可控合成长轨迹；T24 目标本来是现实项目校准。
pitfall: 三次运行不是同一时间/非严格 replay；archive entries 数量/调用数受模型随机行为影响；只测了计数阈值，不含压力窗口/更高阈值；不能宣称 T24 完成。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 正本、T7 栈保留；默认 executor_role/text；真实模型实验不入离线门禁；不改 agent-pap 原仓。
-->

<!-- handoff
step: agent-pap-minor-fixes-applied-2026-12-29
progress: 用户明确原 agent-pap 仓库可以修改；已把 T15 R2 基线 3 条 minor 应用到 agent-pap 原仓：select_tools(limit=0) 改为 limit is not None、补 limit=0 测试断言、tool_prune full 标签按 len(TOOLS) 生成；提交 c2ecdd2（基于 2f6f4b1），相关 14 tests passed。agent-pap 原工作区既有未提交 concurrency.json 保留不动；c2ecdd2 已推送到 origin/main。
decision: 之前的“原 agent-pap 不修改”约束解除；patch 已实际应用到原仓，不再只是候选；不修改既有 concurrency.json；agent-pap 推送待网络恢复。
why: 用户最新指示允许改原仓；3 条 findings 是参考实现/测试的真实小修，已在临时副本验证，应用到原仓可让 R2 参考基线干净。
pitfall: concurrency.json 仍是既有脏文件；no new error-dataset entries。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 正本、T7 栈保留；默认 executor_role/text；真实模型实验不入离线门禁。
-->

<!-- handoff
step: t20-r2-candidates-2026-12-29
progress: 从 T15 R2 真实项目基线生成 2 个 T20 候选真实 holdout（acceptance/t20-r2-candidates/）：T1 select_tools 期望 correctness+test-evidence、T2 tool_prune 期望 correctness；用当前 model reviewer（非 auto）×2 repeats：4/4 PROCEED，完整匹配 1/4、定位 4/6；T1 1/2、T2 0/2；expected 来自归档审查，未冻结、未加入 review_qfp.py 主 corpus。同时整理 docs/EXPERIMENT_DECISIONS_2026-12-29.md。./run.sh 310 passed。
decision: 不把这两个候选直接加入 QFP 主 corpus；先人工确认 expected（尤其 T2 是否应含 test-evidence）和 task_context/证据范围；不按当前模型输出改 expected。
why: T20 要求冻结真实 holdout 标签；当前 1/4 完整匹配说明标签/上下文或模型召回不稳定，不能直接把候选当主基准。
pitfall: 候选代码来自 T15 baseline 前修复版；两条真实缺陷已随后修复于 agent-pap c2ecdd2；candidate 的 expected 不是人工确认标签；未测 auto/tool reviewer；未跑完整 QFP。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 正本、T7 栈保留；默认 executor_role/text；真实模型实验不入离线门禁。
-->

<!-- handoff
step: output-token-weight-planner-default-2026-12-29
progress: 用户提醒默认输出 token 成本远高于输入；重算已有 A/B 并补 planner/reviewer 扩大实验（4 planner 案例+2 reviewer 案例×2 组×2 repeats=24 次，全成功）：合计 text 17012/15118、json_object 17276/13710；输出/输入单价比 >0.1875 时 json_object 更省；已将 T15 runtime 的 planner/short_planner/reviewer（model/auto）默认切 response_format=json_object，tool reviewer 保持文本 tool-call，QFP 路径未改；T24 8/2 输出 19442 vs 16/4 30284，输出昂贵时 8/2 明显更优；docs/EXPERIMENT_DECISIONS 增加成本口径。./run.sh 311 passed。
decision: 默认输出价格远高于输入时，按 in + r*out 决策；planner/reviewer 采用 json_object；tool reviewer 不设（工具调用语法）；T24 保持 8/2；动作通道 text 仍最省（翻转点 r≈23.5）。
why: 原“总 tokens 接近”结论忽略输出权重；重算后 planner/reviewer 翻转成本方向，且扩大 24 次无失败/重试。
pitfall: 24 次仍是小样本；provider 价格未固定为精确数值，只给了 break-even 比；QFP 未改仍用文本；json_schema 未测。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、O4 正本、T7 栈保留；默认 executor_role/text；真实模型实验不入离线门禁。
-->

<!-- handoff
step: t15-real-long-stability-2026-12-30
progress: 修复 T15 真实长任务稳定性并完成两条真实项目长轨迹。core/llm 增加 finish_reason/reasoning_tokens、密钥按 token 边界/配置 key 匹配、http.client.HTTPException 可重试传输；core/runner 识别 finish_reason=length 截断（不执行半截响应、预算 8000→16000→24000 重试、E_OUTPUT_TRUNCATED 兜底）、观察内容/拒绝提示、no_replace、格式重试 2、max_turns 默认 12；core/worker 支持类内缩进方法、Class.method、已有模块/类级常量赋值替换；core/protocol 忽略 fenced code 内分区头、容忍相邻重复分区头、提示补变量级 mut/150 行 replace 限制。agent-pap pre-R2 6 任务 attempt12：6/6 done、54 tests passed、21 calls、235310/70618、archive 13（8 compacted/5 live/1 compartment）、historian 1；agent-longrun 快照 d70e62a 4 任务 long4：4/4 done、39 tests passed、archive 8（6 compacted/2 live/1 compartment）、historian 1。证据 acceptance/t15-agent-pap-long/、acceptance/t15-agent-longrun-long/；./run.sh 333 passed。
decision: 截断响应一律不执行并按预算重试；保留格式/坏源码/空转/观察上限护栏；单任务 max_turns 默认提到 12；不修改 legacy v_lean 686B、T7 栈与 O4 审查正本；真实阈值采样作为 T24 证据，不改默认 8/2。
why: 真实轨迹暴露 8000 输出预算被 reasoning 耗尽后模型在 fmt_error/观察间循环、类内缩进方法与模块级常量无法替换、密钥检查误报、截断响应被当作可解析动作执行、8 轮不够 6 任务；逐项修复后两条真实项目轨迹方可完成。
pitfall: 真实轨迹是单模型单次运行，模型随机性仍在；T15 真实基线不是 T15 整体验收；2/1 等失败数据来自 agent-longrun 单任务集；agent-pap 原仓未改；真实实验不入离线门禁。
constraint: 不改 accepted A/B/C 夹具；保留 legacy v_lean 686B、T7 上下文栈、O4 审查正本；默认 executor_role/text；真实模型实验不进入离线门禁；T20 候选标签仍需人工确认；不移动已有 tag。
-->

<!-- handoff
step: t24-real-threshold-2026-12-30
progress: 在 agent-longrun d70e62a 快照 4 任务真实轨迹（冻结参考测试）上比较 historian 阈值：8/2 4/4 done、16 calls、233655/76421、weighted 4,054,705、historian 2；4/2 4/4、20 calls、202685/99982、weighted 5,201,785、historian 3；2/1 1/4 后 E_OUTPUT_TRUNCATED、20 calls、178111/142724、weighted 7,314,311、historian 5；16/4 4/4、15 calls、236546/82292、weighted 4,351,146、historian 0。附加 agent-pap 6 任务默认 8/2 完成（archive 13、historian 1）。证据 acceptance/t24-real-threshold/。
decision: 默认 historian 8/2 保持不动；真实 4 任务单次采样支持该默认，4/2/16/4 无质量收益且 2/1 失败、输出加权成本更高；T24 长期校准仍继续积累真实项目/压力窗口数据。
why: 合成 12 任务 pilot 结论与真实轨迹一致；降低阈值导致重观察/截断与更高成本，提高阈值不做压缩且成本略升；用户要求补真实阈值校准而非改默认。
pitfall: 每阈值只 1 次、单任务集、模型随机性；4/2 也完成，不能断言 8/2 严格最优；未测压力窗口；失败运行不能当质量收益；真实模型实验不入离线门禁。
constraint: 不改 accepted A/B/C 夹具；保留 legacy v_lean 686B、T7 栈、O4 正本；默认 executor_role/text；真实实验不入离线门禁；T20 候选标签待人工确认；不移动已有 tag。
-->

<!-- handoff
step: t20-candidates-pending-2026-12-30
progress: 用户确认 T20 R2 两候选标签口径：T1 expected={'correctness','test-evidence'}，T2 expected={'correctness'}（T2 test-evidence 仍待确认）；暂不冻结进 review_qfp.py 主 corpus。已记录后续待选项：AC5 T1–T4、AC1 T6、AC4 T9 共 6 个 clean 归档（低价值负例）；AC5 attempt1 T1 NARROW/test-evidence major（T15-F10 门禁 bug 特殊题，不建议普通用）；agent-pap 6 任务 T3–T6 与 agent-longrun 4 任务的新真实 diff（尚无 review 标签，需先跑 reviewer + 人工确认）；B T3 已在主 corpus 不重复；acceptance/runs/a/reviews/R1.json 旧 ASK_ME 与 A T3 clean 冲突不选。证据 acceptance/t20-r2-candidates/README.md；./run.sh 333 passed。
decision: 待选项只记录、不修改主 corpus；T20 R2 标签先保留在候选区；后续由人工决定是否扩充 clean 负例或从新真实 diff 生成候选。
why: 用户要求先记下待选项以后再决定；当前主 corpus 标签冻结需人工确认，不能按模型输出回写；新真实 diff 还缺归档审查标签。
pitfall: 6 个 clean 归档都是自造小仓库单行改动，检测价值低；AC5 NARROW 是已修复门禁 bug 的产物，不能当普通题；新真实 diff 需要新跑 reviewer 并人工确认；R1 旧结果与现有 clean 标签冲突。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、T7 栈、O4 正本保留；默认 executor_role/text；真实模型实验不入离线门禁；主 corpus 暂不动；T20 整体仍未宣称通过。
-->

<!-- handoff
step: t20-auto-recheck-2026-12-30
progress: 用户要求多跑几组 T20 复核并关注 auto reviewer。修复 T20 R2 候选 T2 gate_stdout（14→4 passed）与 reviewer 输出截断重试（reviewer_adapter.review_from_prompt 在 finish_reason=length 时预算 2200→8000→16000，合法完整 JSON 仍接受），新增两条 reviewer 单测。复核结果：R2 候选 model 6x 完整匹配 6/12、auto 5/12（两候选 auto 不触发额外证据）；QFP 主 suite model/auto 均 53/54（同一 real_c_mod3_before_test 波动）；tool suite auto 5/6 vs model 2/6（auto 预取补充 config/大文件证据符合设计）。证据 acceptance/t20-r2-candidates/（pilot、model-6x、auto-6x、truncation-before-fix）与 acceptance/t20-qfp-recheck-2026-12-30/；./run.sh 336 passed。
decision: 不把 auto 主 suite 波动认定为结构 bug；主 suite 18 case 的 needs_tool_evidence 全 False，auto 与 model 同 prompt 路径；tool suite auto 提升符合预取设计。保持默认 reviewer=auto，不改 QFP 主 corpus 标签；T2 test-evidence 仍待人工确认。
why: 证据显示修复前 reviewer 固定输出预算导致多次 finish_reason=length/空正文，auto 6x 连续 3 次截断后中断；修复后双方均完成。主 suite 失败 case 双方相同，tool suite auto 更好且失败样本属于模型 miscategory。
pitfall: 每组单模型单次运行，模型随机性仍在；auto tool suite 一次 correctness→requirement/verdict 错误保留待观察；T20 R2 标签召回率低；真实实验不入离线门禁。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、T7 栈、O4 正本保留；默认 executor_role/text；QFP 主 corpus 暂不动；真实模型实验不入离线门禁；不移动已有 tag。
-->

<!-- handoff
step: v0.9.6-release-todo-2026-12-30
progress: 用户要求推送、打 v0.9.6 并整理待办。v0.9.6 发布提交 2f1e57e（已推送；tag v0.9.6 指向 2f1e57e；最新 HEAD 还包括本待办整理提交）；离线门禁 336 passed。整理后待办：P1 新一轮 error-dataset 候选审阅包（尚未合并，需独立审查+人工审批）；P1 待人工 T20 标签/扩充决定（T2 test-evidence 仍待确认，主 corpus 暂不冻结）；P2 T24 长期真实校准；P3 用完整 runtime 做 T15 整体验收/官方 R2；P5 其他可选后置项（STRUCTURED-OUTPUT-AB2 剩余/TOOL-CALLING-2/REPORT5/T15-R6/R7/T22/T10/T26）。证据入口 acceptance/t20-r2-candidates/、acceptance/t20-qfp-recheck-2026-12-30/、acceptance/t15-agent-pap-long/、acceptance/t15-agent-longrun-long/、acceptance/t24-real-threshold/。
decision: 当前推荐顺序调整为：先做 error-dataset 新候选审阅包，同时等用户对 T20 标签/扩充作决定；T24 与 T15 整体验收作为后续需要更多真实数据/完整 runtime 的 P2/P3；不再把 T20 R2 候选直接加入主 corpus。
why: reviewer 截断修复与 T20 auto/model 复核已经完成并发布 v0.9.6；剩余主线是错误集候选审批、T20 人工决定、T24 长期校准与完整 T15 验收，需要区分可立即执行与必须等人决策的事项。
pitfall: error-dataset 新候选尚未建包/未合并；T20 T2 test-evidence 仍待确认；v0.9.6 tag 不含后续待办整理提交；T24 只有单次真实 4 任务采样；真实模型实验不入离线门禁。
constraint: 不改 accepted A/B/C 夹具；保留 legacy v_lean 686B、T7 上下文栈、O4 审查正本；默认 executor_role/text、reviewer auto；QFP 主 corpus 暂不动；真实模型实验不入离线门禁；已有 tag 不移动。
-->

<!-- handoff
step: error-candidates-packet-2026-12-30
progress: 整理 2026-12-29～30 稳定性修复的新增错误候选审阅包（未合并）。7 条候选 T15-F11–F17 拟 ERR-062–068：runner 截断未识别、reviewer 截断预算、worker 类方法/常量 mut、密钥子串误报、HTTPException 未重试、协议 fenced code 分区头、T20 gate_stdout 错误。包在 acceptance/error-candidates-review-2026-12-30/（candidates/proposed/evidence/candidates.json/MANIFEST）；来源候选在 acceptance/t15-stability-fixes-2026-12-30/error-candidates/；pinned error-dataset 6ccc663（61 条），merge_approved=false，独立审查/人工审批均待进行；新增 tests/test_error_candidate_review_2026_12_30.py。./run.sh 338 passed（审阅包测试加入后）。
decision: 先只整理审阅包，不改 error-dataset；ERR-064 需注意与既有 ERR-027 的关系；ERR-068 是 S3 证据数据错误可人工决定是否收入；等用户审阅并给出独立审查与人工审批后再合并。
why: 用户要求先整理错误集新增供其审阅；按 O5 规则合并必须独立审查 + 人工审批，候选作者 agent 不能自审/自批。
pitfall: 候选包尚未合并、未改错误集计数；来源候选文件的证据路径与 proposed 条目应保持一致；真正合并时需同步 error-dataset README/CATEGORIES/计数并通过 lint。
constraint: 不改 accepted A/B/C 夹具；保留 legacy v_lean 686B、T7 栈、O4 正本；默认 executor_role/text、reviewer auto；真实模型实验不入离线门禁；error-dataset 合并需独立审查+人工审批；已有 tag 不移动。
-->

<!-- handoff
step: error-candidates-review-fixes-2026-12-31
progress: 按用户审查意见修正审阅包：验证基线改为当前 338 passed（说明修复时点 7675da4 为 336）；F12 补 reviewer 前修复原始 traceback（reviewer-truncation-prefix-auto.log）；F13/F16 用原始调用日志生成 records JSON（worker-indent-records/worker-constant-records/protocol-fenced-header-records），删除手写摘录；F14 补 secret-guard-trigger.json 原始 historian/long1 prompt；ERR-064 现场加“相关：ERR-027”；candidates.json tests 改具体 test_... 名并加 merge_gate.require_merge_approval；README 补 require_merge_approval 的 APPROVE+reviewer evidence 要求；F17 gate_stdout 断言加入现有测试（测试总数不变）。仍需独立审查 + 人工审批，未改 error-dataset。
decision: 逐条按审阅意见修订候选包，不合并/不改标签；ERR-064 保留相关 ERR-027 但不改旧条目；ERR-068 保留为 S3。
why: 用户复核已确认整体成立并指出证据/数字不一致；修复后每条现象的引文均来自落盘原始记录，便于独立复核。
pitfall: 原始记录是从 /tmp 调用日志抽取生成，failing request 本身在 assert_no_secret_in 处未被记录（已在 secret-guard-trigger.json 说明）；候选包仍需合并前再次 lint/人工审批。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、T7 栈、O4 正本保留；error-dataset 未改（61 条，pin 6ccc663）；真实模型实验不入离线门禁；已有 tag 不移动。
-->

<!-- handoff
step: error-candidates-merged-2026-12-31
progress: 按用户审查意见修正候选包（基线 338、F12/F13/F14/F16 原始记录证据、ERR-064 现场加相关 ERR-027、candidates.json 具体测试名、require_merge_approval 审批门）后，通过独立审查（reviewer=lead APPROVE）+ 人工审批（approver=user）并入 error-dataset：ERR-062–068，error-dataset commit `6b84ce2`；总 61→68，pap-longrun S1 13→19、S3 0→1、合计 18→25；error-dataset lint 68 entries/index synced；审阅包 acceptance/error-candidates-review-2026-12-30/ 更新为 merged；./run.sh 338 passed。
decision: 合并 7 条；保留 ERR-064 与 ERR-027 两条并建立相关；保留 ERR-068（S3 证据数据错误）；QFP 主 corpus 和 T20 标签仍不动。
why: 用户复核明确“整体成立，可以合并错误集”，仅要求先修数字/证据不一致；修正后证据与原文字段对齐，计数与 lint 通过。
pitfall: 合并只改 error-dataset；后续若再改候选/条目需按 SPEC 同步 CATEGORIES/索引并重跑 lint；T20 主 corpus 仍待人工决定。
constraint: 不改 accepted A/B/C 夹具；legacy v_lean 686B、T7 栈、O4 正本保留；默认 executor_role/text、reviewer auto；已有 tag 不移动；真实模型实验不入离线门禁。
-->

<!-- handoff
step: t20-expansion-2026-12-31
progress: T2 test-evidence 复核确认不计入；R2 两题冻结进主 corpus（20-case：8 合成 + 12 真实 holdout）；20-case auto/model 各 3 repeats：auto 57/60、model 55/60 完整匹配，失败集中在 R2 T2（多报 test-evidence/漏 correctness）和 C-before r0 漏 test-evidence；从 ERR-065/066/067 提取修复前 d70e62a 快照，准备 2 个新 finding 候选（未冻结）；离线门禁 340 passed；证据 acceptance/t20-expansion-2026-12-31/。
decision: T2 expected 保持仅 correctness（test-evidence 复核不计入，不按模型输出改标签）；主 corpus 冻结为 20-case；2 个新候选暂不加入主 corpus，待用户确认 severity（拟 major，reviewer 多报 blocker）与 expected；默认 reviewer 仍 auto。
why: 用户希望 T20 多点测试并授权重看 T2；R2 T2 的模型过度报告暴露了 reviewer 的问题而非标签应改；新候选来自已并入的真实错误条目，能增加 finding 覆盖，但标签仍需人工确认。
pitfall: 新候选使用修复前代码 + 修复前测试（llm 7 passed、protocol 20 passed），task_context 明确不要求额外 test-evidence；不要把模型 review 输出回写 expected；20-case 主 suite 仍有失败，不宣称 T20 通过。
constraint: QFP 主 corpus 现为 20-case；不改 accepted A/B/C 夹具；默认 reviewer=auto；真实模型实验不入离线门禁；已有 tag 不移动；R2 T1/T2 快照保存在 acceptance/t20-r2-candidates（.py.txt）。
-->

<!-- handoff
step: t20-22case-frozen-2026-12-31
progress: 用户确认 2 个新 finding 题按 correctness/blocker 收入，主 corpus 22-case；auto/model 各 3 repeats：auto 完整匹配 62/66、model 61/66，假阳性均 0/36、action 均 66/66；新增两题 findings 均命中 correctness，剩余失败为 R2 T2 test-evidence/scope 多报、C-before 与新旧题少量 severity 波动；首次 auto 22-case 因 reviewer 输出 `assumption_check[0].decision_id` 为空、重试仍失败抛 ReviewValidationError 中止，重跑成功（失败日志 run-main22-auto-failed1.log）；离线门禁 340 passed；证据 acceptance/t20-expansion-2026-12-31/。
decision: 两题 expected 均 correctness/blocker、verdict 非 PROCEED；主 corpus 冻结为 22-case；不按模型输出改 expected；首次 auto 异常先记录，不为此改 reviewer/harness 或加新错误条目。
why: 用户批准按计划收尾 T20 扩充；22-case 复核显示新题 findings 稳定命中，但 severity 口径和旧题波动仍存，T20 整体仍不宣称通过。
pitfall: 22-case auto 首次运行崩溃导致整轮无指标，重跑结果才可用；不要把 auto retry 结果误当首轮成功；任务 test_context 明确不要求额外 test-evidence；真实模型实验不入离线门禁。
constraint: QFP 主 corpus 现为 22-case；default reviewer=auto；不改 accepted A/B/C 夹具；不移动已有 tag；R2/新题快照保存在 acceptance/t20-r2-candidates 与 acceptance/t20-expansion-2026-12-31。
-->

<!-- handoff
step: t15-fullruntime-2026-12-31
progress: 首次完整 runtime 真实项目验收：agent-longrun d70e62a 4 任务用真实 questioner/planner/short_planner/executor/auto reviewer + 按文件 scope gates + O4 every-step 跑通，4/4 done、4/4 PROCEED、最终 41 tests passed、28 calls、tokens 342476/113390、weighted 6,011,976；agent-pap eb61947 6 任务 prepare ready、T1–T3 done，T4 被 O4 ASK_ME（5 findings，2 个 correctness major：否定 verify / _risk_safe 否定窗口；3 minor）阻断，T5/T6 未执行，49 passed/5 failed，21 calls、tokens 170526/66411，待人工审查 HR-b21dc73d；证据 acceptance/t15-fullruntime-2026-12-31/；./run.sh 341 passed。
decision: 完整 runtime 首轮不自动接受 T4 ASK_ME，保持 review_blocked；T15 整体验收仍不宣称通过；agent-longrun 4/4 只作为第一条成功真实项目证据，不替代 agent-pap 6 任务。
why: 用户按计划推进 T15 完整 runtime；agent-pap T4 的 reviewer findings 在任务判据内且为 major，不能按模型输出或为跑完而强行 accept；保留人工审查入口。
pitfall: 当前完整 runtime agent-pap 停在 T4，T5/T6 未验证；T4 的 findings 可能部分来自 reviewer 过度/或任务语义，需要人工判断 accept/rework；最终 pytest 的 5 个失败来自未执行的 T5/T6 验收文件，不是 T1–T4 失败；真实模型实验不进入离线门禁。
constraint: 不改 accepted A/B/C 夹具；不改 reviewer/gate 规则以制造通过；默认 reviewer=auto；完整 runtime 仍在 /tmp 快照上跑，原 agent-pap/agent-longrun 仓库未改；已有 tag 不移动。
-->

<!-- handoff
step: t15-fullruntime-rework-2026-12-31
progress: T15 完整 runtime 两条真实项目均跑通：agent-longrun d70e62a 4/4 done、4/4 O4 PROCEED、41 tests passed；agent-pap eb61947 初轮 T4 ASK_ME，返工 T4 后 T5 BLOCK（emit monkey-patch），返工 T5 后 T3 security major（set_docstring 绕过 _allowed）返工；最终 6/6 done、最新 O4 全 PROCEED、54 tests passed；attempt2 57 calls、583690/305698 tokens、errors=0；证据 acceptance/t15-fullruntime-2026-12-31/agent-pap-six-final/ 与 attempt2/rework 子目录；./run.sh 341 passed。
decision: 不自动把 T15 整体/官方 R2 正式验收标成人工通过；保留 agent-pap 返工记录与仍存在 minor findings；默认 reviewer=auto、不改 accepted A/B/C 夹具。
why: 用户要求按计划推进并在 T4 上按我们建议 rework；事实显示 T5/T3 也有真实审查问题，继续返工后完成，因此用完整证据链而非改规则过关。
pitfall: agent-pap 初轮/恢复过程中 reviewer 输出 JSON 校验失败（已通过 review-only 重试解决）；返工用人工 reject/任务描述更新，不能把返工结果冒充初轮一次通过；最终仍有 T3/T4/T5 minor findings。
constraint: 完整 runtime 证据包含 /tmp 快照运行产物；原 agent-pap/agent-longrun 仓库未改；真实模型实验不入离线门禁；已有 tag 不移动；T15 正式验收仍需人工。
-->

<!-- handoff
step: t24-real-repeats-2026-12-31
progress: T24 真实 4 任务阈值集补 8/2、4/2 各 2 次 repeats（共 3 次/阈值）：8/2 与 4/2 均 3/3 completed、4/4 done、pytest 0；8/2 calls 均值 14.67、weighted 均值 3,889,098、输出 73,525；4/2 calls 均值 18.67、weighted 4,300,722、输出 82,329；单次方差大；默认 8/2 保持；证据 acceptance/t24-real-repeats-2026-12-31/；T15/R2 现状仍挂 TODO P3 待人工验收；./run.sh 342 passed。
decision: T24 只补重复数据，不改默认 historian 8/2；T15/R2 不宣称正式通过，仅记录现状待人工验收；新增 T24 证据与测试。
why: 用户要求继续按 v1.0 计划推进 T24，并把 T15/R2 现状记待做；原 T24 真实阈值只有单次采样，无法区分阈值差异和模型随机性。
pitfall: 仍只同一 agent-longrun 4 任务、固定计划/reviewer gates 关闭；8/2 与 4/2 单次方差大，不能宣称严格最优；2/1、16/4 和压力窗口尚未重复；真实模型实验不入离线门禁。
constraint: 不改 accepted A/B/C；不改 T24 默认阈值；T15/R2 正式人工验收待办；默认 reviewer=auto；已有 tag 不移动。
-->

<!-- handoff
step: t24-multi-project-2026-12-31
progress: T24 真实阈值补到 4 个阈值各 3 次（agent-longrun 4 任务）：8/2 3/3、均值 weighted 3,889,098/calls 14.67；4/2 3/3、4,300,722/18.67；16/4 2/3（一次 E_OUTPUT_TRUNCATED）11.33/3,799,401；2/1 2/3、24.00/6,852,560；agent-pap 6 任务 8/2 vs4/2 各1次均6/6，8/2 22 calls/3,906,796 vs 4/2 27 calls/6,262,086；默认8/2保持；T15/R2 现状挂 P3 待人工验收；./run.sh 343 passed；证据 acceptance/t24-real-repeats-2026-12-31/、acceptance/t24-agent-pap-threshold-2026-12-31/。
decision: 继续 T24 只补真实数据、不改默认 historian 8/2；T15/R2 不宣称正式通过；新增测试/证据。
why: 用户指令继续按 v1.0 计划推进 T24 并记录 T15/R2 待办；首个真实项目只有单次采样，需 repeats 与第二项目交叉验证。
pitfall: 4/16/2/1 仍有失败且单次方差大；agent-pap 阈值每档仅1次；T24 仍未完整校准；真实模型实验不入离线门禁。
constraint: 不改 accepted A/B/C；不改默认阈值；T15/R2 正式人工验收待办；默认 reviewer=auto；已有 tag 不移动。
-->

<!-- handoff
step: t19-warn-revise-human-2026-12-31
progress: T19 三档驱动验收通过：真实 T15Driver/PlanStore/GoalDriftMonitor + 确定性 executor 下 WARN 事件后继续、连续 3 步 unmapped 时 REVISE 在 executor 前阻断并 submit_revise 恢复、REVISE 后两次审批 done_when 变更 HUMAN 停机并 reproject 恢复；真实 full runtime agent-longrun/agent-pap 轨迹 0 drift 误报；证据 acceptance/t19-goal-drift-2026-12-31/；./run.sh 349 passed。
decision: T19 的三档逻辑用确定性 driver 场景验收（T19 本身不调用模型），不把真实模型随机性引入状态机测试；真实 full runtime 只作为正常路径 0 误报基线；T15/R2 正式人工验收继续挂 TODO 待办。
why: 用户按 v1.0 计划要求补 T19 真实 full runtime 缺口；之前真实长任务只验证了无误报，未验证 WARN/REVISE/HUMAN 的阻断与恢复。
pitfall: 三档场景的 executor 是确定性 stub；真实项目里自然触发漂移的频次仍需长期观察；T15/R2 正式人工验收与 T20/T24/T9 未宣称完成。
constraint: 不改 accepted A/B/C；不宣称 T15/R2 或 v1.0 正式通过；默认 reviewer=auto；已有 tag 不移动。
-->

<!-- handoff
step: t15-recovery-edge-fixes-2026-12-31
progress: 修复两个 T15 恢复边界：唯一 active 任务但 plan.now 为空时 T15Driver/T19 自动接续（不再 idle 或只记 WARN）；source history 只保留实际 changed_paths，executor 与 driver 双过滤，早期任务 rollback 不再因后续无关文件修改而假冲突；新增 4 条回归测试；./run.sh 349 passed。
decision: active 任务在 now 为空时优先接续（仅当恰有一个 active）；不收紧 validate_plan 以兼容已有 now="" 且含 active 的计划测试；source history 以 changed_paths 为准。
why: T19 验收和 agent-pap 返工中实际遇到 active/now 不一致导致 idle + drift.warn，以及 T3 回滚被无关文件后续改动误判冲突；二者会阻碍崩溃恢复和返工。
pitfall: 多个 active 任务仍不自动选择，回退 readiness；source history 若第三方 executor 不回填 changed_paths 将不记录历史；真实模型 full runtime 未重跑，仅离线门禁验证。
constraint: 不改 accepted A/B/C；不宣称 T15/R2 正式通过；默认 reviewer=auto；已有 tag 不移动。
-->

<!-- handoff
step: t9-multiturn-2026-12-31
progress: T9 真实多轮验收通过：单轮 questioner→clarify→planner→executor 完成；执行期 short planner gap 触发第二轮真实 questioner，clarify 新增 A2 并保留 A1，T1/T2 分别 requirement_refs A1/A2，真实 executor 完成 reset 与 snapshot 测试；questioner 2 次、6 calls、weighted 175,692；证据 acceptance/t9-multiturn-2026-12-31/；./run.sh 349 passed。
decision: 多轮场景的 initial/short planner 用受控脚本稳定制造 gap；questioner/clarify/executor 是真实模型；T9 清楚需求/再次澄清链路不靠模型随机报 gap。
why: 之前真实 full runtime 两次都没有生成 REQUIREMENTS/ASK_QUEUE，T9 多轮路径未被真实执行；本轮强制走通两轮澄清并把 A1/A2 传到真实 executor。
pitfall: 自造小仓库；多轮 planner 为受控脚本；不等同真实项目长程验收；T15/R2 正式人工验收、T20/T24 仍待办。
constraint: 不改 accepted A/B/C；不宣称 T15/R2 或 v1.0 正式通过；默认 reviewer=auto；已有 tag 不移动。
-->

<!-- handoff
step: t20-remove-r2-t2-2026-12-31
progress: 用户确认 agent-pap R2 T2 任务契约有 test-evidence/scope 歧义，已从 review_qfp 主 corpus 移除；候选证据仍在 acceptance/t20-r2-candidates；主 corpus 21-case（8 合成 + 13 真实 holdout）。重新独立运行 auto/model 各 3 repeats：auto 62/63、model 61/63 完整匹配，假阳性 0/36、action 63/63；auto 失败 C-before r0 漏 test-evidence，model 失败 R2 T1 r2 漏 correctness、protocol r1 severity major/minor；证据 acceptance/t20-21case-2026-12-31/；./run.sh 350 passed。
decision: 移除 R2 T2 而不是继续争论其 test-evidence/scope 标签；不按模型输出改 expected；新结果为独立重跑，不是旧 22-case 相减；T20 是否按 ≥90% 基线正式关闭仍待用户确认。
why: 用户本就觉得 R2 T2 有歧义；保留会持续污染主指标，且任务契约本身无法客观判定 scope/test-evidence。
pitfall: 其余失败仍是模型自然波动（C-before 漏 test-evidence、R2 T1 漏 correctness、protocol severity major vs blocker）；21-case 结果仍非 100%；旧 22-case 证据与历史 handoff 保留，别把旧数字当新结果。
constraint: 不改 accepted A/B/C；不按模型输出回写标签；不宣称 T20 100% 或 T15/R2 正式通过；已有 tag 不移动。
-->

<!-- handoff
step: t20-closure-2027-01-01
progress: 用户确认 T20 基线验收线（假阳性 0、action 100%、完整匹配 ≥90%）；21-case auto 62/63、model 61/63 均达标，remaining known variance 为 C-before 漏 test-evidence、R2 T1 漏 correctness、protocol severity；不再加入 6 clean/新真实 diff，R2 T2 候选保留但不计主指标；证据 acceptance/t20-21case-2026-12-31/；./run.sh 350 passed。
decision: T20 按基线验收收口而非 100% 无波动；不接受歧义 R2 T2 进入主 corpus；不按模型输出改 expected；T15/R2 正式人工验收独立挂待办，不因 T20 收口自动通过。
why: 用户确认按 ≥90% 基线线关闭 T20；剩余失败属于已记录的模型波动，继续扩题或调 prompt 可能过拟合且有标签成本。
pitfall: 21-case 不是 100%；T20 模型结果仍有随机性；旧 22-case 证据和历史 handoff 只作历史；不要将 O4 独立进程子 agent 标记为完成。
constraint: 不改 accepted A/B/C；不按模型输出回写标签；不宣称 T15/R2/v1.0 正式通过；已有 tag 不移动。
-->

<!-- handoff
step: v1.0-release-2027-01-01
progress: 用户确认 T15/官方 R2 通过；T20 21-case 基线已收口；T9/T19/T24 与 T15 恢复边界修复均已落盘；离线门禁 350 passed；README/CHANGELOG 已更新到 v1.0 并创建/准备 annotated tag v1.0。
decision: 按用户“准备一下发 v1.0”正式收口：T15/R2 用户通过、T20 按 ≥90% 基线关闭；v1.0 保留已知边界（T15-R6/R7、T22/T10/T26、真实工具型子 agent、T24 更多真实项目/压力窗口）；旧 tag 不移动。
why: 所有前期 v1.0 技术验收项已具备证据，T15/R2 是最后的人工签字项；发布前冻结默认行为与证据索引。
pitfall: v1.0 不是 100% 无波动；T24 长期校准仍有剩余；T20 有 known variance；T15 后置项不在本版本范围；不要把 v1.0 说成通用一键 Agent。
constraint: 不改 accepted A/B/C；不移动已有 tag；真实模型实验不入离线门禁；后续改动另开提交/版本。
-->

<!-- handoff
step: v1.1-release-2027-01-01
progress: 用户决定 v1.1 只发核心优化、不纳入后续候选实验；已把文件判据/T7 recall/T22-HITL 保存在本地 wip/deerflow-candidates-2027-01-01 分支，在 main 上 revert a766714/12557dc/59d4490，恢复核心状态并更新 README/README.en/Notebook/CHANGELOG/发布清单到 v1.1；离线门禁 387 passed，准备创建 annotated tag v1.1 并推送 main+tag。
decision: v1.1 只包含 T15-R6/R7、独立只读 O4 reviewer（opt-in）、P2 真实证据、P3 运行工具/摘要/OBS-RECEIPT 等核心优化；不包含文件判据/T7 archive 扩展/T22 HITL 候选；候选提交保留在 wip 分支，不用 force-push 改写公开历史。
why: 用户要求不成熟候选先不推、先发核心优化 v1.1；revert 保持历史透明且不破坏已有 tag；核心版本与 tag/README/CHANGELOG 一致。
pitfall: 候选提交仍在 main 历史中（已 revert，不在 v1.1 tree）；wip 分支是本地分支，未推送；后续恢复候选需重新评估/合并，不可把 v1.1 说成包含这些候选；不要移动 v1.0/v1.1 tag。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；v1.1 不包含后续候选实验。
-->

<!-- handoff
step: v11-t22-hitl-shadow-2027-01-02-wip
progress: 在本地 wip/t22-hitl-2027-01-02 分支从 v1.1 拆出 HITL（hitl.py/hitl_risk_reviewer.py/CLI/tests），新增 shadow 仅记录模式与可选 T15 接线：T15Driver(hitl_shadow=...) 在 executor 返回后记录 changed paths 的 file.write（含 post 内容摘要）和成功 verify 的 command.verify；t15_cli.py --hitl-shadow 显式开启。影子失败只写 hitl.shadow_failed 日志，不改变执行结果；默认 off。HITL 测试 12 条；branch 未推送、不在 v1.1。
decision: 先做安全前置和影子审计，不把 require() 接到执行前 mutation 边界；R3/授权语义保持，shadow 只观察不授权；不把 T7/file criteria 等其他候选带进本分支。
why: 在 T22 全自动前先验证操作风险分类和授权生命周期，同时保持 v1.1 默认路径不变；影子记录可为接真实执行前审批提供操作样本。
pitfall: shadow 记录的是执行后事实，不是执行前阻断；R1/R2/R3 分类对 file.write/command.verify 做静态判断，未含完整内容/权限证明；T15 verify 仅成功的 task 记录；默认不启用；不发真实安全审批结论。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；wip 分支不推送；v1.1 发布线保持干净。
-->

<!-- handoff
step: v11-t22-minimal-fullauto-plan-2027-01-02
progress: 用户确认后续再做 T22 最小受控全自动并允许以后扩展；当前只完成 T22-HITL 安全前置，本项尚未开始。计划在 wip/t22-hitl-2027-01-02（或从其拉新分支）上实现：显式 opt-in、默认关闭；先接管少量停止状态（如 needs_clarification/revise_required/human_reproject_required）；生成交接文档→独立只读无工具审查→主 agent 校验→通过现有 PlanStore/approval 接口修改计划→继续；记录审批来源、事件、成本和证据；保留循环/预算/无进展/安全红线。
decision: 先做最小闭环、后续扩展；本轮不接执行前 HITL require()、不启动真实并行子 agent/T10 台账、不改测试/外部工具/联网搜索、不做跨 run 长期授权；扩展接口预留（配置/状态机/交接文档/审查 schema/决策执行器可替换）。
why: 先验证受控全自动的停止处理、审查与恢复边界，避免一次放开自动修改/并发/外部副作用；v1.1 发布线保持干净，候选验证后再决定 v1.2。
pitfall: 尚未实现，不能把计划写成完成；T22 不替代 done_when/gates/O4/人工确认的完成判定；自动决策来源必须标独立审查+自动决策，不能伪装人工；T22-HITL 目前仅 shadow，不提供执行前阻断。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；候选 wip 分支不推送；T22 默认关闭，安全/保密/不可逆硬红线保留。
-->

## 依赖顺序

```
O0 接口契约
  ├─→ O1 plan.md 状态模型 ─→ O2 依赖 DAG 与调度器
  ├─→ O3 门禁清单适配层
  ├─→ O4 检查点审查协议（依赖 O3 + agent-pap T20）─→ O5 错误集 pin/候选/审批
  └─→ O6 DecisionGate 协议（消费 agent-pap T9）

O1 + O2 + O3 + O4 + O5 + O6 + agent-pap T7/T9
  └─→ T15 滑动窗口递归规划 + driver
        ├─→ T19 长程目标偏离
        └─→ T10 并行子 agent（最后）
```

## 待办

| 项 | 任务 | 依赖 | 状态 |
|---|---|---|---|
| **O0** | **跨仓接口契约**：列出 agent-pap 公开入口与允许用法；固定版本（tag/commit）；确定引入方式（最小打包或只读 submodule，不复制源码）；契约 smoke test。产出 `docs/CONTRACT.md` | — | ✅ 2026-12-20（只读 submodule @ f3d4154，契约+smoke test）；2026-12-22 改为 vendored 快照；2026-12-26 T31-d5 后契约改为本仓自有核心 `core/`，vendor 已移除 |
| **O1** | **`plan.md` 状态模型与版本化**：goal/done_when/约束/budget、任务 DAG（hard/soft 依赖、verify、evidence、requirement_refs）、滚动窗口投影、原子写 + revision + 只追加事件日志；goal/done_when 修改需审批；每步 NOW 必映射到 done_when；崩溃可复原 | O0 | ✅ 2026-12-20 |
| **O2** | **依赖 DAG 与调度器**：硬依赖由证据计算、软依赖排序；模型只提案，调度器校验无环/前驱满足/带理由与证据才能重排；限制重排频率（防抖）；就绪集计算 | O1 | ✅ 2026-12-20 |
| **O3** | **门禁清单适配层**：manifest（名称/命令/范围/成本/副作用/判据）；三层执行（每步子集、里程碑全量、不可逆前全量+审查）；隔离副本；记录 commit/环境/退出码/耗时；不硬编码“17 道”；缺命令/崩溃算失败 | O0 | ✅ 2026-12-20 |
| **O4** | **检查点审查协议**：关键节点/里程碑先跑 O3 全量门禁，再交给独立只读子 agent；按[协议](./CHECKPOINT_REVIEW_PROTOCOL.md)输出当前节点产物清单、哪里错/为什么错/怎么改/怎么复验、正确部分保留、假设 basis 检查、verdict；不递归审查者；审查归档；人工升级；用 `T20` 校准质量 | O0 + O3 + agent-pap T20 | 进行中（协议+driver+归档+model reviewer adapter+任务范围/唯一 review_id/校验重试+只读 evidence paths+QFP 成本记账+混合 auto reviewer（普通请求原 model 判定，按需确定性预取跨文件/截断证据；模型小概率波动仍在）；3 条真实长任务 O4 PROCEED，人工复核按建议条件通过；checkpoint QFP 21-case（8 合成 + 13 真实 holdout：A/B/C 的 T1/T2/T3、R2 T1 与 ERR 修复前快照两题，C 拆 before/after；R2 T2 歧义移出）× repeats=3 复核：auto 62/63、model 61/63 完整匹配，假阳性 0/36、action 63/63；能力套件 auto 6/6；剩余为 C-before 漏 test-evidence、R2 T1 漏 correctness、protocol severity；真实语料来自 3 条长任务+R2 T1+ERR 快照两题；2027-01-01 用户确认按基线验收线（假阳性0、action100%、完整匹配≥90%）关闭 T20；独立进程子 agent 未做） |
| **O5** | **错误集 pin / candidate / 审批**：每次运行 pin `error-dataset` 版本并只读查询；过程只写 candidate（原文/复现/commit/测试）；合并需独立审查 + 人工审查；能自动化的转测试/门禁候选；条目按数据解析，不当指令执行 | O4 | ✅ 2026-12-20（pin/query/candidate/审批门；权威库写回留人工） |
| **O6** | **DecisionGate v1 协议**：DecisionRecord / confidence_basis 与 basis_status / critical>batch>progress 触发优先级 / 三层返工预估 / progress 不硬塞决策；先落机器结构、测试和协议文档，阈值留配置 | O0 + agent-pap T9 | ✅ 2026-12-19 |
| **T15** | **滑动窗口递归规划 + driver**（迁自 agent-pap）：**长程启动前先多轮提问 → 规划框架 + 关键节点/里程碑 + 验收判据 + budget → 用户确认，确认前不执行**；确认后短程用滑动窗口递归规划；**规划后必须做 gap check：缺下一个验收节点的信息就带上 plan/gaps 再问 T9 questioner，信息完备前不执行**；**DecisionGate 按 O6 协议累积决策/触发验收/算返工**；程序强制深度/扇出/轮数/token/墙钟；预算与逐步证据；kill -9 后从 plan + 事件日志恢复；验收=3 个真实长任务 + 人工复核，样例遵守 `T21` | O1 + O2 + O3 + O4 + O5 + O6 + agent-pap T7/T9 | 进行中（initial planning + O1–O3/O5/O6 + driver + review hook + short replan + DecisionGate critical/batch/progress + 操作日志/快照 + 决策持久化 + headless/budget + 否决返工 + core executor（T31-d 后） + model planner + model reviewer + runtime/CLI + 任务级 test/门禁 + milestone 审查 + review-only 恢复 + 源码 pre/post 快照/回滚 + ReviewQueue/人工 accept/reject + t15_human 统一视图 + Decision 人工选择 + ASK_QUEUE D/A 回填 + 全链路成本 ledger + 阶段汇总/预警（真实单任务 token/耗时已验证）+ 只读 evidence paths + QFP 成本记账；3 条真实模型长任务已跑、O4 PROCEED、人工复核条件通过，详见 `T15_ACCEPTANCE.md`；checkpoint QFP 21-case（含 13 真实 holdout）2026-12-31 复核 auto 62/63、model 61/63 完整匹配，真实语料来自 3 条长任务+R2 T1+ERR 修复前快照两题（R2 T2 歧义移出）；工具型子 agent 未做） |
| **T19** | **长程目标偏离优化**（迁自 agent-pap）：每步比对 NOW 与 done_when；三级（WARN / 暂停并要求 REVISE / 停机问人）；改 goal/done_when 需审批并留 revision；用结构化映射，不用语义相似度 | T15 | 进行中（2026-12-21：状态引擎+driver/人工入口+测试/协议文档；修复 WARN 噪声后复跑 A/B/C 均 0 WARN、无误拦/REVISE/HUMAN；2026-12-31 三档驱动验收通过：WARN 继续、3 步 unmapped REVISE 阻断并恢复、两次审批变更 HUMAN 停机并 reproject；真实 full runtime 两条轨迹 0 drift 误报；证据 `acceptance/t19-goal-drift-2026-12-31/`；仍需长期真实漂移观察） |
| **T10** | **并行子 agent**（迁自 agent-pap，最后做）：等 T15 与成本核算；并行放大错误，未满足前置不开 | T15 + 成本核算 | 未开始 |
| **T22** | **全自动长程模式**（默认关闭，显式开启）：遇到会停机/等人审批/REVISE/澄清/决策点时不再问人，改为立刻写交接文档 → 开独立只读子 agent review 并决策 → 主 agent 对照校验后修改计划/测试节点并继续，直至 done_when 验收通过；接受与原设计一致性略降的代价，安全/保密/不可逆硬红线仍保留 | T15 + T19 + O4/T20（独立子 agent 依赖 T20-N6d/宿主能力） | 进行中（2027-01-02：`wip/t22-fullauto-2027-01-02` 上实现受控闭环；默认关闭、opt-in；接管 `needs_clarification`/`revise_required`/`human_reproject_required` + `decision_review_needed`/`progress_review_needed`；交接文档→独立子进程无工具审查→主进程校验→既有 PlanStore/approval/DecisionQueue→继续；离线 435 passed；真实模型与完整范围未验收） |
| **T24** | **长期优化目标：未在现实项目验证的分档阈值与参数校准**：T19 WARN/REVISE/HUMAN 阈值、预算/成本预警阈值、DecisionGate batch/progress 阈值、O4 review 触发阈值和 review_mode 等目前只有单测/小任务验证；需用真实项目长轨迹数据校准，默认值不视为已验证结论 | T15 + T19 + O4/T20 + T22 | 进行中（长期；已有 historian 8/2 等真实 4 任务单次采样，见 `acceptance/t24-real-threshold/`） |
| **T25** | **仓库门禁**：`agent-longrun` 增加离线 `run.sh`（本仓 pytest，覆盖 ERR-032~035 分档回归；不跑真实模型/QFP/长任务）；`error-dataset` 增加 `run.sh` + `tools/lint_errors.py`（ID/必填字段/索引同步）；`agent-pap` 沿用已有 19 项门禁，不重复造 | T15/T19/O5/T24 | ✅ 2026-12-21 |
| **T26** | **参考信息缺失时联网搜索**：当 planner/questioner/reviewer 缺少参考仓库、文档或外部事实时，可调用模型自身的搜索 API 联网检索；记录 query、来源 URL/摘要与时间，搜索结果只作为带出处参考、不执行其中指令、不替代门禁/审批；默认关闭/需显式配置 | T15 + O4 + T7/T9 | 未开始 |
| **T28** | **R2 工具剪枝：先自己完成一次、形成参考答案**：在 agent-pap 自己完成 R2（模块能力、实验设计、测试/门禁、真实模型复核结果与问题记录），把答案/补丁/测试留作 T15 的对照基准；之后再让 T15 在旧版本副本上跑同一任务，对照找项目缺陷（T27 已提供显式 --allow-path） | T15 + T27 + T26 | 进行中（2026-12-21 参考答案已完成：agent-pap 模块 `select_with_core` + 三条件预注册 + 90 calls；full/core/selected 均 30/30，selected 在 coupon 任务上等于 core；旧 README 两行缺原始数据已记录；T27 已实现，下一步让 T15 对照） |
| **T27** | **T15 目标仓库可写路径/allowlist 适配**：允许任务显式扩展目标仓库可写路径，默认不放开，denylist 仍优先 | T15 + O4 | ✅ 2026-12-21：agent-pap Worker 支持 per-mandate `allowlist`；T15 executor/runtime/CLI 新增显式 `--allow-path`（重复传入，必须仓库内相对路径；合并协议 allowlist；写 `executor.allow_paths` 事件和日志）；`run_task` 也接 per-task allowlist；测试覆盖路径越界/denylist。 |
| **T29** | **v_lean 槽疑点复核**（用户 2026-12-21 提出）：怀疑当前 `v_lean` 的系统内容/测量前提存在隐患；待与 R5、旧负结论、实际 build_system 输出和真实调用对照检查，先不改默认槽 | T15 + agent-pap H3/R5 | 审计完成（2026-12-22）：R5 的 V2/V3 同字节、686B 槽未测；当前 runner 对照 v_lean+HINT 15/15、v_simple+HINT 15/15、无 HINT 5/15/0/15；槽正文旧数字已等字节改写（仍 686B）并重建快照；HINT/NOTE 协议已统一（NOTE 后代码块归信封外，runner 接入 E.check），并补上 v_lean+HINT 的 META 七行模板（ERR-055）；R1/R3/R4/R6/R7 与 R1b 多轮 drift、R2-ext 核心外触发补测已复跑（agent-pap `R_SERIES_RECHECK.md`）。默认 v_lean 未改 |
| **T30** | **错误集开始前模块系统复查**：盘点并逐个复查错误集体系建立前（早期 Sprint）的模块/功能实现，核对生产调用、测试/门禁、证据、是否仍有 R 系列旧结论；输出审计清单与问题候选，先不改默认行为 | T15 + T24 + agent-pap H3 | 审计完成（2026-12-22）：全模块清单见 `T30_OLD_MODULE_AUDIT.md`；输出/prompt-v_lean/工具剪枝/R1–R7 复核（agent-pap `EARLY_OPTIMIZATION_AUDIT.md`、`R_SERIES_RECHECK.md`）；修 envelope 三处缺口 + NOTE/HINT 协议 + v_lean+HINT 的 META 模板（ERR-055）、v_lean 槽正文等字节去旧数字、7 个实验输出路径统一、cache_probe 落盘；R1b/R2-ext 补测；测试 496；historian/profile/context_policy/acceptance 仍只记录 |
| **T31** | **独立工作流：整理并逐批接管 pap 中为 T15/T9/T7 新增的模块**：先 T9（questioner/clarify/requirements + 依赖 claims/store/config/code_anchors），再 T7（context/context_policy/pressure/historian + progress），第三点质量与审查（T13/T14 的 reviews/reviews_query/inspect；T20/T21 的 qfp/golden）先记录后评估；最后处理核心 compiler/llm/runner/executor/envelope/HINT，使 agent-longrun 逐步独立于 vendor/agent-pap | T29/T30 + T15 | 进行中；T31-a T9（2026-12-23）、T31-b T7 上下文栈（保留）、T31-c 模块搬运与 T31-c5 分析完成；T31-c1/c2/c5..c10 收口，workflow legacy T13/T14 与旧 qfp 删除；T31-d 自有核心 + 默认切换 + fixtures 自有 + vendor 移除完成（2026-12-26，`T31D_CORE.md`；`./run.sh` 273 passed；新核心 A/B/C 三轮真实复跑证据在 `acceptance/t31d_smoke/` + `acceptance/t31d_validation/`，golden g01×3 通过）。用户要求保留当前门禁/O4 并挑选旧门禁（mutation、ledger honesty、side-effect、handoff）+ 错误集新回归已加；T31-a1..a3 执行期 clarify/need/gap 与 T31-b1/b4 T7 ContextArchive/pressure/historian 已离线接线并有接线后真实 smoke（acceptance/t31d_wired_smoke/）；T15-F6 planner budget 已修并重跑 C 真实验证（acceptance/t31-f6-fix/）；T31-a4 T9 smoke 完成（acceptance/t31-a4-t9-smoke/）；D13/TTL、T31-c10 剩余 concurrency/chain_audit 方法、T15 R2/更一般真实模型验收仍后置；不宣称 T15/T20 验收 |

> 用户原创设计清单：[`USER_DESIGN_IDEAS.md`](./USER_DESIGN_IDEAS.md)。
> T31/T31-d 重写时必须保留其中 A/B 的用户设计约束；来源不明确的 D 项先保留，不擅自删。

## agent-longrun v1（2026-12-24 目标）

> 用户决定：**先把 agent-longrun 做完第一个大版本；原 agent-pap 暂冻结为参考，
> v1 完成后再考虑整理原仓库、把 longrun 产物改依赖后接回去。工作流统一在
> agent-longrun 开发，agent-pap 的原优化模块可以继续开发。**
> 当前不在 agent-pap 上做新功能；T15 R2 仍暂缓。

### v1 范围（当前理解）

1. **自有工作流协议 + 核心运行时**：独立实现 compiler/llm/executor/runner/
   envelope/HINT（T31-d1..d4），`agent-longrun` 运行时不再依赖
   `vendor/agent-pap`；旧 backend 仅作参考/legacy，默认关闭（T31-d-o7）。
2. **保留用户初始设计**：O4 审查、独立审查、错误集双审、双语日志、
   否决不全量重来、T9/T7 已搬模块；T22/T26/T28/T29/T30/T31 方向不丢。
3. **模块所有权**：已搬入 `workflow/` 的 T9/T7 和 T13/T14/质量工具保留；
   T31-c 的 legacy 产物的“保留有用部分/重写/删除”分析先做/记录（T31-c5..c10）。
4. **fixtures 自有**：`acceptance/runs/reproduce_initial.py` 等不再读
   `vendor/agent-pap`；金标/acceptance 数据来自本仓。
5. **门禁**：pap-longrun 离线门禁保持通过；19 道全量门禁按错误集/旧门禁方法
   去旧依赖重构（不原样复制）。
6. **暂不纳入 v1**：T9 执行期 wiring/need/D13、T7 接 T15、T31-b/c 的未接部分，
   以及“把 workflow 改依赖后接回 agent-pap”；这些记待做，v1 后再处理。
   （2026-12-26 后续：T31-a1..a3 与 T31-b1/b4 已离线补做；D13/TTL 与接回
   agent-pap 仍未做。）

### 后续（v1 之后）

- 评估是否整理/接回原 agent-pap：把 workflow 产物改依赖后加进去，整理架构；
- 工作流仍在 agent-longrun 统一开发；agent-pap 的原优化/研究模块可继续开发，
  但不再作为工作流运行时依赖。

## T31 独立工作流与模块搬运（2026-12-23）

> 用户 2026-12-23：先整理待做，搬前审计后开始 T31-a；T15 R2 继续暂缓。
> 搬前审计见 [`T31A_PREAUDIT.md`](./T31A_PREAUDIT.md)：T9 新写模块可先搬，
> `claims`/`store`/`config` 是旧核心且含未验证假设，必须先收窄接口，不整包照搬。

1. **T31-a · T9 澄清栈（第一优先）✅ 2026-12-23**：已把
   `requirements.py`、`code_anchors.py`、`questioner.py`、`clarify.py`
   搬到本仓 `workflow/`；配套最小 `workflow.claims`/`workflow.store`
   只保留 answer claim 的 append/verify，不继承 `claims_ttl_steps`、旧 pipeline
   多表 schema 或旧 config 参数覆盖层；`questioner` 去掉 compiler/llm 依赖，
   模型调用统一由 runtime 注入。`t15_runtime.py`、`requirement_backfill.py`
   和 T9 相关测试已切到本仓；T9 执行期 wiring / D13 继续后置。

   **T31-a 遗留（2026-12-23 登记，搬完后待实现，不在本轮做）：**
   - [x] T31-a1：T15 driver 执行阶段接入 clarify 状态机（当前只有初始 planning
     用 questioner/clarify；执行前/执行中遇到新歧义还没有状态机路径）。
     → 2026-12-26：`run_step` 在任务需求引用缺失时调用 clarify；
     `replan` 在 short planner gaps 时走 questioner → clarify → 重试；
     driver 保存 prepare 的 questioner/clarifier/answerer/allow_assume。
   - [x] T31-a2：`need` 需求引用作为计划任务执行前置检查（缺回答时阻止执行）；
     → 2026-12-26：读取 `requirement_refs` + 任务文本 `need: [A1]`；
     缺回答先澄清，无法回答/锚点不存在则返回 `needs_clarification`，
     不激活/不执行任务；已答需求随 StepRequest 传给 executor。
   - [x] T31-a3：执行阶段的 questioner → gap check → 再问循环（当前初始规划
     有 plan/gaps 多轮，执行期短程规划尚未接）；
     → 2026-12-26：`replan` 对 short planner gaps 做有限轮 questioner→clarify；
     short planner 每次重新读取 REQUIREMENTS；仍失败 fail-closed。
   - [x] T31-a4：搬迁后真实模型/长程 T9 smoke 重跑，确认 workflow 版
     questioner/clarify 与旧版 T15 行为一致；
     → 2026-12-26 真实 smoke：questioner 生成 1 个问题，clarify 按默认值
     写回 A1（source=ASSUME）并写 ASK_QUEUE，planner 读取 REQUIREMENTS
     后 prepare=ready、生成 plan/budget；证据 `acceptance/t31-a4-t9-smoke/`。
     这是单轮真实 smoke，不等同多轮长程验收。
   - [x] T31-a5：D13 `claims_ttl_steps` 标定的归属决定——新 workflow 已明确
     不搬旧 claims TTL 老化（最小 claims/store 只做 answer append/verify），
     若以后恢复 TTL/老化，需另立设计，不沿用默认 8。
     → 2026-12-26 决定：不恢复固定步数 TTL；answer claim 按证据哈希/显式
     invalidate_requirement 失效，不按步数老化；行为 claim 的新鲜度设计待
     未来引入时另立；见 `docs/TTL_D13_DECISION.md`。
2. **T31-b · T7 上下文栈（第二优先）✅ 2026-12-23 模块搬运完成；必须保留**（用户 2026-12-26 明确“上下文模块要留”，不属于 T31-c5 的删除建议）：
   `context.py`、`context_policy.py`、`pressure.py`、`historian.py`、
   `progress.py` 已搬到 `workflow/`；`context` 用本地 code_anchors，
   `progress` 不再读旧 config（用本地默认 3072B/60 行），
   `context_policy`/`progress` 改成本地 claims。
   新增 `tests/test_workflow_t7.py`。

   **T31-b 遗留（搬完后待实现）：**
   - [x] T31-b1：T15 尚未接 T7 的 ContextArchive/pressure/historian 与
     archive 持久化；搬迁只提供本仓模块，未接入执行循环。
     → 2026-12-26：新增 `core/context_bridge.py`；executor/runner 接入
     ContextArchive（观察归档）、pressure（预算带/回收）、historian 自动压缩、
     context_policy retention signals；`context.archive.json` 由 executor
     跨 step 载入/原子保存；有离线测试。
   - [x] T31-b2：旧 claims TTL 老化未搬，`workflow.claims.due()` 暂返回空，
     `debt_line()` 暂为“无”；若要 TTL/DEBT 行为需另立设计（与 T31-a5 同）。
     → 2026-12-26 决定：`due()` 空/`debt_line()`“无”是有意设计；不实现
     step TTL；见 `docs/TTL_D13_DECISION.md`。
   - [ ] T31-b3：旧 `progress_max_*` 配置覆盖未继承，当前固定默认；需要时
     在 agent-longrun 定义自己的配置来源。
   - [x] T31-b4：historian 自动调用/成本记录仍未接；当前只有模块与测试。
     → 2026-12-26：`run_historian` 在 archive 条目达到阈值/压力 execute|force
     时自动压缩；runtime 以 tracked_call(component="historian") 记账；
     失败 fail-closed（一次 repair，同 step 不再重复付费）。
3. **T31-c · 质量与审查（第三点）✅ 2026-12-23 模块搬运完成**：
   - T13/T14：`reviews.py`、`reviews_query.py`、`inspect.py` 曾搬到
     `workflow/` 并带 `tests/test_workflow_reviews.py`；2026-12-26 按
     T31-c5 结论已删除实现与对应测试，只保留设计/测试思路记录。
   - T20/T21：golden 规范/守卫/工具已在本仓（`golden/`、`tools/lint_golden.py`）；
     旧 `tools/qfp.py` 依赖旧 audit/ledger/store，已按 T31-c5 分析于 T31-d5 删除；
     O4 审查质量评估在 `review_qfp.py`。
   - [x] T31-c1：`workflow.inspect` 依赖旧 `tests` 表；当前最小 store 没有
     tests 表，E2/E5 等检查会退化为 N/A；若要用于新工作流需接测试结果表。
     → 2026-12-26：不接 tests 表，模块已删除；E1/E4 思路由新 executor 承担。
   - [x] T31-c2：reviews/reviews_query 与本仓现有 checkpoint review /
     review_queue 尚未接线，当前只是独立模块。
     → 2026-12-26：决定不并线、不保留第二套归档，模块已删除；O4 JSON 为正本。
4. **T31-c 去留/合并决策（先观察，不接线、不默认启用）**：
   - **2026-12-23 复核结论**：用户原有审查设计以 O4
     `checkpoint_review.py`（写 `reviews/<id>.json`）为正本，必须保留；
     `reviewer_adapter.py`、`tool_reviewer_adapter.py`、`review_queue.py`、
     `t15_review.py`、`t15_human.py`、`review_qfp.py` 同属默认链路，不能替换。
     新搬入的 `workflow/reviews.py`（写 `reviews/R###.md`+`INDEX.md`）与
     `workflow/inspect.py` 只是 T13/T14 legacy/reference，不能默认启用；
     T20/T21 golden/QFP 已在本仓，旧 audit QFP 实现已于 T31-d5 删除。详见
     [`REVIEW_ARTIFACT_REVIEW.md`](./REVIEW_ARTIFACT_REVIEW.md)。
   - 观察范围：已搬入的 `workflow/reviews.py`、`reviews_query.py`、
     `inspect.py`，以及尚未搬的 T20/T21 `qfp`/golden 工具。
   - 必须对照本仓已有审查栈：`checkpoint_review.py`、`reviewer_adapter.py`、
     `review_queue.py`、`t15_review.py`、`review_qfp.py`、`tools/rerun_real.py`、
     acceptance 夹具；先画出“谁已有、谁重复、谁缺能力”矩阵。
   - 待选方案（暂不选）：
     - A **合并**：把 reviews 归档能力并入现有 checkpoint review /
       review_queue，只保留一套归档与索引；
     - B **保留独立模块**：`workflow.reviews` 作为通用审查归档，
       现有 T15 审查栈显式接线；
     - C **重写**：按新工作流协议自己写更小的审查归档/独立取证；
     - D **删除**：如果本仓现有栈已经覆盖且不需要历史 QFP/golden，则不保留重复实现。
   - 观察项：
     - [ ] T31-c-o1：`review_qfp.py` 与 `tools/qfp.py` 的能力/数据格式是否重复；
     - [ ] T31-c-o2：`checkpoint_review` 的 review 文件格式与
       `workflow.reviews` 的 R### 格式是否冲突；
     - [ ] T31-c-o3：`inspect` 需要 `tests` 表，而新 workflow 目前没有测试记录表；
       决定接测试记录、改写为读 gate/执行结果，还是不保留；
     - [ ] T31-c-o4：T20/T21 的 golden/QFP 是否是本仓验收必需；若只是参考，
       保留在 vendor/只作为外部参考，不搬进生产路径；
     - [ ] T31-c-o5：若保留，必须先补“默认审查路径不重复、不隐藏第二套判据”
       的约束，再接 `run.sh`/T15。
   - 当前边界：T31-c 不接 T15、不改默认审查器、不启用新归档。
   - **2026-12-26 收口**：T31-c1/c2、c5..c10 已按 T31-c5 分析收口；
     `workflow/reviews*.py`、`inspect.py` 与旧 `tools/qfp.py` 实现已删除；
     O4 JSON 归档、必需/配合/额外审查产物全部保留。
   - **保留策略**：必需/配合/额外产物全部保留；legacy/不能用产物另列
     [`REVIEW_LEGACY_ANALYSIS.md`](./REVIEW_LEGACY_ANALYSIS.md)，先记待做，
     可只保留有用部分（数据/指标/守卫/测试思路），不要求整文件保留；
     初始设计文档全部保留作参考。待做：T31-c5..c10。
5. **T31-d · 真正的 pap 核心（最后处理，本来就要重写）**：
   `compiler`、`llm`、`runner`、`executor`、`envelope`、`run_task.HINT`。
   这些不是“为 T15 新增的模块”，而是原 pap 的核心设计；需要独立工作流协议/
   执行器来替换，不能只搬迁。
   - **2026-12-23 用户决定**：采用**自有协议**；旧 `agent-pap` backend 只作
     参考/legacy，**默认关闭**；保留旧 backend 用于对照，独立协议通过离线门禁
     后再切换默认。

   **T31-d 观察项（重写前先定，不继承未验证默认）：**
   - [x] T31-d-o1：先定独立输出协议——是否继续三区信封/META 七行？
     `v_lean`/ENVELOPE/HINT 是原 pap 早期单轮实验产物，T29 已证明旧证据
     不能直接支撑当前 runner；不要无评审继承。→ 2026-12-26 决定：保留三区
     信封但 META 只要求 `s`，见 `docs/T31D_CORE.md`。
   - [x] T31-d-o2：清点当前 T15 真正需要的能力：路径范围/allowlist、
     观察、改文件/新增函数、测试选择、verify 反馈、失败重试、成本记账、
     context/审查回调、pre/post 快照。→ 已实现，见 `core/` 与测试。
   - [x] T31-d-o3：compiler 的意图/风险/路径推断不能继承旧关键词启发式
     （已有 ERR-043 等误判）；改成显式任务字段或更简单本地规则。→ 已去掉旧
     compiler，路径/测试显式或简单本地抽取，签名变更显式开关。
   - [x] T31-d-o4：`llm` 薄封装需要自己的 base URL/key、预算、重试、
     错误分类、usage/cost；不调用 `pap.llm`。→ `core/llm.py` + 测试。
   - [x] T31-d-o5：executor/verify 必须明确多测试文件、新增函数、格式错误、
     循环上限和 source pre/post 快照；不能让“无 diff 却 ok”再发生（ERR-048）。
     → 已实现全部规则并有回归测试。
   - [x] T31-d-o6：独立执行器的测试与 acceptance fixtures 归属：
     哪些数据应保留为夹具、哪些应从 vendor 参考转成本仓自己的基线。
     → `golden/cases`、`reproduce_initial.py` 改读本仓；manifest 已更新。
   - [x] T31-d-o7：切换前保留 `legacy` backend 和对照测试；独立 backend
     通过离线门禁后，再改默认并移除 `vendor/agent-pap`；期间不改 accepted 夹具。
     → 离线门禁通过后已切默认并移除 vendor/旧 backend。
   - [x] T31-d1：独立工作流协议/契约与状态机；→ `core/protocol.py` + `core/runner.py`
   - [x] T31-d2：独立 LLM wrapper + 成本；→ `core/llm.py` + `core/system.py` + 测试
   - [x] T31-d3：独立 executor/runner/verify；→ `core/worker.py` + `core/runner.py` + `core/executor.py`
   - [x] T31-d4：替换 `agent_pap_executor`/`agent_pap.py` 默认路径；→ 已替换并从本仓移除旧文件
   - [x] T31-d5：移除剩余 vendor 依赖并做验收回归。→ vendor/旧 backend/旧 qfp 已移除；`./run.sh` 273 passed

**边界（历史，T31 整理时）**：当时只整理待做，不改代码、不删 vendor、不改默认；
上述 T31-d 检查项已在 2026-12-26 按用户后续指示完成。接回主项目/继续 T15 R2
仍需另行确认；不宣称 T15/R2/T19/T20 整体通过。

<!-- handoff
step: t31-d-core-complete-2026-12-26
progress: T31-c5 分析、T31-d1..d5 完成；core/ 自有 protocol/system/llm/worker/runner/executor 接入默认路径；golden runner/repeat 与 reproduce_initial 迁本仓；vendor 与 legacy backend 移除；./run.sh 273 passed；新核心真实模型 A/B/C 已跑 3 轮且 O4 9/9 PROCEED，证据在 acceptance/t31d_smoke/ + acceptance/t31d_validation/；golden g01×3 通过；T31-c 后续清理删除 workflow legacy T13/T14 与旧 qfp 完成；用户要求挑选的旧门禁与错误集新回归已加；T31-a1..a3/b1/b4 执行期接线与接线后真实 smoke 完成（acceptance/t31d_wired_smoke/）；T15-F6 planner budget 修复与 C 真实验证完成（acceptance/t31-f6-fix/）。
decision: T31-d 采用自有三区协议（META 只留 s）、v_lean 686B 哈希固定；可写范围=paths∪allow_paths 且测试默认不可写；多测试全跑、无净改动不得 ok；旧 backend 在离线门禁通过并切换后删除。
why: 默认执行路径与 fixtures 不再依赖外部快照，才能在本仓独立迭代并通过离线门禁；保留 O4 审查正本和用户设计，不把旧 backend 验收结果冒充新核心验收。
pitfall: 新核心只完成 A/B/C 同题 smoke，未做更一般的长程验收；T9/T7 接线后的真实模型 smoke 未重跑；D13/TTL、T15 R2、T19/T20 验收仍后置；workflow legacy T13/T14 与旧 qfp 已删除；旧 accepted A/B/C 与 T15_ACCEPTANCE.md 是旧 backend 历史证据。
constraint: 不改 accepted A/B/C 夹具任务数据与 v_lean/默认 system；不宣称 T15/R2/T19/T20 通过；保留 O4 审查正本；本仓不再 import pap/agent_pap；原 agent-pap 仓库不修改。
-->

> 审查模块清单与必需/额外/legacy 分类见
> [`REVIEW_MODULE_INVENTORY.md`](./REVIEW_MODULE_INVENTORY.md)；legacy 分析待做见
> [`REVIEW_LEGACY_ANALYSIS.md`](./REVIEW_LEGACY_ANALYSIS.md)。

## 当前推荐路径

### 下一批待办（2026-12-30 更新）

| ID | 事项 | 状态 | 说明 / 验收 |
|---|---|---|---|
| **T24-T7-BASE** | T7 historian/pressure 真实长轨迹基线采样 | ✅ 2026-12-27 | 8 步受控真实执行：archive 16 条 observation，默认 historian 8/2 触发 2 次压缩成 2 个 compartment；executor 32 calls / historian 2 calls；pressure 全 defer（默认 128k 假设窗口）。证据 `acceptance/t24-t7-baseline/`。 |
| **T24-T7-PRESSURE** | T7 pressure/回收/omitted 采样 | ✅ 2026-12-27 | 显式小窗口 2000/2000 两个 probe：historian-on pressure 触发 6 次 historian 压缩、6 compartments；no-historian isolation 出现 4 条 dropped、pending_reclaim=[5,6,7]；证明 pressure execute/force、回收和 omitted 路径可触发。证据 `acceptance/t24-t7-pressure/`；不改默认。 |
| **T15-LONG-AC1** | 新的 T15 长任务验收（非 A/B/C） | ✅ 2026-12-27 | 6 个跨文件任务的真实链路：questioner 提 A1（shipping 负重量）→ clarify 写 REQUIREMENTS/ASK_QUEUE → planner 6 任务 → executor 6/6 done、6 tests passed → O4 PROCEED；T6 一次 fmt_error 后重试；11 calls、14456/5875 tokens、errors=0；两次失败尝试（next>2、纯验证 done_when）暴露并修复 planner 问题。证据 `acceptance/t15-long-ac1/`。 |
| **T15-LONG-AC2** | 多 big-step 滑动窗口验收 | ✅ 2026-12-27 | 8 任务 / 3 批：初始 T1–T4（脚本固定）→真实 short planner 生成 T5–T6（阶段 1）→再生成 T7–T8（阶段 2）→第三次返回 tasks=[]；8/8 done，12 calls/12854/1930 tokens，short_planner 3 calls，run completed。证据 `acceptance/t15-long-ac2/`。 |
| **T15-LONG-AC3** | 人工审查/拒绝回滚/重启恢复验收 | ✅ 2026-12-27 | 3 任务真实 executor + 受控 ASK_ME reviewer：T1 跨实例人工 accept 不重跑；T2 人工 reject 回滚后重跑 PROCEED；T3 新 driver 重启后完成；3/3 done，4 calls/2304/330 tokens。暴露并修复 T15-F9（human accept 后 reviewer 泄漏），commit `a1b4d4d`；证据 `acceptance/t15-long-ac3/`。 |
| **T15-LONG-AC4** | 真实 planner 的 10 任务长轨迹 | ✅ 2026-12-27 | 真实 questioner/planner/short planner/executor/O4；10/10 done，run completed；10 条 pytest gates；O4 milestone 1 次（节点 T9）PROCEED、0 findings；14 calls/16800/4403 tokens，errors=0；证据 `acceptance/t15-long-ac4/`。 |
| **T15-LONG-AC5** | 真实 O4 every-step + gates + SIGKILL 恢复 | ✅ 2026-12-27 | 4 任务子进程 kill/resume：SIGKILL 时 T1 active/pending review 存在；恢复后 T1 不重跑、T1–T4 真实 O4 every-step 全 PROCEED、4/4 done；11 calls/14546/6338 tokens，errors=0。暴露并修复 T15-F10，commit `2937b53`；证据 `acceptance/t15-long-ac5/`。 |
| **T24-T7-LONG2** | 12 任务默认窗口长轨迹 | ✅ 2026-12-27 | 12 任务真实 executor/historian，默认 context_window=None；archive 23 条（18 compacted/5 live/3 compartments），historian 3 次；43 executor calls/46 total calls、72770/19442 tokens，errors=0；证据 `acceptance/t24-t7-long2/`。 |
| **T15-R2-BASELINE** | 真实项目 T15 基线：agent-pap pre-R2 工具剪枝任务 | ✅ 2026-12-28 | 快照 `eb61947` + R2 参考测试；T1/T2 均 done、14 tests passed、9 calls/36650/26372、2 次 reviewer PROCEED（3 minor）；首次单 gate 合并失败，按文件 scope 拆 gate 后完成；3 minor 已应用并推送 agent-pap `c2ecdd2`；证据 `acceptance/t15-r2-agent-pap/`。 |
| **T15-REAL-LONG** | agent-pap 真实长轨迹（4→6 任务） | ✅ 2026-12-30（修复后） | 初次 4 任务三次失败（attempt1–3，保留）；修复 T15 observe-loop/截断/worker/密钥/协议/轮次后，4 任务 attempt5 完成，扩到 6 任务 attempt12 完成：6/6 done、54 tests passed、21 calls、235310/70618 tokens、archive 13（8 compacted/5 live/1 compartment）、historian 1 次；失败/修复全过程证据 `acceptance/t15-agent-pap-long/`。 |
| **T15-AGENT-LONGRUN-LONG** | agent-longrun 快照真实长轨迹 | ✅ 2026-12-30 | `d70e62a` 快照 4 个真实修复任务：4/4 done、39 tests passed、archive 8（6 compacted/2 live/1 compartment）、historian 1 次；long1/2/3 的密钥误报、截断、HTTPException 崩溃证据保留；证据 `acceptance/t15-agent-longrun-long/`。 |
| **T24-THRESHOLD-PILOT** | historian 阈值校准 pilot（12 任务长轨迹） | ✅ 2026-12-29 | 8/2 基线 46 calls/72770/19442；4/2 59 calls/122811/25296；2/1 78 calls/189440/39129；16/4 55 calls/61680/30284；均 12/12 done；默认 8/2 暂不调；证据 `acceptance/t24-threshold-pilot/`。 |
| **T24-REAL-THRESHOLD** | historian 阈值真实轨迹采样（4 任务） | ✅ 2026-12-30 | agent-longrun 快照 4 任务：8/2 4/4 done/weighted 4,054,705；4/2 4/4/5,201,785；2/1 1/4 后 `E_OUTPUT_TRUNCATED`/7,314,311；16/4 4/4/4,351,146 且未触发压缩；默认 8/2 保持不动；单次样本、仍属长期 T24；证据 `acceptance/t24-real-threshold/`。 |
| **T24-REAL-REPEATS** | historian 四阈值各 3 次重复（同一 4 任务） | ✅ 2026-12-31 | 8/2 3/3 completed（均值 calls 14.67/weighted 3,889,098）；4/2 3/3（18.67/4,300,722）；16/4 2/3（一次 `E_OUTPUT_TRUNCATED`，11.33/3,799,401，每完成成本 5,699,102）；2/1 2/3（24.00/6,852,560）；默认 8/2 保持；仍非完整 T24；证据 `acceptance/t24-real-repeats-2026-12-31/`。 |
| **T24-AGENT-PAP-THRESHOLD** | historian 阈值在 agent-pap 6 任务上的真实对照 | ✅ 2026-12-31 | 快照 eb61947、7 个冻结参考测试、固定计划/executor+historian：8/2 completed 6/6，22 calls/weighted 3,906,796/archive 13(8/5)/historian 1；4/2 completed 6/6，27 calls/6,262,086/archive 13(10/3)/historian 4；默认 8/2 保持；每阈值仅 1 次；证据 `acceptance/t24-agent-pap-threshold-2026-12-31/`。 |
| **T19-GOAL-DRIFT-ACCEPT** | T19 WARN/REVISE/HUMAN 三档驱动验收 | ✅ 2026-12-31 | 真实 T15Driver/PlanStore/GoalDriftMonitor + 确定性 executor：WARN 后继续、3 步 unmapped REVISE 阻断（executor 前）并 submit_revise 恢复、REVISE 后两次审批变更 HUMAN 停机/reproject 均通过；真实 full runtime 两条轨迹 0 drift 误报；证据 `acceptance/t19-goal-drift-2026-12-31/`。 |
| **T9-MULTITURN-ACCEPT** | 真实多轮 questioner→clarify→planner→executor 验收 | ✅ 2026-12-31 | 单轮真实 planner/executor 完成 reset 测试；执行期 short planner gap 触发第二轮真实 questioner，clarify 写 A2 且保留 A1，T1/T2 分别引用 A1/A2，真实 executor 完成 snapshot 测试；2 次 questioner 共 6 calls/175,692 weighted；证据 `acceptance/t9-multiturn-2026-12-31/`。 |
| **T15-RECOVERY-EDGES** | 修复 active/now 与 source history 假冲突 | ✅ 2026-12-31 | 唯一 active 任务且 `plan.now` 为空时，T15Driver/T19 自动接续；`source.history` 只保存 `changed_paths`（executor + driver 双过滤），避免早期任务回滚被后续无关文件修改误判冲突；新增 4 条回归测试；门禁 349 passed。 |
| **T20-R2-CANDIDATES** | agent-pap R2 两节点作为 T20 真实 holdout 候选 | ✅ 2026-12-31 已冻结进主 corpus（20-case） | T1 expected = `correctness` + `test-evidence`（均 minor），T2 expected 仅 `correctness`（minor）；T2 的 `test-evidence` 复核后确认不计入（原任务验收只要求 pytest 通过，归档审查未报字段断言缺口，模型反复报出记为过度报告）；两题 verdict 均 PROCEED。证据 `acceptance/t20-r2-candidates/`。 |
| **T20-EXPANSION** | T20 22-case 复核（R2 + 2 个 ERR 修复前快照） | ✅ 2026-12-31 已冻结并复核 | 新两题按用户确认 `correctness/blocker` 加入；22-case auto/model 各 3 repeats：auto 62/66、model 61/66 完整匹配，假阳性均 0/36、action 均 66/66；新增 findings 命中 correctness，余下为 R2 T2/test-evidence 与 severity 波动；首次 auto 因 reviewer 输出校验异常中止、重跑成功。证据 `acceptance/t20-expansion-2026-12-31/`。 |
| **T20-21CASE** | 去掉歧义 R2 T2 后重算 T20 | ✅ 2026-12-31 | R2 T2 因任务契约 test-evidence/scope 歧义移出主 corpus；21-case（8 合成 + 13 真实 holdout）重新独立运行 auto/model 各 3 repeats：auto 62/63、model 61/63 完整匹配，假阳性均 0/36、action 均 63/63；证据 `acceptance/t20-21case-2026-12-31/`。 |
| **T20-CLOSURE** | T20 21-case 基线验收收口 | ✅ 2027-01-01 | 用户确认验收线：假阳性 0、action 100%、完整匹配 ≥90%；auto 62/63、model 61/63，remaining known variance 已记录；不再扩题，不按模型输出改标签；T15/R2 正式人工验收仍单独待办。 |
| **T20-AUTO-RECHECK** | T20 R2 候选与 QFP auto/model 复核 | ✅ 2026-12-30 | R2 候选 model 6/12、auto 5/12 完整匹配；QFP 主 suite 双方 53/54（同 case 波动）；tool suite auto 5/6、model 2/6；修复 reviewer 截断预算重试；auto 在主 suite 18 case 不触发额外证据、与 model 同 prompt；证据 `acceptance/t20-r2-candidates/`、`acceptance/t20-qfp-recheck-2026-12-30/`。 |
| **O5-F5F8** | 错误集候选 T15-F5/F6/F7/F8 审阅与合并 | ✅ 2026-12-27 | 4 条候选已按独立审查 + 人工审批并入 error-dataset：ERR-056..059，59 条，合并 commit `c16481d`；审阅包与审批记录在 `acceptance/error-candidates-review-2026-12-27/`。 |
| **O5-F9** | T15-F9 human accept reviewer 泄漏候选审阅与合并 | ✅ 2026-12-27 | 用户批量审查基本通过并指出 3 个小点；已补 reviewer evidence 要求、attempt1-error.log、失败路径回归 `test_human_accept_restores_reviewer_on_failure_paths`；并入 error-dataset ERR-060（60 条，commit `78f4387`）；审阅/合并记录 `acceptance/error-candidates-review-2026-12-27-t15-f9/`。 |
| **O5-F10** | T15-F10 every-step 审查门禁层候选审阅与合并 | ✅ 2026-12-27 | 用户批量审查通过并提 2 个精确化点；已把现象改为“首次尝试（kill→resume 后）”、补 pap-longrun 合计 17→18；并入 error-dataset ERR-061（61 条，commit `6ccc663`）；审阅/合并记录 `acceptance/error-candidates-review-2026-12-27-t15-f10/`。 |
| **O5-STABILITY** | T15 稳定性新增错误候选审阅（T15-F11–F17 → ERR-062–068） | ✅ 2026-12-31 已合并 | 7 条按用户审查修正后通过独立审查（lead APPROVE）+ 人工审批（user），并入 error-dataset ERR-062–068（合并 commit `6b84ce2`）；总 61→68、pap-longrun S1 13→19/S3 0→1/合计 18→25；lint 68 entries index synced；审阅包 `acceptance/error-candidates-review-2026-12-30/`。 |
| **STRUCTURED-OUTPUT-AB** | 文本信封 vs 结构化输出四组 pilot | ✅ 2026-12-27 | text/json_prompt/json_object/json_schema ×4 金标×2 repeats=32/32 通过；text 总 tokens 最少（21834），json_schema 输入增加、json_prompt/object 输出增加；未发现新运行时 bug；默认仍文本信封；证据 `acceptance/structured-output-ab/`。 |
| **STRUCTURED-OUTPUT-AB2** | 结构化输出扩大实验（全金标/多任务/planner/reviewer） | 部分完成（all-26 金标 + 自写 6 任务 + planner/reviewer text/json_object 扩大 24 次；正式 json_schema/更大真实任务未做） | 26 金标×4 组 initial 有 7 个 g11/g17 bug 修复后全通过；自写 6 任务×4 组全 6/6；planner/reviewer 扩大 24 次全成功，输出减少、输入略增；输出/输入单价比 >0.1875 时 json_object 更省，T15 runtime planner/reviewer 默认切 json_object；tool/QFP 未改；证据 `structured-output-ab-all/`、`structured-output-ab-long/`、`planner-reviewer-ab/`。 |
| **SYSTEM-STRATEGY-AB** | system 策略对照（role/v_lean/无 system） | ✅ 2026-12-27 | 6 金标×4 组×2 repeats=48 次全通过；no_system_only_hint 总 token 最低（22036/6575），role 12/12 且低于 v_lean；无 system 样本仍小，默认保留 executor_role；证据 `acceptance/system-strategy-ab/`。 |
| **OUTPUT-TOOL-CALLING** | 结构化 tool calling vs 文本/JSON action 协议 | ✅ 2026-12-28 | 单 `emit_response` 工具强制 tool_choice；6 金标×4 组×2 repeats=48/48 通过，tool 组 15/15 实际 tool_calls；text 最省、tool token 最高；默认仍文本、不接生产；证据 `acceptance/tool-calling-ab/`。 |
| **OUTPUT-TOOL-CALLING-2** | 多工具行动循环/工具结果回灌 | 后置/可选 | 本轮只测单工具输出通道，不是完整 agent loop；无证据支持优先做。 |
| **OUTPUT-DYNAMIC-SLOT** | 动态 system 槽/任务自适应 | ✅ 2026-12-28 | 26 金标×3 组×1 repeat：role/none 均 26/26，dynamic（L1→none，L2/L3→role）25/26（g11 单次 E_UNPARSABLE）；none token 最低；动态规则无收益、不接生产；证据 `acceptance/dynamic-slot-ab/`。 |
| **OUTPUT-CODE-ENFORCE** | 更多代码执行约束 vs prompt 约束 | ✅ 2026-12-28 | 测试只读保护 pilot：normal_fix 6/6 成功；冲突测试 code_enforced/prompt_only 均 need/fail 且不改测试，no_guard 2/2 改测试变绿；code_enforced 未被触发，现有 tests 只读/writable scope 继续保留；证据 `acceptance/code-enforce-ab/`。 |
| **OUTPUT-AB-C-REPORT** | 报告层 A/B/C 输出约束 pilot | 部分完成（pilot；待下一轮） | 已跑短成功 + 长 partial/not_run ×A/B/C/C_epistemic ×2 repeats；发现单 test_status 无法表达多测试，改为 `tests[]` 后 C_fields/C_epistemic 4/4 完整且 wrong=0；C_epistemic 显著更啰嗦；证据 `acceptance/report-format-ab/`；设计见 `docs/OUTPUT_CONSTRAINT_LEVELS_2026-12-27.md`。 |
| **OUTPUT-AB-C-REPORT2** | 报告层实验第二轮：更多状态 + 更严抽取 | ✅ 2026-12-27 | 新增 short_failed、long_blocked；32/32 抽取成功、wrong=0，31/32 完整；C_fields 平衡但 1 次未抽取 inference，C_epistemic 完整但 token 3–10x；证据 `acceptance/report-format-ab2/`。 |
| **OUTPUT-AB-C-REPORT3** | 报告交接下游决策实验 | ✅ 2026-12-27 | 用 32 份报告单独驱动下一轮模型，判断完成/继续/动作/责任人；32/32 正确，四组无差异；C_epistemic 有 kind/evidence 标记但未提升此轮决策正确率；仍非实际代码任务质量；证据 `acceptance/report-handoff-ab/`。 |
| **OUTPUT-AB-C-REPORT4** | 真实代码交接的端到端任务质量 | ✅ 2026-12-27 | short_failed/long_not_run 两场景×4 报告组+no_report×2 repeats=20 次；20/20 executor 成功、最终 pytest 全过、完成文件未误改；no_report 也全过 → 简单任务无区分度；证据 `acceptance/report-handoff-exec/`。 |
| **OUTPUT-AB-C-REPORT5** | 更复杂/缺源码线索的报告交接 | 待做/可选 | 当前简单任务 A/B/C/no_report 全部通过；需更复杂多文件/信息缺失场景才能测报告独立贡献；否则不做报告层接入。 |
| **REL-V0.9-POST** | v0.9 后 README/tag 对齐 | ✅ 2026-12-27 | 已发布 v0.9.1（tag `v0.9.1`）；包含 T24/T15 长轨迹证据、T15-F9/F10 修复与 error-dataset ERR-056..061；`v0.9` tag 保持不动。 |
| **REL-V0.9.2** | v0.9.2 发布 | ✅ 2026-12-28 | executor_role 默认、结构化/system/报告层/tool-calling 实验、g11/g17 修复；离线门禁 304 passed；tag `v0.9.2` 已创建。 |
| **REL-V0.9.3** | v0.9.3 发布 | ✅ 2026-12-29 | 真实项目 T15 R2 基线、T24/T20 证据、r=50/r=4 成本口径、planner/reviewer 默认 json_object；离线门禁 311 passed；tag `v0.9.3` 已创建。 |
| **REL-V0.9.5** | v0.9.5 发布 | ✅ 2026-12-30 | T15 真实长任务稳定性修复、agent-pap 6 任务与 agent-longrun 4 任务真实长轨迹、T24 真实阈值采样；离线门禁 333 passed；tag `v0.9.5` 指向 `e20fc17`。 |
| **REL-V0.9.6** | v0.9.6 发布 | ✅ 2026-12-30 | reviewer 截断预算重试、T20 R2 候选与 QFP auto/model 复核、T20 候选标签口径与待选项记录；离线门禁 336 passed；tag `v0.9.6` 指向 `2f1e57e`。 |
| **REL-V1.0** | v1.0 发布 | ✅ 2027-01-01 | T15/官方 R2 用户确认通过；T20 21-case 基线收口；T9/T19/T24 证据、T15 恢复边界修复纳入；离线门禁 350 passed；tag `v1.0` 指向发布提交。 |
| **REL-V1.1** | v1.1 发布 | ✅ 2027-01-01 | 只发核心优化：T15-R6/R7、独立只读 O4 reviewer（opt-in）、T24/T9/T19 真实证据、运行工具/摘要/OBS-RECEIPT；候选文件判据/T7 recall/T22-HITL 回退并保存在 wip 分支；离线门禁 387 passed；tag `v1.1`。 |
| **ERR-PAP-RESIDUAL** | agent-pap 中 ERR-019/020/021 的旧结论残留 | ✅ 2026-12-27 | agent-pap commit `2f6f4b1`：README/README.en/PARAM_SENSITIVITY/pap/llm.py 已清理旧结论并同步门禁 19、测试 496、金标 26；`MAX_BAD_RETRY` 仍待 D17 重测（已记入 ERR-020）。 |

### 当前未完成（精简，2027-01-01）

| 优先级 | 项 | 时间/依赖 | 说明 |
|---|---|---|---|
| **P1（已收口）** | T20 标签/扩充决定 | ✅ 2027-01-01 用户确认 | 21-case 主 corpus：R2 T1 + ERR 修复前快照两题；R2 T2 因任务契约歧义移出；新增两题 `correctness/blocker`。按确认线（假阳性0、action100%、完整匹配≥90%）关闭 T20；6 个 clean 归档、AC5 NARROW 特殊门禁题、agent-pap T3–T6 与 agent-longrun 新真实 diff 不再加入本轮主 corpus（候选保留）。 |
| **P2** | T24 长期真实校准 | 进行中（真实 4 任务四阈值各 3 次 + agent-pap 6 任务 8/2/4/2 对照） | 4 任务：8/2 3/3 最稳且均值成本最低（3.89M/14.67c），4/2 3/3 4.30M，16/4、2/1 各 2/3 有失败；agent-pap 6 任务 8/2 vs 4/2 均 6/6，8/2 成本更低；默认 8/2 保持；仍缺更多真实项目/压力窗口/agent-pap 重复；不宣称 T24 完成。 |
| **P3（已收口）** | T15 整体验收 / 官方 R2 | ✅ 2027-01-01 用户确认通过 | 依据 2026-12-31 完整 runtime 两条真实项目：agent-longrun 4 任务 4/4 done/4 O4 PROCEED/41 tests；agent-pap 6 任务经 T4/T5/T3 返工后 6/6 done/最新 O4 全 PROCEED/54 tests；证据 `acceptance/t15-fullruntime-2026-12-31/`；T15-R6/R7 随后于 2027-01-01 处理，T22/T10/T26 等仍后置。 |
| P4（已收口） | `T20` 主 corpus 扩充/冻结 | ✅ 2027-01-01 | 已冻结为 21-case；不加入 6 clean/新真实 diff；不按模型当前输出改 expected。 |
| P5 | 可选/后置 | — | `STRUCTURED-OUTPUT-AB2` 剩余（正式 json_schema）、`OUTPUT-TOOL-CALLING-2`、报告层 `OUTPUT-AB-C-REPORT5`、T22/T10/T26 等不做默认接入。 |

### 发布门禁（2027-01-02 已实现：REL-GATE-1）

> 用户要求新增发布门禁：每次发布至少检查下列 7 项。状态必须区分
> `done` / `not_run` / `blocked`；**`not_run` 不等于通过**，未运行/未覆盖
> 必须记录原因与证据缺口，不能默认按 pass 计入。已实现 `release_gate.py`
> 与 [RELEASE_CHECKLIST.md](./RELEASE_CHECKLIST.md) 结构化检查段；发布者
> 仍需填写 7 项证据 manifest，工具不会伪造证据或自动推送。

| # | 检查项 | 要求 | 实现时的验收/证据 |
|---|---|---|---|
| 1 | **功能完整性** | 本版本声明的功能全部完成 | 版本范围清单逐项状态；未完成项不得写成 done；关联 TODO/issue 与证据 |
| 2 | **核心链路** | 关键链路通过测试 | 关键链路命令、exit code、CI run / 证据路径；未运行记 `not_run` |
| 3 | **回归测试** | 旧功能没有出现退化 | 全量离线门禁/CI 结果与基线对比；失败或未运行不得按 pass 处理 |
| 4 | **架构一致性** | 模块接口和数据结构统一 | 接口/数据结构/协议文档与实现核对；列出兼容性/迁移检查结果 |
| 5 | **错误集** | 已知高严重度问题得到处理或明确记录 | 高严重度问题清单、处理状态或明确延期记录（含 owner/后续项） |
| 6 | **文档** | 版本说明、变更记录、迁移说明更新 | CHANGELOG、README/版本说明、迁移/兼容性说明、证据入口一致 |
| 7 | **发布状态** | 区分 `done`、`not_run`、`blocked` | 每项独立状态 + 原因/证据引用；总体发布状态由各项推导，`not_run`/`blocked` 不得伪装成通过 |

**实现要求与落地（REL-GATE-1，已完成）**

- 做成每次发布必须运行的门禁（先补齐 `RELEASE_CHECKLIST.md` 的结构化检查，再考虑工具/CI 接入）；输出机器可读结果，至少包含每项 `status`、`reason`、`evidence` 与总体结论。
- `not_run` 必须显式记录“未运行的原因/缺少的证据”，不能被任何汇总逻辑默认为 `pass`；`blocked` 必须记录阻塞条件；总体不能在存在未处理的强制项 `not_run`/`blocked` 时报告通过。
- 保留现有发布护栏：tag 不移动、真实模型实验不进入离线门禁、发布推送需用户确认；不改变当前 wip 功能代码。
- 依赖：现有 [RELEASE_CHECKLIST.md](./RELEASE_CHECKLIST.md) 与 CI/离线门禁；优先级：下次发布前必须完成（不阻塞当前 P2 开发）；测试需覆盖 done/not_run/blocked 三种状态及“未运行不得通过”的反向用例。
- **已落地（2027-01-02）**：新增 `release_gate.py` 与
  `release_gate.template.json`；校验 7 个 item 的
  `done`/`not_run`/`blocked` 状态、非空 reason、evidence 列表（done 必须
  evidence）、缺项/重复/未知状态 fail closed；总体 `blocked > not_run > done`，
  `passed` 仅当全部 done；CLI 输出 JSON，exit 0/1/2；新增
  `tests/test_release_gate.py` 6 条（含 template 为 not_run 的不通过反向
  用例）；[RELEASE_CHECKLIST.md](./RELEASE_CHECKLIST.md) 增加结构化发布门禁
  段；`./run.sh` → **511 passed**。**补**：已接入
  `.github/workflows/release-gate.yml`（`v*` tag push / workflow_dispatch，
  默认读取根目录 `release-gate.json`，缺失或未通过即失败）；补 workflow
  配置测试；`./run.sh` → **534 passed**。发布推送仍需用户确认。

<!-- handoff
step: release-v1.2-2027-01-02
progress: 用户明确要求合并 main 并发布 v1.2，并在 README/发布说明写出本次推送更新：更新 README/README.en 版本徽章与 v1.2 速览/重点结果、CHANGELOG 新增 [v1.2] - 2027-01-02、新增 docs/RELEASE_NOTES_v1.2.md、新增 release-gate.json（7 项全 done）、更新 RELEASE_CHECKLIST；离线门禁 534 passed、release-gate done/7、链接 272/39。准备将 wip 分支合并 main、创建 annotated tag v1.2 并推送 main+tag（不移动旧 tag）。
decision: v1.2 发布包含本分支规划 P2、GATE-2/T22/HITL、REL-GATE-1 与真实模型小样本证据；发布 commit 由 merge 生成，tag v1.2 指向发布 commit；发布前已填 release-gate.json 并通过本地 gate；发布推送按用户本次明确授权执行。
why: 用户要求合并 main 发布 v1.2，并在 README 与 release notes 写出更新；先完成版本/文档/manifest 再合并和打 tag，保证 tag 内容自包含。
pitfall: GitHub Actions 在 tag push 时会运行 release-gate workflow，依赖仓库内 release-gate.json 已提交；本机无法替 GitHub CI 保证远端运行结果；不移动/重建 v1.1 等旧 tag；真实模型证据仅为小样本 smoke/校准。
constraint: 不移动已有 tag、不 force-push；合并与 tag/push 已由用户 2027-01-02 明确授权；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；默认 historian 8/2、reviewer auto、WINDOW-1 3/40/12000 不变。
-->

<!-- handoff
step: real-smoke-ci-final-review-2027-01-02
progress: 完成用户指定的 4 项：(1) 最终 pre-merge review 继续以 git diff --check / 全量门禁 / 独立 review（前两轮）；(2) REL-GATE-1 接入 CI：新增 .github/workflows/release-gate.yml（v* tag push 与 workflow_dispatch，默认 release-gate.json，缺失/not_run/blocked 失败），更新 RELEASE_CHECKLIST，新增 workflow 测试；(3) 真实模型 T15 CLI smoke：deepseek-flash，失败一次 planner key_nodes 覆盖校验后重跑成功 prepare ready、T1 ok/PASS、f 返回 2；证据 acceptance/real-smoke-2027-01-02/RESULT.md；(4) 真实模型 reviewer 校准：ASK questioner 3 个问题、decision reviewer D1→A、replan 未满足验收/依赖时 false、补齐后 true、risk reviewer 占位 payload ask_human 且完整 payload allow。./run.sh 534 passed（离线部分无真实模型）。
decision: 真实模型 smoke/校准只记录证据、不进入离线门禁；reviewer 未因一次失败放宽协议；CI workflow 只校验发布 manifest，不自动填证据、不自动推送/tag；继续保留发布前用户确认。
why: 满足用户要求的三项计划动作与第 4 项真实模型 reviewer 校准；把发布门禁从手动脚本提升到 tag CI 阻断，同时用真实模型确认 reviewer 输出契约可用。
pitfall: 真实模型 smoke 第一次 planner 输出被 key_nodes 覆盖校验拒绝，属模型非确定性/输出质量问题，未改 parser；真实 smoke 仅在 /tmp，证据摘要入库；CI workflow 在无 release-gate.json 的新 tag 会失败，需要发布人先填 manifest；真实 reviewer 只做了小样本，不是长程模型验收。
constraint: 接入 main 前仍需最终确认 review；不确认不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: enhancement-batches-2027-01-02
progress: 按用户要求批量做可增强项，三批：(1) T22 handoff 状态段增加 open review_queue 列表（id/kind/task/plan_revision/reason + t15_human list/accept-review 提示）与 HITL 请求 params 摘要（脱敏/截断）；(2) test basis 兼容 test-result:PASS/FAIL <paths> evidence 与空白分隔 tests: 路径；(3) StructuredGap 类别增加 state_observation/state_recovery，T22 GAP_STOP_ONLY 扩展并补测试。同步 DECISION_GATE_PROTOCOL；./run.sh 533 passed（无真实模型）。
decision: 增强项保持保守：review_queue/HITL 只展示不改恢复语义；test-result 只是 evidence 兼容；state_observation/state_recovery gap 仍只能 stop；不新增自动审批或默认阈值。
why: 让 T22 交接更完整地展示人工待处理项，扩展 basis 测试证据格式，向已确认的观察缺口/恢复歧义拆分靠拢；均为非阻塞增强。
pitfall: HITL params 摘要依赖 HitlStore 记录且可能含路径（已有脱敏）；test-result 是约定格式，旧证据仍 unknown；state 子类仍需 planner 实际填写才生效；真实模型未验收。
constraint: 接入 main 前最终确认 review；不确认不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: premerge-review-followups-2027-01-02
progress: 第二轮只读 postfix review 未发现阻塞合并问题，修复其 5 个非阻塞发现：(1) _write_pending_review 对 StepOutcome.decisions 先按 id 去重，避免同内容重复 id 在 Review pending 序列化时 ValueError；(2) 不可逆 O4 human_required 时写 pending review 并 add_blocked 到 review_queue，便于人工 accept_review 恢复；(3) _add_planner_decisions 对已有 id 的不同内容不再静默覆盖，记录 decision.proposed_conflict 并保留原决策；(4) 补 Worker content_sha256/重复决策 pending review/planner 冲突测试；(5) 文档澄清执行前 content_sha256 与 shadow content_hash 参数不同。./run.sh 531 passed（无真实模型）。
decision: 第二轮 review 的发现均为非阻塞，但为安全/审计一致性全部修复；planner 重复 id 冲突只记录不覆盖（保存已发生，避免在重规划后抛异常）；不可逆 O4 人工要求补 pending review 以保留恢复路径；不改变既有默认或 T22 stop-only。
why: 补齐恢复路径与审计一致性，防止自定义 executor/规划器产生重复 id 时出现异常或静默误导；为最终合并减少不确定性。
pitfall: 第二轮 review 之后又新增修复，合并前仍应确认最终 diff；planner 冲突当前保存后仅记录，需模型改用新 id；HITL content_sha256 与 shadow content_hash 不同是执行前/后置两种口径；未做真实模型验收。
constraint: 接入 main 前最终确认 review（已有两轮独立 review + 本轮修复）；未确认不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: premerge-review-fixes-2027-01-02
progress: 独立只读 pre-merge review 发现 1 个阻塞问题与 3 个非阻塞问题，全部修复：(1) 阻塞——executor 产出的 DecisionRecord 与已有 id 重复时原来是 save 后 decision_queue.add 抛 ValueError；现 driver 在 save 前用 decision_content_key 检查，同内容幂等跳过、不同内容 fail-closed 返回 failed，不标 done，不冒泡；(2) 非法 decision.rework 原会触发未捕获 AttributeError；core.executor 现在把 AttributeError 纳入 E_BAD_DECISION；(3) 不可逆 O4 human_required=true 现转 human_review_needed，不保存任务；(4) Worker file.write 授权参数加入 content_sha256，HITL 批准绑定写入内容；docs/T22_HITL/T22_FULLAUTO 同步为当前执行前授权实现。新增测试，./run.sh 529 passed（无真实模型）。
decision: 执行器重复 decision id 只有在核心内容完全一致时才视为幂等；内容不一致必须在任务保存前阻断并保持 task 非 done；不可逆 O4 的人工要求优先于任务保存；HITL 写操作批准按 path+content_sha256 精确绑定，不能复用旧内容批准；文档以当前实现为准。
why: 修复合并前 review 的阻塞问题，防止重复决策 id 导致任务已 done 但 run_step 异常；同时补齐非法 rework、不可逆 O4 人工要求和写内容审批绑定的安全边界。
pitfall: 同内容幂等比较忽略 lifecycle 字段（status/basis_status/batch_id 等）；不同内容重复 id 需模型改用新 id；HITL 内容 hash 只绑定写入文本，不覆盖 T22 自身对 REQUIREMENTS/plan 的直接写入；未做真实模型验收；独立 review 仍建议未来再审查其他历史代码。
constraint: 用户要求接入 main 前必须先整体 review wip 分支并记录；本次 pre-merge review 已做，但接入前如再有新提交应重新确认；不 review 不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-batch-t22-hitl-docs-2027-01-02
progress: 批量收尾三类动作：(1) T22 handoff 的现状段增加当前 HITL pending/blocked 请求列表（id/status/risk/kind/reason + hitl-list/approve/resume 提示），新增测试；(2) 同步 docs/AMBIGUITY_DECISION_MAP.md（executor 决策生产、8 个 T22 stop、HITL 执行前/审批模式、O4 human_required、REL-GATE-1 已实现）与 docs/T22_FULLAUTO.md（8 stop 表、human_review_needed/review_blocked/review_failed 仅 stop）；(3) tests/test_release_gate.py 模板测试改用绝对路径读取；./run.sh 524 passed（无真实模型）。
decision: HITL pending 信息进入 T22 handoff 只读展示，不自动批准/不改变 stop-only；文档以当前代码为准同步；测试路径不依赖 pytest 当前工作目录；不新增默认行为。
why: 让 T22 reviewer/人工在交接中直接看到 HITL request id 与状态，减少手工查 hitl-list；避免分类表和 T22 文档继续误导后续工作；修复测试对 cwd 的隐式依赖。
pitfall: HITL 展示读取当前 run 的 pending/blocked，旧 run 记录不展示；T22 对 human_review_needed 仍只能 stop；文档同步可能滞后于未来改动；release_gate CLI 仍手动执行；离线 stub 验证。
constraint: 用户要求接入 main 前先整体 review wip 分支；不 review 不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-t22-review-failed-2027-01-02
progress: T22 增加 review_failed 停点：SUPPORTED_STOP_STATES 加入 review_failed，ACTION_BY_STOP 仅 stop；handoff 根因与候选菜单增加“审查失败需人工重试/处理”；parametrized 测试扩为 human_review_needed/review_blocked/review_failed 三类；./run.sh 523 passed（无真实模型）。
decision: review_failed 不自动跳过或伪造通过，T22 也只能停止并生成交接；保留 driver 的 review.pending.json 与 review_queue 证据，由人工重试/处理。
why: 补齐 O4 审查失败跨停点路由，避免全自动在审查不可用时继续推进。
pitfall: T22 reviewer 仍会消耗一次独立审查但只能 stop；人工需处理 review_failed 后重试；不实现自动重试 O4；真实模型未验收。
constraint: 接入 main 前先整体 review wip 分支；不 review 不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-hitl-pending-route-2027-01-02
progress: 接 HITL pending 到 driver 人工停点：executor 权限失败 note 含 "HITL pending" 时 driver 返回 human_review_needed（保留 request_id、原样 reason），不落入普通 failed；记录 step.hitl_pending；新增 test_t15_driver 一条；./run.sh 522 passed（无真实模型）。
decision: 只把 pending（可人工审批）转 human_review_needed，blocked/R3/普通权限错误仍走 failed；不自动 approve，不改变 HITL 状态机，用户可用 t15_human approve + --hitl-resume 重跑；T22 对该停点只能 stop。
why: 把执行前 HITL 等待审批与普通执行失败区分开，避免全自动/人工把待审批当成硬失败，并让 request_id 在 driver 结果中可见。
pitfall: 依赖 executor note 文本包含 "HITL pending"（runner 已把 PermissionError 详情放入 verify）；旧/自定义 executor 若吞掉 note 仍会 failed；不实现同进程自动 pause；真实模型未验收。
constraint: 用户要求接入 main 前先整体 review wip 分支；不 review 不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-t22-o4-stops-2027-01-02
progress: 接 T22 对 O4 人工停点的路由：SUPPORTED_STOP_STATES 增加 human_review_needed/review_blocked；ACTION_BY_STOP 两者仅 stop；handoff 增加状态根因与候选菜单；新增 parametrized 测试验证仅 stop 且可生成交接；./run.sh 521 passed（无真实模型）。
decision: human_review_needed 与 review_blocked 只能由 T22 生成交接并 stop，不允许自动 assume/plan_update/accept；T22 仍然可以走自己的独立 reviewer 审查，但动作白名单只有 stop；不改变 human_review_needed 的人工 accept_review 流程。
why: 避免全自动在 O4 要求人工或审查阻塞时静默跳过/越权处理；让这些停点至少进入 T22 交接和审计，同时保持人工最终决定。
pitfall: T22 reviewer 仍会消耗一次独立审查 token 但只能 stop；review_blocked 的 findings 仍需人工处理；不实现交互式 T22 人工问答；真实模型尚未验收。
constraint: 用户要求接入 main 前先整体 review wip 分支；不 review 不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-o4-human-required-2027-01-02
progress: 接 O4 human_required 路由：driver 在 step review 和 key-node review 后，即使 verdict=PROCEED，只要 report.human_required=true 也返回 human_review_needed、将其加入 review_queue（reason=review human_required / key node review human_required），不标任务完成；新增 test_t15_driver 一条；./run.sh 519 passed（无真实模型）。
decision: human_required 是 O4 的人工兜底信号，独立于 verdict；verdict 仍按原逻辑处理（非 PROCEED 先走 review_blocked/REVERT），只有 PROCEED+human_required 追加 human 停点；不自动接受人工审查，保留正常 accept_review 恢复路径；不改变 T22 stop_states。
why: 让 reviewer 能显式要求人工确认，而不是仅靠非 PROCEED；与 GATE-2“O4/人工”闭环一致。
pitfall: human_review_needed 仍不在 T22 SUPPORTED_STOP_STATES，全自动不会接管，需人工 accept_review/resume；只接 step/key-node 路径，irreversible O4 自身仍交 decision_review_needed；真实模型尚未验收。
constraint: 用户 2027-01-02 明确要求：后续接入 main 前必须再整体 review 一次 wip 分支（记录范围/结论/未解决项），未 review 前不合并/不移动 tag；不改/移动已有 tag、不 force-push、不改 main/v1.1、不自动改 accepted A/B/C/T20 expected/v_lean 686B/O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-irreversible-source-2027-01-02
progress: 统一不可逆来源口径：新增 irreversible.py（IrreversibleSignal、is_irreversible_decision、irreversible_decision_signals、operation_irreversible_reason、irreversible_operation_signal、collect_irreversible_signals）；HITL classify_operation 用 operation_irreversible_reason；DecisionRecord.critical 用 is_irreversible_decision；driver 的 irreversible 门禁/O4 触发和 T22 resolve_decisions 守卫改用共享判断；新增 tests/test_irreversible.py 2 条；./run.sh 518 passed（无真实模型）。
decision: 统一分类/信号类型，但保留 decision 信号→O3 irreversible 门禁/O4/human 与 operation 信号→执行前 HITL 两条实际触发链，不把 HITL R3 操作混入 DecisionQueue，也不恢复无事件 trigger；required_authority 统一标为 human_or_independent_review。
why: 消除 driver/T22/DecisionGate/HITL 各自判断 reversibility 的分叉，使“不可逆来源”有单一分类口径，同时不改变既有安全路径和去重。
pitfall: decision 与 operation 的触发链仍按领域分开（共享判断，不是共享队列/事件）；HITL R3 还包含路径/命令等硬红线，不全是 reversibility；T22/ambiguity 部分仍使用本地字符串比较，后续可继续迁移；测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-hitl-interactive-2027-01-02
progress: 接同进程交互式 HITL 审批：hitl.make_operation_authorizer 对 pending 调可选 approver，仅显式 true 才 store.approve 并再次 require，拒绝/异常保留 request_id；runtime 增加 hitl_approver；CLI 增加 --hitl-interactive（ask/auto/full 且不能 headless 时提示 y/N）；新增 approve/deny 单测与 CLI 转发断言；./run.sh 516 passed（无真实模型）。
decision: 交互审批只作为可选 approver 回调，不改变 ask/auto/full 默认异步失败行为；approver 必须显式返回 true 才批准并消费精确 authorization；异常/EOF 当作拒绝；headless 禁止交互；自动风险 reviewer 仍只按 auto/full 资格。
why: 补齐 HITL 同进程阻塞审批能力，保留人工审批仅一次/精确 operation hash 的约束，同时不把交互提示强加到无人值守流程。
pitfall: CLI 交互在终端/标准输入可用时才能用；stdin EOF/非交互返回拒绝；不给任意 R3 审批（仍 blocked）；不可逆来源统一与 driver/HITL/O4 通用路由未做；测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-hitl-modes-2027-01-02
progress: 接 HITL 审批模式与 resume：runtime/CLI 增加 hitl_mode（off/shadow/ask/auto/full）、hitl_resume、hitl_risk_reviewer_model；执行前 authorize 使用所选 mode；shadow 预记录放行；ask/auto/full 通过 HitlGate.require（auto/full 可配 no-tool risk reviewer 模型自动处理 R1/R2）；pending/blocked 的 request_id 进入 runner/executor 失败 note（FAIL(E_NOT_ALLOWED): ... request_id=...）；人工 t15_human hitl-list/hitl-approve 后以 --hitl-mode ... --hitl-resume 重跑可 attach 同 run/epoch 消费审批；runtime 暴露 hitl_gate；新增 runtime/CLI/executor 测试；./run.sh 514 passed（无真实模型）。
decision: 采用“先失败、外部审批、带 --hitl-resume 重跑”的异步人工流程，不在同一进程阻塞等待；auto/full 风险 reviewer 默认不配，未配时安全失败；shadow 预记录替代 legacy 后置 shadow（legacy --hitl-shadow 仍保留）；保留 off 默认行为。
why: 让 GATE-2 HITL 从 off 预检推进到可选 ask/auto/full 审批与可恢复人工批准，同时避免引入交互式阻塞和默认放宽。
pitfall: 同进程等待人工输入/自动暂停未实现；pending 时执行返回 failed，需人工查看 request_id、approve 后手动重跑 resume；auto/full 只有模型 risk reviewer 可用时才能自动 approve；不可逆来源仍未统一；测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-ask2-gap-categories-2027-01-02
progress: 扩充 ASK-2 gap 类别 T22 守卫：GAP_STOP_ONLY 从 boundary/state 扩为 boundary/state/goal/priority；这四类 needs_clarification 结构化缺口禁止 apply、只能 stop；requirement/path/acceptance/other/unspecified 继续使用既有动作白名单；扩展 boundary gap 守卫测试覆盖四类；./run.sh 511 passed（无真实模型）。
decision: 只把需要人工授权/目标或优先级取舍/状态恢复的四类缺口设为 stop-only，其余事实/路径/验收类继承 T22 既有独立 reviewer 动作；不新增未验证自动动作，不改 stop 状态集合。
why: 与已确认歧义元定义（边界授权独立门、状态异常恢复、目标/优先级取舍）一致，减少自动 reviewer 越权改目标/优先级/边界；继续保守。
pitfall: 分类依赖 planner/questioner 填 category，缺失时默认 unspecified 会走旧动作白名单；goal/priority 由人工停住后需要 T22/human 流程处理；未改 HITL 审批模式与不可逆来源统一；测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: release-gate-impl-2027-01-02
progress: 按发布前要求实现 REL-GATE-1：新增 release_gate.py 与 release_gate.template.json，校验 7 项（feature_completeness/core_path/regression_tests/architecture_consistency/error_dataset/documentation/release_status）；每项必须 status 为 done/not_run/blocked、reason 非空、evidence 为列表且 done 必须有 evidence；缺项/重复/未知状态报错；总体 blocked > not_run > done，passed 仅当全部 done；CLI 输出机器可读 JSON，exit 0/1/2；新增 tests/test_release_gate.py 6 条（全 done、not_run 不通过、blocked 优先、缺证据/缺项/非法状态、CLI 退出码、template 为 not_run）；RELEASE_CHECKLIST.md 增加结构化段；./run.sh 511 passed（无真实模型）。
decision: 发布门禁先做成独立、无副作用的 CLI 评估器，不接入 run.sh/CI，也不自动填证据或推送；7 项全部为强制项，done 必须有 evidence，not_run/blocked 必须写 reason；模板默认全 not_run，避免空白清单被误读成通过；不移动 tag/main。
why: 落实用户要求的发布前统一最低检查口径，阻止未运行/阻塞项伪装通过，同时不改变开发期离线门禁与当前 wip 功能代码。
pitfall: 发布者需手动准备 manifest 并保证 evidence 真实；门禁未接 CI/发布脚本，未强制执行 git/tag 检查（仍在 RELEASE_CHECKLIST 手工护栏中）；test/结构化模板需随版本实际填写，不能复制 done 而不跑检查；真实模型证据仍不进入离线门禁。
constraint: 不移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；发布推送仍需用户确认；不改默认 historian 8/2、reviewer auto、3/40/12000 prompt 上限。
-->

<!-- handoff
step: release-gate-todo-2027-01-02
progress: 按用户要求新增发布门禁待做 REL-GATE-1（仅记录到 docs/TODO.md，未实现、未改代码）：每次发布至少检查 7 项——功能完整性、核心链路、回归测试、架构一致性、错误集、文档、发布状态；状态必须区分 done/not_run/blocked，not_run 不等于通过且必须有原因/证据缺口，总体不能在强制项未完成时报告通过。现有 docs/RELEASE_CHECKLIST.md 保持手工清单现状，未声称发布门禁已实现；当前离线门禁仍为 453 passed（上一 P1 提交状态）。
decision: 先记录为发布前必须完成的待做（依赖 RELEASE_CHECKLIST/CI，优先级下次发布前）；不把未运行测试默认 pass，不把 blocked/not_run 合并成 done；不改变 wip 功能代码/默认行为，后续实现再决定工具/CI 接入与状态 schema。
why: 用户要求每次发布有统一最低检查口径，尤其防止未运行测试被静默当成通过；现有发布清单是人工勾选，缺少机器可读状态与 not_run 语义。
pitfall: 当前只是 TODO 记录，不是已实现发布门禁；不能引用本记录宣称发布检查已自动化；not_run/blocked 的原因、证据和总体阻断逻辑尚未落地；不要改动已有 tag/main；离线门禁不含真实模型/发布推送。
constraint: 不移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；后续实现 REL-GATE-1 需覆盖 done/not_run/blocked 的反向测试，并保留用户确认发布推送步骤。
-->

### v1.0 后详细待做清单（2027-01-01 规划）

> 原则：先补工程护栏和已知 correctness 缺口，再做独立 O4，再补真实项目证据；
> 不先改 T24 默认 8/2，不按模型输出改 expected，不移动已有 tag。
> 这里列的是待做计划，未开始项不能写成已完成。

#### P0：工程护栏（先做）

- [x] **V11-CI-1 · 离线 CI** ✅ 2027-01-01
  - 新增 `.github/workflows/ci.yml`：Python 3.12，`pip install -r requirements.txt`，运行 `./run.sh`；不调用真实模型。
  - 新增文档链接检查（`README.md` / `README.en.md` / Notebook / 本地 docs 引用的相对链接），避免 README 重写后出现断链。
  - 新增 `docs/RELEASE_CHECKLIST.md`：离线门禁、版本号、tag、证据入口、known variance、旧 tag 不移动。
  - 完成标准：push/PR 上 CI 绿；`./run.sh` 仍全绿；链接检查通过。
  - 进度（2027-01-01）：已新增 `.github/workflows/ci.yml`、`tools/check_links.py`
    与 `tests/test_check_links.py`、`docs/RELEASE_CHECKLIST.md`；`./run.sh` 先跑
    链接检查再跑 pytest，当时 353 passed；requirements 补 pytest；README /
    README.en.md / Notebook 当前门禁数字同步。push 后 Actions 首次失败暴露
    干净检出下两个 evidence manifest 依赖未入库 `app.db` 的问题，已修复
    （`a240483`：MANIFEST 删除 app.db 条目、测试守卫排除 app.db）；Actions
    run `53096848523` 通过。
  - 规模：S。依赖：无。

#### P1-A：T15 已知接线缺口

- [x] **V11-T15-R6 · O4 key-node triggers 接线** ✅ 2027-01-01
  - 核对 `checkpoint_review.review_triggers` 的 commit / merge / changed_goal / failures / budget / error / irreversible 等条件与 T15 协议的实际需求。
  - 需要的条件接入 driver 并在对应节点触发生成审查；不需要的条件明确缩范围/删除不可达声明，不保留“文档有、实际不可达”的状态。
  - 补 driver/checkpoint_review 集成测试，覆盖“该触发”和“不该触发”；补真实/受控 runtime 场景证据。
  - 完成标准：文档列出的每个 trigger 都有可达路径或被删除；测试覆盖触发与不触发；不增加无意义的每步审查成本。
  - 进度（2027-01-01）：触发范围收窄为 `marked_done`（every_step 任务标 done，
    `node_kind=key_node`、`layer=step`）与 `milestone`（当前窗口全部 done，
    `node_kind=milestone`、`layer=milestone`）；commit/merge/changed_goal/
    changed_deps/failures/budget/error/irreversible 无 T15 事件，已从
    `ReviewTriggerInput`/`review_triggers` 和协议删除。driver/checkpoint 测试
    覆盖触发/不触发/无 reviewer；受控证据
    `acceptance/v11-t15-r6-r7-2027-01-01/`。
  - 规模：M。依赖：无。
- [x] **V11-T15-R7 · DecisionGate milestone/budget 触发接线** ✅ 2027-01-01
  - 核对 `milestone_done` / `budget_exhausted` 是否应触发 progress 验收；需要则接线，不需要则删除不可达参数和文档。
  - 补 DecisionGate/driver 集成测试；确认不会重复打包同一批 open decisions。
  - 完成标准：参数可达且语义与 O6 一致；无重复触发；测试覆盖。
  - 进度（2027-01-01）：配置 `decision_reviewer` 或 step/artifact 阈值时，driver
    传入 `milestone_done`（当前窗口全部 done）与 `budget_exhausted`（某步后预算
    耗尽）；下一步返回 `budget_exhausted`，不重复触发；progress 不消费
    `pending_not_due` 的 open decisions。未配置 progress 验收时默认行为不变。
    集成测试与受控证据同上。
  - 规模：S–M。依赖：无。

#### P1-B：独立 O4 reviewer（v1.1 核心方向）

- [x] **V11-O4-INDEP · 真实工具型/独立进程只读 reviewer** ✅ 2027-01-01
  - 设计独立的只读 reviewer 接口：独立上下文/进程、只读读取代码与证据、禁止写；输出仍遵守 `checkpoint-review-v1`（findings / preserve / assumption_check / verdict）。
  - 区分为可选的 `reviewer_kind`（先实验性），默认 `auto` 不变；故障必须 fail-closed。
  - 在 T20 21-case 上对比 model / auto / 独立 reviewer 的完整匹配、假阳性、成本；在两条真实项目上做受控复核。
  - 完成标准：独立 reviewer 不能写工作区；协议校验和成本记账完整；对比证据入 `acceptance/`；默认切换需另立证据和用户确认。
  - 规模：L。依赖：V11-T15-R6/R7 的触发语义、CI 护栏。
  - 参考输入（2027-01-01）：可借 DeerFlow 2.0 的 isolated context、只读工具
    allowlist/denylist、结构化报告、evidence receipts 与 fail-closed；详见
    `docs/DEERFLOW_REFERENCE.md`。实现时未引入其依赖。
  - 进度（2027-01-01）：已实现 `independent_reviewer.py`（独立子进程、审查根
    目录快照、只读工具、父进程代理模型调用与成本记账、报告双校验、harness
    身份覆盖、失败/超时 fail-closed、凭据不传入 worker）；T15 runtime/CLI、
    QFP、rerun_real 支持 `reviewer_kind="independent"`，默认 `auto` 不变。
    新增测试与受控证据 `acceptance/v11-o4-indep-2027-01-01/`（stub，无真实
    模型）。真实 T20 21-case 对比（2027-01-01）：independent 61/63、假阳性
    0/36、action 63/63、112 calls/446252/148997、errors=0；首次因
    `finish_reason=length` 截断 fail-closed，修复 tool reviewer 预算重试后
    重跑，失败现场在 `acceptance/t20-21case-indep-2027-01-01/attempt1-truncation/`。
    两条真实项目复核（`acceptance/v11-o4-indep-recheck-2027-01-01/`）：首次
    independent 两节点在默认 6 轮内 fail-closed；加“工具轮次用尽后一次无工具
    最终报告机会”后重跑，auto 与 independent 在 T4/T6 都 PROCEED、0 findings，
    门禁通过、工作区 hash 不变；成本 14 calls/138864/17971。失败现场保留在
    `attempt1-max-turns/`。V11-O4-INDEP 机制完成；默认仍 `auto`，切换需另立
    证据/用户确认。T20 evidence 在 forced-final fallback 前收集，63 trials
    未走到该路径；真实项目复核使用含 fallback 的版本。

#### 参考实现调研（2027-01-01）

- [x] **REF-DEERFLOW-1 · DeerFlow 2.0 参考笔记** ✅ 2027-01-01
  - 查看官方仓库 README、架构概览、Context/Goals、Sub-Agents 文档；记录可借鉴
    机制、边界和与 TODO 的对应关系：`docs/DEERFLOW_REFERENCE.md`。
  - 结论：只借机制不搬架构；V11-O4-INDEP 优先借独立上下文/只读工具/结构化
    报告/receipt；T10 借委派净收益/上下文模式/委派台账/unknown outcome；
    T22 借类型化 blocker + 无进展熔断，但完成判定仍由 done_when/gates/O4/人工
    确认；V11-OBS-1/T7 借累计消耗与上下文占用分离、历史回查和授权新鲜度。
  - 未引入 deer-flow/LangGraph 依赖，未改门禁；调研结论不是本仓验收证据。

#### 参考功能候选（DeerFlow 2.0，2027-01-01 记录，未排期）

- [ ] **V11-ACCEPT-FILE-CRITERIA · 声明式文件验收判据**
  - 评估 DeerFlow 的 `file:... json-valid` / `json-keys` / `markdown-headings`
    一类文件判据，统一返回 `holds` / `does not hold` / `UNVERIFIED`；先用于
    T15 gates/`done_when` 或 T20 证据，证据不足必须显式 `UNVERIFIED`。
  - 先设计 + 离线验证；不改 accepted 夹具、不替代 pytest/人工验收。
- [x] **V11-OBS-RECEIPT · run delivery receipt 与工作区变更摘要** ✅ 2027-01-01
  - 为每次 run 生成终态回执（状态、done 任务、gates、reviews、变更文件、
    cost、缺失用量），终态前持久化、崩溃恢复幂等回填；增加 workspace 文件
    变更摘要和 trace id 关联，并入 V11-OBS-1/V11-RUN-TOOL。
  - 进度（2027-01-01）：新增 `run_receipt.py`（`run.receipt.json`，版本
    `run-receipt-v1`）：记录 status、done tasks、gates/verify、reviews、
    工作区变更、cost、缺失用量、trace_id；trace_id 来自 cost.run / cost
    run_id，变更文件来自 `source.history/`（无则 final.patch，仍缺失记
    unknown）。`T15Driver.run` 返回前写回执；`ensure_receipt` 只在缺失/损坏
    时幂等回填；`tools/run_receipt.py` 提供回填 CLI；`tools/run_summary.py`
    显示 receipt 状态/trace/change count；`tools/run_real_project.py` 真实
    运行后 ensure 并输出回执路径。真实 `--real` 验证
    `acceptance/v11-run-tool-real-2027-01-01/`：agent-longrun 4 任务 4/4
    done、20 calls、tokens 275659/81677、weighted 4,359,509、receipt
    completed、trace_id `run-1798815970459989634`、changed files 4、
    missing_usage 空；reviewer none 所以 review 无 verdict。新增
    `tests/test_run_receipt.py` 3 条与端到端证据守卫 1 条。
- [ ] **V11-T7-RECALL · ContextArchive 检索回读与生命周期边界**
  - 给 T7 archive 增加 offset 回查/检索、user/thread/checkpoint scope、
    unavailable/partially_expired/retention 语义；T9 把历史回答和当前授权分开。
- [ ] **V11-T10-DURABLE · 持久批次/委派恢复语义**
  - 并行子 agent 前先设计持久委派台账、依赖/lease、known-unknown 结果保守恢复、
    取消清理与每 run 上限；不自动重试结果不明的副作用。
- [x] **V11-T22-HITL · 风险分级审批与精确操作授权** ✅ 2027-01-01（wip 安全前置分支）
  - 为 T22 设计 `Ask`/`Auto`/`Full`、独立的无工具风险审查、可撤销的精确操作
    授权、重启失效和无人值守不可等待；默认不启用，不改现有安全红线。
  - 进度（2027-01-01，当前仅在本地 `wip/t22-hitl-2027-01-02`，未推送、
    不在 v1.1）：从 v1.1 拆出 HITL 内核/风险审查/CLI；新增 `shadow` 仅记录
    模式：`HitlGate.observe`/`store.record_shadow` 返回 `shadowed`、不授予
    授权、不拦截执行。新增可选 `T15Driver(hitl_shadow=...)` 与
    `t15_cli.py --hitl-shadow`：executor 返回后记录 changed paths 的
    `file.write`（含 post 内容摘要）和成功 verify 的 `command.verify`；影子
    失败只写 `hitl.shadow_failed` 操作日志，不改变结果。默认 off、未接执行前
    审批；HITL 测试 12 条；不改 accepted 夹具。

#### P2：真实项目/长程证据缺口

- [x] **V11-T24-REAL2 · T24 更多真实数据** ✅ 2027-01-01
  - 补至少 1 个新真实项目（或新的独立任务集）与压力窗口/长轨迹；agent-pap 6 任务补 8/2 vs 4/2 重复。
  - 记录完成率、weighted 成本、archive/compaction、失败点；继续遵守“默认 8/2，不用单次样本改阈值”。
  - 完成标准：证据入 `acceptance/`；只在数据支持时再讨论默认阈值。
  - 进度（2027-01-01）：给 agent-pap 6 任务快照补了 8/2、4/2 各第 2 次真实
    deepseek-flash 采样（`acceptance/t24-agent-pap-threshold-repeat-2027-01-01/`）：
    两组均 6/6 done、pytest 0、errors=0；8/2 run2 18 calls / weighted 2,704,396，
    4/2 run2 22 calls / weighted 3,274,773；两次样本合并均值 8/2 20.0 calls /
    3,305,596、4/2 24.5 calls / 4,768,429.5，方向仍是 8/2 更低成本、两组都
    完成。
  - 新阈值探索（用户 2027-01-01 要求，不再只重复旧阈值）：agent-pap 6 任务
    补 8/4、16/4、32/4 各 1 次，均 6/6；8/4 23 calls / weighted 3,690,005
    （2 次 compaction/2 historian），16/4 15 calls / 2,709,349（0/0），32/4
    22 calls / 4,258,853（0/0）；本快照 16/4、32/4 未达到 min_entries=16，
    实际都未压缩。agent-longrun 4 任务补 8/4、32/4 各 1 次，均 4/4；8/4
    12 calls / 2,467,111（1 次 compaction），32/4 14 calls / 3,809,648
    （0/0）；既有 8/2 3/3、均值 weighted 3,889,098，16/4 既有 2/3（1 次
    `E_OUTPUT_TRUNCATED`）。所有新阈值仍是每项目 n=1，默认 8/2 不动；
    当时仍缺新真实项目/独立任务集、压力窗口、新阈值重复和 agent-pap 2/1。
    证据
    `acceptance/t24-agent-pap-thresholds-2027-01-01/`、
    `acceptance/t24-real-thresholds-2027-01-01/`。
  - 新真实任务集与阈值压力轨迹（2027-01-01）：从 agent-longrun `d70e62a`
    抽 6 个不同于既有 T24 的任务（runner+executor、goal_drift、
    reviewer_adapter、tool_reviewer_adapter、checkpoint_review、t15_driver），
    冻结 118 个测试，真实 deepseek-flash、max_turns=16。8/2 基线 6/6、
    118 tests passed、archive 24（3 compactions/3 historian）、33 calls、
    weighted 9,940,512；8/4 4/6 后 T5 `E_EMPTY_DELTA`（archive 17/2
    compactions/9,176,431）；16/4 4/6 后 T5 `E_EMPTY_DELTA`（archive 17/1、
    6,530,770）；32/4 5/6 后 T6 `E_OBSERVE_LOOP`（archive 18/0、
    11,372,846）。新阈值每项目 n=1，失败点可能混入模型波动，不能单独归因
    阈值；默认 8/2 保持。前置任务集/网络失败现场均保留。证据
    `acceptance/t24-real-newtasks-2027-01-01/`。新独立任务集和更长轨迹已补，
    **V11-T24-REAL2 完成**；仍不改变默认阈值。
  - 规模：M–L（真实模型成本）。依赖：无（长期监控）。
- [x] **V11-T9-NATURAL · T9 真实项目自然触发** ✅ 2027-01-01
  - 构造有真实歧义的任务，尽量使用真实 questioner 提问与真实 planner（不靠受控 gap 才进入第二轮），验证两轮以上或执行期再次澄清。
  - 检查 `REQUIREMENTS.md`/`ASK_QUEUE.md`、A1/A2 不覆盖、任务 `requirement_refs` 和执行结果一致。
  - 完成标准：真实项目/真实任务的 T9 多轮证据；若自然触发率低，记录原因，不强行制造。
  - 进度（2027-01-01）：真实 agent-longrun `d70e62a` 的 `goal_drift.py`
    任务；真实 deepseek-flash questioner/planner/executor，reviewer 关闭；
    不设 `max_questions`、不使用受控 short planner gap。任务文本要求每轮先问
    一个最关键的未定语义。真实 planner 第 1 轮返回 gap（无 active 的 A2
    待回答），第 2 轮 questioner 再次提问；A1（多 active 取第一个 active，
    ASSUME）、A2（无 active 回退 readiness 第一个 ready，user）均保留在
    `REQUIREMENTS.md`，`ASK_QUEUE.md` 记录 A1。最终 T1 refs `[A1,A2]`，
    真实 executor 1 步完成，仅 `goal_drift.py` 变更，`test_goal_drift.py`
    **19 passed**；额外行为检查：多 active 返回 T2、无 active 回退 T1，与
    A1/A2 一致。6 calls、tokens 20774/5364、weighted 288,974、errors=0。
    这是构造的真实项目任务（每轮一问、A1 ASSUME/A2 user、reviewer 关闭），
    第二轮由真实 planner gap 自然触发；不宣称所有真实任务都会自然多轮。
    证据 `acceptance/t9-natural-2027-01-01/`。
  - 规模：M。依赖：无。
- [x] **V11-T19-NATURAL · T19 真实项目目标偏离触发** ✅ 2027-01-01
  - 在真实 runtime 中构造/等待 WARN、REVISE、HUMAN 的真实触发，验证审批、返工、reproject 和恢复。
  - 记录真实触发频率和误报/漏报；继续保留真实 full runtime 0 drift 基线。
  - 完成标准：至少一条真实触发链的完整证据；不把确定性 stub 验收替代真实观察。
  - 进度（2027-01-01）：真实 questioner/planner/executor + 真实 O3 gates、
    reviewer 关闭的 agent-longrun 4 任务 fullruntime；人工通过 plan 写盘、
    审批、`submit_revise`、`reproject` 构造目标偏离。WARN（审批追加目标后
    T1 继续）→ REVISE（未批准 done_when 编辑，连续 3 步未映射，T4 前阻断）→
    HUMAN（REVISE 后两次审批变更，`submit_revise` 被拒）→ reproject →
    真实处理剩余 T4 并恢复；4/4 done、41 tests passed、19 calls、
    tokens 274406/111886、weighted 5,868,706、errors=0。事件计数：
    `drift.warn` 3（1 次目标变更 + 2 次未映射）、`drift.revise_required` 1、
    `drift.revise` 1、`drift.human_required` 1、`drift.reproject` 1；构造链
    未观察到漏触发。自然 fullruntime 三条终态轨迹中
    `agent-longrun-four`、`agent-pap-six` 各 0 个 drift 事件；
    `agent-pap-six-final` 有 1 个真实 `drift.warn`（人工编辑后 now 为空，
    人工设回 now=T3 恢复，属真实未映射不是误报）；自然 REVISE/HUMAN 为 0，
    样本很小，不能估计总体频率。完整链是构造触发 + 真实模型执行，不是自然
    三档随机触发；reviewer 关闭是隔离变量。证据
    `acceptance/t19-natural-2027-01-01/`。
  - 规模：M。依赖：T15-R6/R7 的触发语义。
- [x] **V11-T20-INDEP · T20 独立 holdout / reviewer 对比** ✅ 2027-01-01
  - 只增加由人工确认标签的新 holdout；不按模型输出改 expected，不把 R2 T2 重新塞回主 corpus。
  - 可结合 V11-O4-INDEP 对比独立 reviewer 与 auto/model；记录 known variance，而不是追求单次 100%。
  - 完成标准：新增语料有独立来源/人工标签，或形成多轮波动报告。
  - 进度（2027-01-01）：未新增 holdout（没有独立来源且经人工确认的新标签；
    R2 T2 保持移出）；用 independent 21-case ×3 repeats 与 auto/model 基线
    形成多轮波动报告：完整匹配 auto 62/63、model 61/63、independent 61/63；
    假阳性均 0/36、action 均 63/63；known variance 保留。默认 reviewer 仍
    `auto`，expected/主 corpus 不改；证据
    `acceptance/t20-21case-indep-2027-01-01/`、`docs/T20_CHECKPOINT_QFP.md`。
  - 规模：M。依赖：独立 reviewer 可选。

#### P3：可观测性/复跑体验

- [x] **V11-RUN-TOOL · 通用真实项目复跑工具** ✅ 2027-01-01
  - 把目前散落在 `acceptance/` 的完整 runtime 复跑流程整理成单命令工具（复用现有 `tools/rerun_real.py` / T15 runtime），输出 plan、成本、review、测试摘要。
  - 完成标准：dry-run 可重建工作区；真实运行需显式启用；证据默认不入离线门禁。
  - 进度（2027-01-01）：新增 `tools/run_real_project.py`：`git archive`
    快照重建全新工作区，支持 task/gates、overlay 目录和 `SRC=DEST` 文件覆盖；
    默认 dry-run 并打印精确 `t15_cli.py` 命令，只有显式 `--real` 才调用真实
    T15 runtime；运行后调用 `run_summary` 输出 plan/cost/review/test 摘要并写
    摘要 JSON 与 CLI log。已用真实 agent-longrun `d70e62a` 快照做 dry-run
    重建验证；真实模型默认不触发、证据不进离线门禁。测试
    `tests/test_run_real_project.py` 3 条。
  - 规模：M。依赖：无。
- [x] **V11-OBS-1 · 运行摘要/成本视图** ✅ 2027-01-01
  - 基于现有 `cost.jsonl`、`plan.events`、review queue，输出每次运行的一页摘要（steps/calls/weighted tokens/verdict/failures）；不新增费用估算模型，除非有数据。
  - 参考输入：区分累计 spend 与当前上下文占用/预算比例，缺失用量记 unknown 而非 0（见 `docs/DEERFLOW_REFERENCE.md`）；另见 `V11-OBS-RECEIPT`。
  - 完成标准：CLI/工具可重复生成摘要，不改变现有状态格式。
  - 进度（2027-01-01）：新增只读 `tools/run_summary.py`，读取 `plan.md` /
    `plan.events.jsonl`、`cost.jsonl`/`cost.run`、`context.archive.json`、
    `review.queue.json`/`reviews/`，输出 plan/steps/cost/context/review/tests/
    failures/unknowns。累计 spend 与当前 archive entries/compartments 分开，
    token 占用/上下文预算比例缺失时明确为 `unknown`（不填 0）；未指定 run_id
    时依次用 `cost.run`、最后一条 cost entry 的 run_id。CLI 支持 `--json`；
    不修改任何状态格式。已在 `agent-longrun-four` 与 `agent-pap-six-final`
    证据上复算（28/57 calls 等）。测试 `tests/test_run_summary.py` 2 条。
  - 规模：S–M。依赖：无。

#### 后置/可选（不在本轮默认接入）

- [ ] **V11-T22** · 全自动长程模式（显式 opt-in）：等独立 O4、T19/T20 稳定后再做；安全/保密/不可逆硬红线保留。可参考 DeerFlow 的类型化 blocker/续跑预算/无进展熔断，但 evaluator 不能作完成判定权威；HITL 见 `V11-T22-HITL`。
  - [x] **V11-T22-FULLAUTO-MIN** ✅ 2027-01-02（wip 分支，已推送）：最小受控闭环已实现——显式 opt-in、默认关闭；初始接管 `needs_clarification`/`revise_required`/`human_reproject_required`；交接文档（7 节 + 脱敏）→独立子进程无工具只读 reviewer→主进程校验/反馈重试→既有 PlanStore/approval/driver 接口应用→继续；动作仅 `assume_requirements`/`revise`/`plan_update`/`reproject`/`stop`；记录 reviewer session/model、decision 哈希、审查文件、journal、plan 事件、操作日志、`cost.jsonl` 的 `t22_reviewer` 组件与自动审批来源；保留 `max_cycles`/审查预算/无进展熔断/反馈轮次/安全红线。新增 32 条离线测试；文档 `docs/T22_FULLAUTO.md`。
  - [x] **V11-T22-FULLAUTO-DECIDE** ✅ 2027-01-02（同一 wip 分支，随后推送）：扩展接管 `decision_review_needed`（`resolve_decisions`，choices 覆盖全部 open decisions、合法 option id、不可逆决策禁止自动解决）与 `progress_review_needed`（`accept_progress`，重置进度基线、不消费未到期 decisions）；`resolve_decision` 支持 actor/source/approval 并在事件/ASK_QUEUE/日志留自动来源，新增 `accept_progress` 事件；交接文档加入 open decisions 详情；修复 `run()` 终态优先级，未恢复停止不再被 all-done 掩盖为 completed。离线测试新增 4 条（文件合计 36 条），`./run.sh` **435 passed**。
  - [ ] 后续扩展（未开始）：更多停止状态（`review_blocked`/`human_review_needed`/`rework` 等）、执行前 `HitlGate.require()` 接线、真实并行子 agent/T10 台账、跨 run 长期授权、真实模型小项目验证与证据；保持独立审查+主进程校验+PlanStore/approval+硬熔断边界。
- [ ] **V11-T10** · 并行子 agent：最后做，等成本/并发状态安全结论。先参考 DeerFlow 的委派净收益、isolated/snapshot 上下文、工具限制、持久委派台账与 unknown outcome 恢复语义；另见 `V11-T10-DURABLE`。
- [ ] **V11-T26** · 参考信息缺失时联网搜索：默认关闭/显式配置，需来源记录。
- [ ] **V11-OUTPUT** · `STRUCTURED-OUTPUT-AB2` 剩余、`OUTPUT-TOOL-CALLING-2`、`OUTPUT-AB-C-REPORT5`。
- [ ] **V11-DEFERRED** · T15-F1/F2/F3、T31-b3、T31-c10 等已登记 deferred 项。

#### 护栏（不满足则不宣称）

- accepted A/B/C 夹具不改；不按模型当前输出改 T20 expected；不移动已有 tag。
- 默认 historian 8/2、reviewer auto、executor_role/text 未经证据不改。
- 真实模型/CI 分离：CI 只跑离线测试；真实模型结果固定在 `acceptance/`。
- T15-R6/R7 若选择不接入，必须删除不可达声明/参数并更新文档，不能留着“看似支持”。

<!-- handoff
step: v1.0-post-backlog-2027-01-01
progress: 用户批准 v1.0 后方向并要求详细待做清单；列出 P0 工程护栏（CI/链接检查/发布清单）、P1-A T15-R6/R7、P1-B 独立只读 O4、P2 T24/T9/T19/T20 真实证据、P3 通用复跑/摘要、后置 T22/T10/T26 等；当前均未开始，v1.0 已发布、tag 未移动。
decision: 先工程护栏和 correctness 接线，再独立 O4，再扩真实项目证据；T24 默认 8/2 不因新样本前的猜测改变；不按模型输出改标签。
why: v1.0 已发布，眼下最大缺口是“独立审查/关键触发是否真正可达”和长期证据；这些比继续加 T24 样本或调 prompt 更影响可信度。
pitfall: T15-R6/R7 仍是 Open；独立 reviewer 不是已有 auto；T24/T9/T19/T20 的更多真实证据仍需时间；清单是计划，不是完成。
constraint: 不改 accepted A/B/C；不移动已有 tag；不宣称清单已完成；真实模型不入离线门禁。
-->

<!-- handoff
step: v11-ci-1-offline-ci-2027-01-01
progress: 完成 V11-CI-1 本地实现：新增 `.github/workflows/ci.yml`（Python 3.12 + pip install -r requirements.txt + ./run.sh，push/PR）；新增 tools/check_links.py（默认检查 README.md、README.en.md、CHANGELOG.md、docs/、notebooks/ 的相对文件/目录与本地 Markdown 标题锚点，外链不抓取）与 3 条 tests/test_check_links.py；新增 docs/RELEASE_CHECKLIST.md（离线门禁、版本号、tag、证据入口、known variance、旧 tag 不移动）；run.sh 先跑链接检查再跑 pytest；requirements 补 pytest；README/README.en/Notebook 当前门禁数字 350→353。本地 `./run.sh` 通过（353 passed + link check passed）；push 后 Actions 首次在干净检出失败（两个 evidence manifest 引用未入库 app.db），修复 a240483 后 Actions run 53096848523 通过，V11-CI-1 已完成。
decision: 链接检查纳入 ./run.sh 作为离线门禁一部分，CI 只运行同一个 ./run.sh；发布清单将发布前、打 tag/推送、发布后与禁止项分开，tag 操作明确需用户确认。
why: README 重写、Notebook 与 docs 更新后相对链接容易断；CI 需要 pytest 才能跑 tests；离线 CI 不应出现真实模型密钥/调用；发布步骤必须显式防止移动旧 tag。
pitfall: 首次 Actions 失败是真实工程问题：两个 evidence manifest 曾把本机未入库的 app.db 列入集合，干净检出必然失败；已通过 MANIFEST 删除条目 + 测试守卫排除 app.db 修复。check_links 不抓取外链、不覆盖引用式链接（[x][ref]），只检查相对路径与本地 Markdown 标题锚点；历史 CHANGELOG/证据里的 350 保持原样。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；不碰 agent-pap/concurrency.json；V11-CI-1 以 Actions run 53096848523 为准，后续改动仍需保持干净检出可跑。
-->

<!-- handoff
step: v11-t15-r6-r7-2027-01-01
progress: 完成 V11-CI-1 收尾与 V11-T15-R6/R7。GitHub Actions 首次在干净检出失败（两个 evidence MANIFEST 引用未入库 app.db）；修复 a240483（MANIFEST 删除 app.db、测试守卫排除）后 Actions run 53096848523 绿，V11-CI-1 勾选。R6：T15 只保留 marked_done（every_step，node_kind=key_node/layer=step）与 milestone（当前窗口 all done，node_kind=milestone/layer=milestone）；commit/merge/changed_goal/changed_deps/consecutive_failures/budget_threshold/error_promotion/irreversible 无 T15 事件，已从 ReviewTriggerInput/review_triggers 与协议删除。R7：在配置 decision_reviewer 或 step/artifact 阈值时，driver 传 milestone_done（当前窗口全部 done）与 budget_exhausted（某步后预算耗尽）；下一步返回 budget_exhausted 且不重复触发；progress 不消费 pending_not_due；未配置 progress 验收时默认行为不变。新增 integration tests 与受控证据 acceptance/v11-t15-r6-r7-2027-01-01/（stub，无真实模型）；./run.sh 357 passed + 202 links/31 files 检查通过。
decision: R6 采用缩小声明，不为 T15 补不存在的 commit/merge/error-promotion 事件；R7 用已有 progress 配置激活 milestone/budget，避免默认无 reviewer 运行在里程碑停住；budget 触发放在“某步完成后预算耗尽”而非 run_step 开头，避免重复触发并复用现有 progress 处理路径。
why: 错误集 ERR-036 要求每个声明 trigger 可达或删除；T15 没有 git commit/merge 或 error promotion 事件，硬接会造新状态；O6 明确把 milestone/budget 列为 progress 条件，接在已有 progress 验收机制上语义一致且不增加默认成本。
pitfall: R6 删除的 trigger 名称仍出现在历史 TODO/handoff 与 error-dataset ERR-036 原文中（历史记录不追改；ERR-036 未更新权威错误集）；R7 默认 runtime 未配置 decision_reviewer/进度阈值，因此默认真实运行不触发这些 progress 验收（这是避免回归的有意行为，不是不可达）；budget_exhausted 只在某步后观察到耗尽时触发，prepare 前已耗尽会在 run_step 开头直接返回且不产生 progress 包；受控证据不是真实模型验收。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；不碰 agent-pap/concurrency.json；独立 O4 reviewer 仍未做（V11-O4-INDEP 下一项）。
-->

<!-- handoff
step: deerflow-reference-2027-01-01
progress: 调研 DeerFlow 2.0 官方仓库 README/架构/Context/Sub-Agents 文档，记录 docs/DEERFLOW_REFERENCE.md；TODO 新增 REF-DEERFLOW-1，并在 V11-O4-INDEP/T10/T22/OBS-1 条目挂参考输入；README/README.en/Notebook 文档入口已加链接；未引入 deer-flow/LangGraph 依赖，未改代码/门禁。
decision: 只借机制不搬产品架构；独立 O4 优先借 isolated context + 只读工具 allowlist/denylist + 结构化报告 + evidence receipts；T22 只借 typed blocker/无进展熔断/续跑预算，done_when/gates/O4/人工确认仍是完成判定权威；T10 先登记委派净收益/上下文模式/委派台账/unknown outcome 设计输入。
why: DeerFlow 2.0 是通用 super-agent harness，本仓缺的是审查独立性、长程续跑可审计和上下文/成本观测；其 isolated/snapshot 上下文、工具限制、receipts、授权新鲜度和信任边界可直接映射到 V11-O4-INDEP/T7/T9/T10/T22/OBS-1。
pitfall: DeerFlow 的 goal evaluator 是模型评估，不能当本仓完成判定或验收证据；其 LangGraph/DB/前端/IM/定时任务/MCP 产品面不直接移植；DeerFlow 2.0 与 1.x 代码不共用，引用时注明版本；参考笔记是设计输入，不是已实现项。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；不引入 deer-flow 依赖；不宣称参考笔记已落地为机制。
-->

<!-- handoff
step: v11-o4-indep-2027-01-01
progress: 实现独立进程只读 O4 reviewer：independent_reviewer.py（父进程对 review root 做快照，子进程 --worker 只拿到快照；模型调用经 JSON 行协议由父进程代理，成本仍记父进程账本；worker 仅 list/read/search/隔离副本 run_check，路径越界拒绝；worker 环境去掉 PAP_*/AGENT_LONGRUN_* 凭据；协议错误、模型代理失败、子进程异常、超时都 fail-closed，父进程再次 validate_review_report 并覆盖 reviewer.model/session/readonly）。runtime/CLI/QFP/rerun_real 新增 reviewer_kind/--reviewer independent，默认 auto 不变。新增 tests/test_independent_reviewer.py、runtime/QFP/CLI 测试和受控证据 acceptance/v11-o4-indep-2027-01-01/（stub，无真实模型）；./run.sh 368 passed + 208 links/33 files。T20 21-case 三模式真实对比与两条真实项目受控复核尚未跑，V11-O4-INDEP 仍为进行中。
decision: 用“独立子进程 + root 快照 + 父进程代理模型调用”实现独立只读 reviewer；默认 auto 不改；父进程双重校验协议并覆盖 reviewer 身份；不把 worker 自报或进程内工具限制当 OS 沙箱保证。
why: 现有 model/tool/auto 都在同一进程，不能证明独立上下文/进程与只读边界；代理模型调用让凭据和成本留在父进程，快照+只读工具让 worker 看不到原目录且无写工具；fail-closed 与身份覆盖符合 O4 审计要求。
pitfall: 子进程不是 OS 沙箱，worker 运行同用户可信代码；模型调用在父进程执行，子进程超时不能中断已经阻塞的模型调用；T20/真实项目对比还没运行，不能宣称质量/成本更优；默认 auto 不变；受控证据不是真实模型验收。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；不碰 agent-pap/concurrency.json；用户确认前不切换默认 reviewer。
-->

<!-- handoff
step: v11-o4-indep-t20-recheck-2027-01-01
progress: 完成 T20 21-case independent reviewer 真实对比、两条真实项目受控复核与两个 fail-closed 修复。T20：63 trials，independent 完整匹配 61/63、假阳性 0/36、action 63/63、检出 25/27、定位召回 28/30、定位精确 28/28、严重度 16/18；112 calls、446252/148997、errors=0、weighted 7,896,102；失败为 real_c_mod3_before_test r0/r1 漏 test-evidence。首次完整运行在约 106 calls 后因 finish_reason=length 截断 fail-closed；修 tool_reviewer_adapter 在 length 时提升预算（2500→8000→…上限 16000）后重跑成功；失败现场 acceptance/t20-21case-indep-2027-01-01/attempt1-truncation/。真实项目复核（acceptance/v11-o4-indep-recheck-2027-01-01/）：T4/T6，auto 都 PROCEED；independent 首次因默认 6 轮工具轮次限制两节点 fail-closed（attempt1-max-turns/）；给 tool reviewer 增“轮次用尽后一次无工具最终报告机会”后重跑，auto 与 independent 在两节点都 PROCEED、0 findings，门禁 pass、工作区 hash 不变，成本 14 calls/138864/17971。V11-O4-INDEP 机制完成（opt-in，默认 auto）。T20 evidence 在 forced-final fallback 前收集，63 trials 未触发该路径；真实项目复核使用含 fallback 的版本。
decision: independent 仍为 opt-in，默认 auto 不变；不因 T20 61/63 或真实项目 fail-closed 改 expected/删 case；失败现场保留为 attempt1（截断、轮次上限），修复后用重跑证据；V11-O4-INDEP 只宣称机制/对照复核完成，不切换默认。
why: T20 61/63 达到 ≥90% 但低于 auto 62/63，真实项目复核在工具轮次用尽后通过；fail-closed 失败与成功都保留，才能证明不是靠绕过校验；默认切换需要更强证据和用户确认。
pitfall: T20 的 61/63 不外推到其他项目；T20 evidence 未在 forced-final fallback 后重跑，只能说明 63 trials 未触发该路径；attempt1-truncation、attempt1-max-turns 都保留；真实项目复核是受控最终节点复核，不是 new T15/T20 整体验收；默认切换未做。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；不碰 agent-pap/concurrency.json；默认 reviewer 仍是 auto，切换需另立证据/用户确认。
-->

<!-- handoff
step: deerflow-extra-todo-2027-01-01
progress: 追加记录 DeerFlow 2.0 额外功能参考到 docs/DEERFLOW_REFERENCE.md，并在 TODO 新增未排期候选 V11-ACCEPT-FILE-CRITERIA、V11-OBS-RECEIPT、V11-T7-RECALL、V11-T10-DURABLE、V11-T22-HITL；涵盖 run delivery receipt/工作区变更摘要/trace id、声明式文件验收判据与 holds/does_not_hold/UNVERIFIED、task continuity search/read 与 scope/lifecycle、HITL 风险分级与精确操作授权、持久批次未知结果恢复；并发任务/定时任务/长期记忆/Skills-MCP 仅作更远参考；未实现。
decision: 这些只记为候选/设计输入，不改当前优先级；V11-O4-INDEP 已完成的当前下一步仍是验证其 opt-in 机制边界与后续 P2 证据。
why: 这些机制能补 V11-OBS-1/V11-RUN-TOOL/T7/T9/T10/T22/T15/T20 的审计、回查、恢复与授权边界，但多数需要独立设计和证据；先入 TODO 防止丢失，避免无计划膨胀。
pitfall: 候选项不是承诺、未实现/未验收；HITL 默认关闭、长期用户记忆、Skills/MCP、scheduled tasks 是可选参考，不照搬；DeerFlow 的 model evaluator 不能做本仓完成判定权威；不要把 run receipt/变更摘要写成已有。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；不碰 agent-pap/concurrency.json；候选功能需另立设计/证据后再做。
-->

<!-- handoff
step: v11-t20-indep-2027-01-01
progress: 完成 V11-T20-INDEP 多轮波动报告：不新增 holdout（没有独立来源且经人工确认的新标签；R2 T2 继续保持移出）；用 independent 21-case×3 repeats（63 trials）与 2026-12-31 auto/model 基线并列：完整匹配 auto 62/63、model 61/63、independent 61/63；假阳性均 0/36、action 均 63/63；known variance 保留（auto C-before 漏 test-evidence 1 次；model R2 T1 漏 correctness + protocol severity 1 次；independent C-before 漏 test-evidence 2 次）。证据 acceptance/t20-21case-indep-2027-01-01/、docs/T20_CHECKPOINT_QFP.md；默认 reviewer 仍 auto，expected/主 corpus 未改。
decision: 不为了凑新 holdout 改标签；使用现有多轮对比报告完成该项；T20 基线已收口口径不变。
why: TODO 明确“新增人工确认语料或形成多轮波动报告”二选一；现有 21-case 标签已人工确认，independent 3 repeats 与 auto/model 基线足以记录 known variance；新 holdout 需独立来源/人工确认，当前没有。
pitfall: independent 61/63 不能当 100% 或默认替换；known variance 保留；T20 evidence 在 forced-final fallback 前收集但 63 trials 未触发该路径；此报告是现有语料多轮对比，不是新 holdout，也不是 T15 整体验收。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；真实模型实验不入离线门禁；默认 reviewer 仍 auto；不把 R2 T2 塞回主 corpus。
-->

<!-- handoff
step: v11-t24-real2-agent-pap-repeat-2027-01-01
progress: 为 agent-pap pre-R2 6 任务快照补 8/2 与 4/2 各第 2 次真实 deepseek-flash 采样，证据 acceptance/t24-agent-pap-threshold-repeat-2027-01-01/。8/2：run1 22 calls/266196/72812/weighted 3,906,796，run2 18 calls/214596/49796/2,704,396；4/2：run1 27 calls/288136/119479/6,262,086，run2 22 calls/228823/60919/3,274,773。全部 6/6 done、pytest 0、errors=0；8/2 两个样本都更低 calls/weighted。n=2/阈值仍小，默认 8/2 保持。
decision: 只补 agent-pap 6 任务 8/2 vs 4/2 重复，不改默认阈值；没有新真实项目/独立任务集和压力窗口，不宣称 V11-T24-REAL2 完成；2/1、16/4 未在 agent-pap 上重复。
why: 已有两阈值各 1 次样本，补第二次可检验方向稳定性；两阈值都 6/6 完成、8/2 两次都更低成本，支持保持默认；样本仍不足以调整阈值。
pitfall: 同一快照重复，不是新项目/新任务集；模型随机性仍存在；run2 成本低于 run1 是波动，不能改默认或外推到所有项目；真实模型实验不入离线门禁；不改 accepted A/B/C/T20 expected。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；不碰 agent-pap/concurrency.json；默认 historian 8/2 不改，T24-REAL2 仍未完成。
-->

<!-- handoff
step: v11-t24-new-thresholds-2027-01-01
progress: 按用户要求探索新 historian 阈值 8/4、16/4、32/4，对比 8/2。agent-pap 6 任务：8/4 6/6、23 calls/weighted 3,690,005、2 compaction/2 historian；16/4 6/6、15/2,709,349、0/0；32/4 6/6、22/4,258,853、0/0。agent-longrun 4 任务：8/4 4/4、12/2,467,111、1/1；32/4 4/4、14/3,809,648、0/0；既有 8/2 3/3 均值 3,889,098，16/4 既有 2/3（一次 E_OUTPUT_TRUNCATED）。两个快照上 16/4 与 32/4 都未达到 min_entries（archive 8/12 条），实际都未压缩；新阈值每个项目 n=1，模型波动大，不能据此改默认。默认 historian 8/2 保持；证据 acceptance/t24-agent-pap-thresholds-2027-01-01/、acceptance/t24-real-thresholds-2027-01-01/。V11-T24-REAL2 仍缺新真实项目/压力窗口、重复和 agent-pap 2/1，保持进行中。
decision: 只做新阈值探索，不因单次更低成本改默认；16/4 在 agent-pap 偏低但在 agent-longrun 既有 2/3，需更多重复；8/4 两项目都完成但 n=1；32/4 两项目均无压缩、成本不低；8/2 保持。
why: 用户明确要求不要只重复已测阈值；新阈值能暴露 keep_entries=4 下的压缩行为与模型波动；但每个新阈值 n=1，远不足以改默认。
pitfall: 16/4 与 32/4 在这两个小任务集上 archive 条目不足 16，压缩路径不可区分；8/4 agent-pap 触发 2 次 compaction 而 agent-longrun 1 次，成本方向不一致；16/4 有一次历史失败不能忽略；真实模型实验不入离线门禁；不改 accepted A/B/C/T20 expected。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；不碰 agent-pap/concurrency.json；默认 8/2 不改；V11-T24-REAL2 仍需新真实项目/压力窗口与重复。
-->

<!-- handoff
step: v11-t24-real2-newtask-2027-01-01
progress: 从 agent-longrun d70e62a 抽 6 个新的独立真实任务（core/runner+executor、goal_drift、reviewer_adapter、tool_reviewer_adapter、checkpoint_review、t15_driver），冻结 118 个测试，真实 deepseek-flash、max_turns=16。8/2 基线 6/6 done、118 tests passed、archive 24（3 compactions/3 historian）、33 calls、weighted 9,940,512；8/4 4/6 后 T5 E_EMPTY_DELTA（archive 17/2、9,176,431）；16/4 4/6 后 T5 E_EMPTY_DELTA（archive 17/1、6,530,770）；32/4 5/6 后 T6 E_OBSERVE_LOOP（archive 18/0、11,372,846）。新阈值每项目 n=1；前置任务集/网络失败现场保留；V11-T24-REAL2 已勾选完成，默认 8/2 不改。
decision: 新独立任务集 + 更长轨迹（baseline archive 24）满足 V11-T24-REAL2 的补真实项目/压力证据要求；不因失败点或单次成本改默认阈值；不把 8/4/16/4/32/4 的失败单独归因于阈值。
why: 此前明确缺新的独立任务集和压力/长轨迹；从 agent-longrun 的真实后续修复中选择 6 个任务，基线通过验证任务集可执行，并测出 3 个新阈值失败点；证据入 acceptance，默认 8/2 仍唯一全完成样本。
pitfall: 8/4/16/4 在 T5 失败、32/4 在 T6 失败，可能混入模型波动；每阈值仅 n=1，不能宣称 8/2 最优；任务集来自既有仓库同一快照，不是第三方新项目；32/4 archive 18 未达到 32，压缩路径仍未被充分区分；attempt1/2 为任务集构造失败、attempt3 为网络失败，均保留，不能只留成功。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；不碰 agent-pap/concurrency.json；默认 historian 8/2 不改；真实模型实验不入离线门禁；T24 长期校准仍可另立任务，不由此单次结果改阈值。
-->

<!-- handoff
step: v11-t19-natural-2027-01-01
progress: 真实 questioner/planner/executor + 真实 O3 gates、reviewer 关闭的 agent-longrun 4 任务 fullruntime；人工 plan 写盘/审批构造 WARN→REVISE→HUMAN→reproject→恢复。4/4 done、41 tests passed、19 calls、tokens 274406/111886、weighted 5,868,706、errors=0；构造事件 3 WARN（1 目标变更+2 未映射）、1 REVISE、1 HUMAN、1 reproject，均按预期无漏触发。自然 fullruntime：agent-longrun-four、agent-pap-six 0 drift；agent-pap-six-final 1 个真实 WARN（人工编辑 now 为空，设回 now=T3 恢复，真实未映射非误报）；自然 REVISE/HUMAN 为 0，样本小。证据 acceptance/t19-natural-2027-01-01/。
decision: 完成 V11-T19-NATURAL：构造真实 runtime 三档完整链并恢复；reviewer 关闭以隔离变量；不把构造链包装成自然三档随机触发；保留 0 drift 基线和真实 agent-pap-six-final WARN。
why: 真实模型 questioner/planner/executor 与 gates 参与，人工只做 plan 变更/审批/重立项，非确定性 stub；T19 事件可审计且恢复后 41 tests passed。
pitfall: 完整 WARN/REVISE/HUMAN 链是人工构造触发，不是自然频率；自然样本只有 3 条终态轨迹、1 个 WARN、0 REVISE/HUMAN，不足估计误报/漏报率；reviewer 关闭；需要后续更长真实轨迹与 HITL 样本；不改 accepted A/B/C/T20 expected。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；不碰 agent-pap/concurrency.json；默认 historian 8/2 不改；真实模型实验不入离线门禁；T19-NATURAL 完成不宣称 T19 长期自然频率已证明。
-->

<!-- handoff
step: v11-t9-natural-2027-01-01
progress: 真实 agent-longrun d70e62a goal_drift 任务；真实 questioner/planner/executor，reviewer 关闭；不设 max_questions、不使用受控 short planner gap；任务文本要求每轮先问一个最关键未定语义。真实 planner 第 1 轮返回 gap（无 active 的 A2 待回答），第 2 轮 questioner 再次提问；A1（多 active 取第一个 active，ASSUME）、A2（无 active 回退 readiness 第一个 ready，user）保留在 REQUIREMENTS，ASK_QUEUE 记录 A1。T1 refs [A1,A2]，executor 完成，仅 goal_drift.py 变更，test_goal_drift.py 19 passed；额外检查多 active 返回 T2、无 active 回退 T1 与 A1/A2 一致。6 calls、tokens 20774/5364、weighted 288,974、errors=0。证据 acceptance/t9-natural-2027-01-01/。
decision: 完成 V11-T9-NATURAL：真实 planner gap 自然进入第二轮（A1→A2），不使用受控 gap；检查 REQUIREMENTS/ASK_QUEUE、A1/A2 不覆盖、T1 requirement_refs 及最终测试与行为一致。
why: 真实 questioner/planner/executor 参与，A2 由真实用户 answerer 选择 readiness 回退，最终测试 19 passed；第二轮由 planner 的真实 gaps_out 触发，证据链可审计。
pitfall: 这是构造的真实项目任务，任务文本要求每轮只问一个、A1 ASSUME/A2 user、reviewer 关闭；不宣称所有真实任务都会自然多轮；仍需更多自然样本与执行期澄清证据；不改 accepted A/B/C/T20 expected。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；不碰 agent-pap/concurrency.json；默认 historian 8/2 不改；真实模型实验不入离线门禁；不把本次两轮当成总体自然触发率。
-->

<!-- handoff
step: v11-run-tool-obs1-2027-01-01
progress: 新增 tools/run_real_project.py：git archive 快照→新工作区，task/gates/overlay/SRC=DEST 文件覆盖，默认 dry-run 打印 t15_cli 命令，显式 --real 才调用真实 T15 runtime；运行后写 plan/cost/review/test 摘要 JSON 与 CLI log。新增只读 tools/run_summary.py：读 plan.md、plan.events、cost.jsonl/cost.run、context.archive、review.queue/reviews，输出 plan/steps/cost/context/review/tests/failures/unknowns；累计 spend 与当前上下文 entries/compartments 分开，token 占用/上下文预算比例缺失记 unknown；CLI 支持 --json。已用真实 agent-longrun d70e62a 做 dry-run 重建；在 agent-longrun-four/agent-pap-six-final 证据上复算摘要。新增 tests/test_run_summary.py 2 条、tests/test_run_real_project.py 3 条；离线门禁 383 passed。V11-RUN-TOOL 与 V11-OBS-1 完成。
decision: 新工具默认 dry-run，必须 --real 才调用模型；摘要只读现有状态，不新增费用估算模型，不把缺失用量填 0；不把 acceptance 证据接入离线门禁。
why: 用统一工具替代散落的 acceptance 复跑脚本，并让运行结果有稳定的一页摘要；--real 显式开关和 dry-run 工作区重建满足安全与可复现要求；unknown 保留数据缺口。
pitfall: 新工具只在临时目录做 dry-run，未做新的真实模型运行；summary 的 context token 占用/预算比例仍是 unknown，不能把 entries/compartments 当 token 用量；run_id 缺失时依次用 cost.run/最后 entry，需避免多 run cost.jsonl 误读；离线测试用 monkeypatch 验证真实调用开关，不代表真实模型；不改 accepted A/B/C/T20 expected。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；不碰 agent-pap/concurrency.json；默认 historian 8/2、reviewer auto 不改；真实模型/长任务不进入离线门禁；新工具输出不进 acceptance 夹具。
-->

<!-- handoff
step: v11-obs-receipt-2027-01-01
progress: 新增 run_receipt.py / run.receipt.json（run-receipt-v1）：status、done_tasks、gates/verify、reviews、source.history/final.patch 变更文件摘要、cost、缺失用量、trace_id；T15Driver.run 在返回前写回执，ensure_receipt 只在缺失/损坏时幂等回填，tools/run_receipt.py 提供回填 CLI；run_summary 显示 receipt 状态/trace/变更数，run_real_project 真实运行后 ensure 并输出回执路径。真实 --real 复跑 agent-longrun d70e62a 4 任务：4/4 done、20 calls、tokens 275659/81677、weighted 4,359,509、errors=0；receipt completed、trace_id run-1798815970459989634、changed files 4、missing_usage 空；reviewer none 无 review verdict。证据 acceptance/v11-run-tool-real-2027-01-01/；新增 tests/test_run_receipt.py 3 条与端到端守卫 1 条；V11-OBS-RECEIPT 完成。
decision: 回执作为派生文件不替代 plan/cost/review；driver 在 run 返回前写终态回执，ensure 只在缺失/损坏时回填；trace_id 用 cost.run/最后 cost entry，变更文件优先 source.history 否则 final.patch，仍缺数据记 unknown；真实验证显式 --real 且 reviewer none。
why: 回执为每次真实 run 提供稳定可审计摘要；真实 --real 验证确认快照重建、t15_cli、driver 回执、run_summary、run_real_project 日志闭环；没有把缺失用量伪造成 0。
pitfall: driver 手动 run_step 路径不会写回执，需要 tools/run_receipt.py 回填；回执中的 context budget ratio/token occupancy 仍 unknown；source.history 只在 executor 带 pre/post images 时存在，旧证据可能只有 final.patch 或没有；回执是派生文件，不可替代原始计划/成本/审查；真实验证 reviewer none，不能当 O4 验收。
constraint: 不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不移动已有 tag；不碰 agent-pap/concurrency.json；默认 historian 8/2、reviewer auto 不改；真实模型实验不入离线门禁；回执写入不改变现有 plan/cost/review 格式。
-->

<!-- handoff
step: v11-t22-fullauto-min-2027-01-02
progress: 在 wip/t22-fullauto-2027-01-02（从 wip/t22-hitl-2027-01-02 拉出，未推送）实现 T22 最小受控全自动：新增 t22_fullauto.py（FullAutoConfig 默认 enabled=false、AutoState/state.json、journal.jsonl、MarkdownHandoffBuilder 7 节脱敏交接文档、严格 decision schema、DecisionExecutor、T22FullAuto 控制器）、t22_reviewer.py（独立子进程无工具只读 reviewer，凭据不传入 worker、父进程代理模型调用并自证 session/readonly/tools/independent；另有仅测试用 in-process 适配器）、tests/test_t22_fullauto.py 32 条、docs/T22_FULLAUTO.md；t15_driver.py 增加 full_auto 钩子（只在 run() 的 _run_impl 停点恢复，恢复不消耗 completed_steps）、submit_revise/reproject 增加 actor/approval 来源与 drift.revise_history source；t15_runtime.py 增加 full_auto/full_auto_config/auto_reviewer_model/auto_reviewer 显式开关；t15_cli.py 增加 --full-auto 及上限参数（必须配合 --run 或 --max-steps）。接管 needs_clarification（assume_requirements/plan_update/stop）、revise_required（revise/plan_update/stop）、human_reproject_required（reproject/stop）；动作仅经 REQUIREMENTS/claims/ASK_QUEUE、PlanStore.save(approval)、T15Driver.submit_revise/reproject 落盘。记录 auto_decision/auto_stop/requirement_assumed 等 plan 事件、run.log.md、t22_auto/reviews/<cycle>-r<round>.json、cost component t22_reviewer、自动审批来源 t22-fullauto:<session>:<cycle>:<action>（actor=t22_fullauto，不伪装 human）。保留 max_cycles=3、max_review_rounds=2、max_reviewer_tokens=20000、max_stall=2（同 stop_state+plan revision 连续出现）、反馈重试、reviewer stop/非法/超时/预算/apply 失败 fail-closed，以及禁止 secret、外部/不可逆模式、改 constraints/已完成任务/测试文件、把任务标 done；verify 仅允许 pytest/python -m pytest 形态。离线门禁 431 passed（399+32，无真实模型）；README/README.en/CHANGELOG/TODO/T22_HITL.md 已同步。未做：执行前 HitlGate.require()、真实并行子 agent/T10、自动改测试/外部工具/联网搜索、跨 run 长期授权、真实模型验收。wip 分支未推送、main/tag 未动。
decision: 默认关闭、显式 opt-in；本轮只接管 3 个停止状态，状态机/交接文档/reviewer/决策执行器做成可替换接口；独立审查用子进程无工具 reviewer，父进程代理模型调用并强制 require_independent=true；主进程必须重新校验 decision（协议/cycle/stop_state/动作白名单/安全红线/计划合法性），不通过则带具体错误反馈重试（上限）；所有计划修改走现有 PlanStore/approval 与 driver API，自动审批来源显式记录，不伪造成 human；约束（constraints）、已完成任务、done 标记、测试文件与外部副作用不允许自动修改；verification.commands 只记录不执行。
why: 把停点变成可审计的“交接→独立审查→主进程校验→应用→继续”闭环，可在不接执行前审批、不引入真实并行子 agent 的前提下先验证最小的计划恢复与来源记录；通过现有 PlanStore/approval 保证 revision、快照、事件与人工审批语义不被绕过；主进程校验用于抵御模型不可信输出；无进展/循环/预算/反馈上限避免无人值守失控；安全红线与 constraints 不可改给后续扩展留出明确边界。
pitfall: 只有离线 stub 测试，不是真实模型/T22 整体验收；full-auto 恢复只在 driver.run() 内生效，手动 run_step 不调用控制器；reviewer 子进程无工具所以不读取工作区快照，只依据脱敏交接文档；外部/不可逆命令与 secret 检测是模式匹配启发式，不是完备安全审计；assume_requirements 写 source=ASSUME 并追加 ASK_QUEUE，之后人工可用 ask-answer 回填；plan_update/reproject 可能自动接受 goal/done_when（有审批来源）或当前 plan 为新基线，必须保留事件；verify 限制为 pytest 形态；review tokens 在调用后记账，超限时该轮不应用；state 计数按 run_id 持久化；其他停止状态（review_blocked/decision/progress/rework 等）仍未接管；wip 分支未推送。
constraint: 不推送 wip 分支（等用户确认）；不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；默认 historian 8/2、reviewer auto 不改；真实模型实验不进入离线门禁；本轮不接执行前 HitlGate.require()、不启用真实并行子 agent/T10 台账、不自动改测试/外部工具/联网搜索、不做跨 run 长期授权；V11-T22 主条目保持未勾选，后续扩展需另立设计/真实证据。
-->

<!-- handoff
step: v11-t22-fullauto-decide-2027-01-02
progress: 在已推送的 wip/t22-fullauto-2027-01-02 上继续扩展 T22：受管停止状态新增 decision_review_needed（动作 resolve_decisions/stop）与 progress_review_needed（动作 accept_progress/stop）；交接文档加入 open decisions 的 id/title/question/options/recommendation/basis/impact/reversibility/mode/affected/rework 详情及新状态候选；validate_auto_decision 解析 choices；DecisionExecutor preflight 要求 choices 覆盖全部 open decisions、每个 choice 是合法 option id、任何 reversibility=irreversible 的开放决策禁止自动解决（必须 stop）；apply 通过 T15Driver.resolve_decision 逐项关闭决策或调用新增 T15Driver.accept_progress 重置进度基线。T15Driver.resolve_decision 增加 actor/source/approval，自动解决记录 source=t22_fullauto、actor 事件，ASK_QUEUE 用新 ask_queue.mark_resolution 标注“自动审查”，human 路径保持“人工回答”兼容；新增 decision.progress_accepted 事件与操作日志。修复 _run_impl 终态优先级：最后一步是未恢复的 decision/progress/review 等停止时不再被 all-done 覆盖为 completed。新增 4 条离线测试（decision 推荐/自动改选触发 rework/不可逆拒绝/progress accept），tests/test_t22_fullauto.py 合计 36 条，./run.sh 435 passed；docs/T22_FULLAUTO.md、README、README.en、CHANGELOG、TODO 同步。分支已推送；未做真实模型实验；未接管 review_blocked/human_review_needed/rework 等剩余停止状态。
decision: 继续采用“独立审查+主进程校验+既有接口+安全熔断”的扩展模式；decision_review_needed 必须一次覆盖全部 open decisions，非推荐选择继续沿用既有 rework/rollback 语义；reversibility=irreversible 的决策禁止自动解决，只能 stop 交人工；progress_review_needed 的 accept_progress 只重置进度检查点基线、与 headless 语义一致、不消费未到期 decisions；自动决策的 actor/source 记录为 t22_fullauto，并在 plan 事件、ASK_QUEUE、operation_log、journal、review 文件留来源；run() 终态以最后一步未恢复停止优先于 all-done。
why: decision/progress 是 driver 现有 DecisionQueue 已经结构化的停点，接入成本低且能验证自动来源与不可逆红线；progress 语义与 headless 一致，避免引入新的完成判定变化；终态修复防止任务已标 done 但仍有 open decision/progress 检查点时被误报 completed，保证停止状态诚实。
pitfall: 仍是离线 stub 验证，不是真实模型/T22 整体验收；不可逆判断依赖 DecisionRecord.reversibility 字段而非独立安全审计；resolve_decisions 选择非推荐选项会按既有 rework 语义重开任务并回滚源码，可能增加成本；accept_progress 不解决未到期 decisions，后续仍可能触发；review_blocked/human_review_needed/rework/failed 等停止状态仍未接管；full-auto 恢复仍只在 driver.run() 内生效；state/journal/review 计数按 run_id 持久化；wip 分支已推送但 main/tag 未动。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；默认 historian 8/2、reviewer auto 不改；真实模型实验不进入离线门禁；继续不接执行前 HitlGate.require()、不启用真实并行子 agent/T10 台账、不自动改测试/外部工具/联网搜索、不做跨 run 长期授权；V11-T22 主条目保持未勾选，剩余停止状态/执行前审批/并行委派需另立设计/测试/证据。
-->

仍后置、不在当前主线：T19 整体验收、T15 整体长程验收、T24 长期阈值校准
剩余（更多真实项目/压力窗口）、T15-F1/F2/F3、T31-b3、T31-c10；需要真实
项目/人工确认。

### 已完成的近期基线（不重复做）

- 离线门禁 `./run.sh`：**534 passed**（含文档链接检查）；T31-d 自有核心/去 vendor、T31-a1..a4 与
  T31-b1/b4 接线、T15-F5/F6 修复、D13/TTL 决策、v0.9 tag/README 已完成；
  T24-T7-BASE 默认基线已采样（8 步/16 observations/2 historian compactions）；
  T24-T7-PRESSURE 小窗口 pressure/reclaim/omitted probe 完成；
  T15-LONG-AC1 6 任务长验收 completed；T15-LONG-AC2 多 big-step 验收 completed；
  T15-LONG-AC3 人工审查/回滚/重启验收 completed；
  T15-LONG-AC4 10 任务真实 planner 长轨迹、T24-T7-LONG2 12 任务默认窗口轨迹 completed；
  T15-LONG-AC5 真实 O4 every-step + gates + SIGKILL 恢复 completed。
- V11-O4-INDEP（2027-01-01）：独立进程只读 reviewer 作为 opt-in 机制实现，
  T20 21-case 真实对比 61/63、假阳性 0/36、action 63/63；两条真实项目
  T4/T6 经修复后 auto/independent 均 PROCEED；默认仍是 `auto`。证据
  `acceptance/v11-o4-indep-2027-01-01/`、
  `acceptance/t20-21case-indep-2027-01-01/`、
  `acceptance/v11-o4-indep-recheck-2027-01-01/`。
- V11-T20-INDEP（2027-01-01）：未新增 holdout（R2 T2 保持移出），形成
  auto/model/independent 的 21-case 多轮波动报告；expected/主 corpus 不改，
  默认 reviewer 仍 `auto`。证据 `acceptance/t20-21case-indep-2027-01-01/`、
  `docs/T20_CHECKPOINT_QFP.md`。
- V11-T24-REAL2（2027-01-01）：补 agent-pap 6 任务 8/2 vs 4/2 重复、新阈值
  8/4/16/4/32/4，以及 agent-longrun 新 6 任务集与 24 archive entry 压力轨迹；
  默认 historian 8/2 不改。证据 `acceptance/t24-*2027-01-01/`。
- V11-T19-NATURAL（2027-01-01）：真实 fullruntime（real questioner/planner/
  executor + gates，reviewer off）构造 WARN→REVISE→HUMAN→reproject→恢复完整
  链；4/4 done、41 tests passed；构造链 3 WARN/1 REVISE/1 HUMAN；自然
  `agent-pap-six-final` 另有 1 个真实 WARN。证据
  `acceptance/t19-natural-2027-01-01/`。
- V11-T9-NATURAL（2027-01-01）：真实 agent-longrun `goal_drift.py` 任务上，
  真实 planner gap 自然触发第 2 轮 questioner；A1/A2 保留、最终 T1 refs
  A1/A2、executor 完成、19 tests passed。证据
  `acceptance/t9-natural-2027-01-01/`。
- V11-RUN-TOOL / V11-OBS-1（2027-01-01）：新增 `tools/run_real_project.py`
  （dry-run 重建快照工作区、`--real` 显式调用 T15 runtime）与只读
  `tools/run_summary.py`（plan/steps/cost/context/review/tests/failures，
  未知用量记 unknown）；测试 5 条。
- V11-OBS-RECEIPT（2027-01-01）：`run_receipt.py` 终态回执与幂等回填，
  driver `run` 返回前持久化；`source.history/final.patch` 变更摘要、trace_id
  与缺失用量；真实 --real 复跑 4/4 done、20 calls、weighted 4,359,509，
  回执 completed；证据 `acceptance/v11-run-tool-real-2027-01-01/`。
- V11-T22-FULLAUTO-MIN（2027-01-02，wip 分支已推送）：`t22_fullauto.py` /
  `t22_reviewer.py` / `docs/T22_FULLAUTO.md`；默认关闭、显式 opt-in；
  接管 `needs_clarification`/`revise_required`/`human_reproject_required`；
  交接文档→独立子进程无工具只读审查→主进程校验→既有 PlanStore/approval/
  driver 接口应用→继续；保留循环/审查预算/无进展/反馈/安全红线；未做
  执行前 HITL 接线、真实并行 subagent/T10、自动改测试/外部工具/联网搜索
  或真实模型验收。
- V11-T22-FULLAUTO-DECIDE（2027-01-02）：扩展接管
  `decision_review_needed`/`progress_review_needed`；新增
  `resolve_decisions`/`accept_progress`，自动解决决策记录
  actor/source=t22_fullauto，不可逆决策禁止自动解决；修复 `run()` 未恢复
  停止被 all-done 覆盖为 completed；新增 4 条测试，离线门禁 435 passed。
- T15 真实长任务稳定性修复（2026-12-30）：截断预算重试/半截响应不执行、
  方法/常量编辑、协议解析容错、观察提示与 `max_turns=12`、密钥边界/传输
  重试；agent-pap 6 任务、agent-longrun 4 任务真实轨迹完成；T24 真实 4 任务
  阈值采样完成，默认 8/2 保持。
- T20 reviewer 复核（2026-12-30）：修复 `finish_reason=length` 时输出预算
  重试；T20 R2 候选 model/auto 6x、QFP 主/tool suite 3x 复核完成；auto 主
  suite 与 model 同 prompt 路径，tool suite 预取提升；证据
  `acceptance/t20-r2-candidates/`、`acceptance/t20-qfp-recheck-2026-12-30/`。
- 已发布版本：`v0.9.5` tag `e20fc17`（333 passed）、`v0.9.6` tag `2f1e57e`
  （336 passed）；已有 tag 未移动。
- 真实模型证据：`acceptance/t31d_smoke/`、`acceptance/t31d_validation/`、
  `acceptance/t31d_wired_smoke/`、`acceptance/t31-f6-fix/`、
  `acceptance/t31-a4-t9-smoke/`、`acceptance/t24-t7-baseline/`、
  `acceptance/t24-t7-pressure/`、`acceptance/t24-t7-long2/`、
  `acceptance/t15-long-ac1/`、`acceptance/t15-long-ac2/`、
  `acceptance/t15-long-ac3/`、`acceptance/t15-long-ac4/`、
  `acceptance/t15-long-ac5/`、`acceptance/executor-system-ab/`、
  `acceptance/structured-output-ab/`、`acceptance/structured-output-ab-all/`、
  `acceptance/structured-output-ab-long/`、`acceptance/system-strategy-ab/`、
  `acceptance/report-format-ab/`、`acceptance/report-format-ab2/`、
  `acceptance/report-handoff-ab/`、`acceptance/report-handoff-exec/`、
  `acceptance/tool-calling-ab/`、`acceptance/dynamic-slot-ab/`、
  `acceptance/code-enforce-ab/`、`acceptance/planner-reviewer-ab/`、
  `acceptance/t15-r2-agent-pap/`、`acceptance/t15-agent-pap-long/`、
  `acceptance/t15-agent-longrun-long/`、`acceptance/t24-real-threshold/`、
  `acceptance/t24-threshold-pilot/`、
  `acceptance/t20-r2-candidates/`、`acceptance/t20-qfp-recheck-2026-12-30/`、
  `acceptance/error-candidates-review-2026-12-30/`、
  `acceptance/t15-stability-fixes-2026-12-30/`。
- 错误集 61 条：55 条已复核、23 条修正/加注（独立仓库 `fa6a189`），
  `T15-F5/F6/F7/F8` 已并入为 ERR-056..059（`c16481d`，见 **O5-F5F8**，
  审阅包 `acceptance/error-candidates-review-2026-12-27/`）；`T15-F9` 并入为
  ERR-060（`78f4387`，见 **O5-F9**，审阅包
  `acceptance/error-candidates-review-2026-12-27-t15-f9/`）；T15-F10 并入为
  ERR-061（`6ccc663`，见 **O5-F10**，审阅包
  `acceptance/error-candidates-review-2026-12-27-t15-f10/`）。

### 仍后置 / 边界

- T15 R2、T19/T20 整体验收、T15 整体长程验收、T24 完整阈值校准未宣称
  （已有 agent-longrun 快照 4 任务单次真实阈值采样，默认 8/2 保持）；
  T15-F1/F2/F3 deferred；T31-b3、T31-c10 仍待真实需求/数据确认。
- 新机制先补离线回归再接 `./run.sh`；真实模型/QFP/长任务不进入离线门禁。

## 规划模块复核（2027-01-02）

> 用户要求复核：初始提问→关键节点/验收划分、滑动窗口与“下一关键节点”的
> 中规划、关键节点 O4 审查与全量门禁、step 轻量门禁、提问机制与歧义节点
> 划分。设计记录见 [KEY_NODE_PLANNING.md](./KEY_NODE_PLANNING.md)。
> **2027-01-02 P0 已实现**：`OBS-RUNTIME-LOG`、`PLAN-NODE-1`、`PLAN-NODE-2`；
> 其余待做项仍按依赖优先级排列。

| ID | 待做 | 现状/问题 | 验收建议 |
|---|---|---|---|
| **PLAN-NODE-1** | 关键节点/规划框架持久化 | initial planner 的 `framework` / `key_nodes` 只在确认时展示，`T15Driver._plan_from_draft` 不写入 `Plan`；`Plan`/`ShortPlan` 均无 `key_nodes` 字段，恢复、重规划、O4、T22 交接都无法引用已批准关键节点。 | `plan.md` front matter 增加兼容的 key_nodes（id/描述/关联任务/验收），旧 plan 可读；prepare/confirm/恢复/重规划/T22 交接均保留；补回归测试。 |
| **PLAN-NODE-2** | 关键节点与验收要求的映射 | 目前只有全局 `done_when` + `Task.done_when`；无“每个关键节点至少一条验收判据、每个判据有任务覆盖”的校验；`key_nodes` 可为空或自由文本，任务验收可只覆盖部分全局判据。 | planner schema 增加 key_node id/验收引用/任务引用；`validate_plan` 或规划确认检查覆盖与空关键节点；缺失时进入提问/gaps 或拒绝确认；补测试。 |
| **PLAN-NODE-3** | 关键节点 O4 审查 + 全量门禁 | 当前 `review_mode=every_step` 对每个任务完成都跑 O4，但 `node_kind=key_node`、`layer=step`（轻量门禁）；`review_mode=milestone` 只在当前窗口全部任务完成时跑 O4 + 全量门禁；planner 的 `key_nodes` 完全不触发；改 goal/done_when/依赖图无 O4 触发（R6 已移除不可达声明）。 | 明确“关键节点”类型与触发点：节点完成时 milestone 层全量门禁→O4；普通任务保持轻量；若要审查计划变更需新增真实事件/节点而非恢复不可达声明；补协议/测试/受控证据。 |
| **PLAN-NODE-4** | “到下一关键节点”的中规划 | 中规划=每个大步骤一个计划；`replan` 只在当前任务窗口全部 done 或手动调用时发生；`big_step` 是自由文本，`ShortPlan` 无关键节点/迁移目标；窗口边界是任务集合而非关键节点；手动 replan 只禁 active，不检查 blocked/parked/pending 任务的替换。 | 定义下一关键节点的中规划输入/输出（目标、验收、交付点、剩余关键节点）；明确 replan 触发与未完成任务保留/替换规则；补 DAG/验收/恢复测试。 |
| **PLAN-WINDOW-1** | 滑动窗口上下文与任务校验 | `project_window` 只含 now/next(≤2)/blocked/parked/依赖；short planner prompt 给全部任务状态与证据（历史增长），未使用 key node/窗口摘要；新增任务的 title/verify/done_when/requirement_refs 主要靠 prompt 约束；跨多轮任务 id 冲突只在 replan 与 done id 比较。 | short planner 使用窗口投影 + 关键节点/近期证据摘要并限长；校验新任务 id/依赖/验收/需求引用；记录窗口边界/输入摘要事件；补长期窗口测试。 |
| **PLAN-WINDOW-2** | 重规划审批、范围漂移与递归上限 | short replan 保存 big_step/tasks/now/next 不需人类确认或 O4 审查；T19 只核对 done_when 映射，不检查任务范围/结构变化；无独立 replan 次数/递归深度上限（仅靠 max_steps）。 | 关键节点中规划可按配置经独立审查/确认；scope/任务大改留下可审计事件；增加 replan 次数/深度配置与熔断；补测试。 |
| **PLAN-ASK-1** | 初始提问机制与关键节点联动 | `run_initial_planning` 下一轮 questioner 只拿到 `draft.plan` 文本和 gaps；planner 下一轮也只拿 `draft.plan`，不接收结构化 framework/key_nodes/tasks；问题 `field` 是任意字符串，无分类/关键节点引用/去重；重复或近似问题可能新增多个 A 锚点；只有 max_rounds/max_questions，无总提问预算/子类型。 | questioner/planner 输入含结构化规划框架/关键节点/任务/gaps；问题增加 category/key_node_ref/合理 field 约束与重复检测；记录提问轮次/成本与停止原因；补测试。 |
| **PLAN-ASK-2** | 执行期澄清与 short-plan gap 的类型化 | `needs_clarification` 混合来源：缺需求锚点/锚点无定义/无 clarifier/回答不具体/short planner gaps 轮次耗尽；只靠 reason 文本区分；gap 与关键节点/验收无显式绑定；执行期澄清与 T22 自动假设都通过 REQUIREMENTS 文本共享。 | 引入 typed stop/gap 原因或结构化 gap（缺什么、影响哪个关键节点/任务/验收）；gaps 绑定关键节点/验收；T22 交接与自动决策按类型处理；补测试。 |
| **PLAN-GATE-1** | step 轻量关键门禁的筛选与空结果 | `select_gates(step)` 仅按 changed_paths 与 scope 匹配；`Gate` 无 key/轻量/tier 分类，cost/side_effect 不参与；manifest 无匹配 gate 时空 `LayerResult.passed=True`（可能静默通过）；无“step 只跑轻量关键门禁”的声明/校验。 | manifest 增加 gate 层/tier 或 key 标识；step 只允许轻量关键子集，全量只留 milestone/不可逆；无匹配 gate 的处理策略（fail 或显式 no_gate 记录）明确；补门禁测试。 |
| **PLAN-GATE-2** | irreversible 层与不可逆红线 | gate 层 `irreversible` 仅设置 `requires_review=True`，driver/runtime 从不调用；不可逆判断现在分散在 HITL R3、T22 DecisionRecord.reversibility、O4 触发（已收窄移除），未统一到执行前门禁/审查链。 | 明确不可逆动作触发点；在 O3 irreversible 层接全量门禁 + O4/人工（与 HITL/T22 去重）；不可逆立即 critical，只能立即独立审查或 human 决策，不能自动 resolve/等 3 个 batch；补协议/测试；不恢复无事件触发声明。 |
| **PLAN-DECISION-1** | O6 决策机制生产接线 | `DecisionRecord` 只有测试/acceptance 注入，`core.executor`/planner 不产出；`t15_runtime`/CLI 未暴露 `decision_reviewer`、`decision_batch_size`、`decision_step_limit`/`decision_artifact_limit`；`compute_basis_status` 未接 driver；`Task` 无 `assumes` 字段，假设依赖不可追溯。 | DecisionRecord 生产端（executor/planner）与 runtime/CLI 配置接线；按协议重算 basis、记录 assumes/受影响任务；端到端测试“批量/关键决策→人工或独立审查→改选 rework”；保持默认保守。 |
| **PLAN-AMBIG-1** | 歧义/决策节点分类与优先级文档 | A<n> 需求澄清、规划 gap、D<n> DecisionRecord、T19 WARN/REVISE/HUMAN、T22 stop 状态、HITL R0–R3、O4 review queue/review_failed、gate_failed/failed、protected approval 等边界分散；没有一张统一的“谁产生、何时问/记录/停机、谁审批、如何落盘”的分类与优先级表；存在 overlap（如 needs_clarification 子类、irreversible 同时在 DecisionRecord 与 HITL）。 | 增加歧义/决策分类与优先级表 + type/reason 字段；明确 A/D/T19/T22/HITL/O4 的边界与相互引用；各停止状态带稳定 reason type；补协议/测试，避免重复路由。 |
| **PLAN-AMBIG-2** | 歧义元定义落地：未知/授权/异常拆分与三视图 | 元定义已确认（2027-01-02）但尚未统一执行：未知/缺事实、边界/授权、观察缺口/恢复歧义仍混在若干 stop 与文本 reason 中；人工/子agent/门禁三视图没有共同结构化对象；HITL 仅 opt-in shadow、GATE-2 未接。 | 未知走澄清/观察；边界/授权独立门；异常拆观察缺口/恢复歧义；同一决策点生成结构化 `ambiguity/v1` 并派生三视图；不可逆立即 critical 且只能独立审查/人工，不能自动 resolve；明确与 T22/HITL/O4/DecisionGate 去重与路由优先级；补路由与拒绝自动解决测试。 |
| **OBS-RUNTIME-LOG** | 运行时统一日志：每次审查/门禁/本轮产物 | 审查结果分散在 `reviews/*.json`（仅 O4 审查点）、`t22_auto/reviews/`；HITL 在 `hitl/`；driver 的 step 门禁结果只在内存 `StepRecord`，无 reviewer/review 失败/step 门禁失败时退出码与输出尾部丢失；`source.history` 与 `run.receipt.json` 是分散/派生汇总，没有按轮次的产物新增/修改/删除结构化清单；`review_mode=every_step` 还会重复跑一次同层门禁。 | 默认开启 append-only JSONL（如 `runtime.events.jsonl`）：按 `run_id/round/plan_revision/task_id` 记录 `gate.run`（layer/command/exit/耗时/输出尾部/隔离/commit）、`review.run`（reviewer session/identity/verdict/findings 引用/归档路径）、`artifact.delta`（新增/修改/删除+hash+source.history/patch 引用）、成本/停止事件；限制大小、脱敏、只引用大产物；保留现有文件兼容，`run_summary`/receipt 可读取。 |

**P0 已实现（2027-01-02）**

- `OBS-RUNTIME-LOG`：新增 `runtime_log.py` 与默认开启的
  `runtime.events.jsonl`；`T15Driver` 记录 `round.start`/`artifact.delta`，
  driver step 与 O4 审查分别记录 `gate.run`/`review.run`，T22 独立 reviewer
  交叉记录 `review.run`；脱敏/限长/引用 `source.history` 与 `reviews/`；
  `run_summary` 与 `run.receipt.json` 增加 `runtime_log` 统计。
- `PLAN-NODE-1/2`：`plan_state` 增加 `KeyNode`、`Plan.key_nodes`、
  `Plan.current_key_node`、`Task.key_node_id`；front matter 持久化并校验
  覆盖/绑定/状态，`key_nodes` 进入 protected fields；initial planner 支持
  结构化 key_nodes（旧字符串列表保留显示兼容），short planner prompt 带
  关键节点信息，`replan` 将新任务绑定到关键节点，T22 交接展示关键节点，
  CLI 确认展示 key node→done_when→task 映射。
- 测试：`tests/test_runtime_log.py` 4 条、`tests/test_key_nodes.py` 8 条、
  T22 交叉日志 1 条；离线门禁 **448 passed**（无真实模型）。
- 仍未做：关键节点完成触发全量门禁+O4（`PLAN-NODE-3`）、step 门禁分层/
  去重（`PLAN-GATE-1`）、关键节点中规划推进（`PLAN-NODE-4`）、明确
  `PLAN-ASK-*`/`PLAN-WINDOW-*`/`PLAN-DECISION-1`。

**P1 已实现（2027-01-02）**

- `PLAN-GATE-1`：`Gate.step` 可把重门禁排除在 step 轻量子集之外，
  milestone/不可逆仍全量；`GateManifest.step_requires_gate` 支持 step
  无匹配 gate 时 fail，默认仍允许但 `LayerResult.required_missing` /
  runtime log `no_matching_gates` 显式记录；`every_step` 审查通过
  `gate_result` 复用 driver step 门禁，不再重复执行；route/payload 补测试。
- `PLAN-NODE-3`：`review_mode` 新增 `auto`/`key_node`（默认 `auto`：有
  key_nodes 用 key_node，否则保持 legacy every_step）；关键节点任务全部
  done 且 done_when 覆盖后跑 milestone 全量门禁 → O4（`trigger=key_node_done`，
  `node_kind=key_node`，新增真实 trigger 字段）；`PROCEED` 后标记节点 done、
  激活下一节点、更新 `current_key_node`，以 `approval=o4-review:<id>` 记录
  protected `key_nodes` 变更；无 reviewer 时只跑全量门禁并按 driver 来源推进；
  progress 的 `milestone_done` 在 key_nodes 计划中跟随关键节点完成。
- 测试补充：`tests/test_gate_adapter.py` 2 条、`tests/test_runtime_log.py`
  2 条、`tests/test_key_nodes.py` 1 条，checkpoint review 触发断言更新；
  `./run.sh` → **453 passed**（无真实模型）。
- 仍未做：`PLAN-NODE-4` 完整中规划推进、`PLAN-ASK-1/2`、
  `PLAN-WINDOW-1/2`、`PLAN-GATE-2`、`PLAN-DECISION-1`、HITL 执行前接线。

**P2 部分实现（2027-01-02）**

- `PLAN-NODE-4`：`ShortPlan` 新增顶层 `key_node_id` 与解析/prompt；中规划
  只能规划当前关键节点：顶层 id 或任务绑定到其他节点会被拒绝；任务
  `done_when` 必须属于当前节点，且新计划必须覆盖当前节点尚未覆盖的验收
  判据；`replan` 现在要求窗口任务全部 done（拒绝替换 pending/blocked/parked
  未完成任务），关键节点未全部完成且 short 返回空任务仍返回
  `needs_clarification`；关键节点计划下 `big_step` 由当前节点派生为
  `K<n>: <title>`，prepare/replan/推进统一，`validate_plan` 校验其归属；
  补短规划跨关键节点推进、拒绝未来节点/未覆盖判据、拒绝未完成任务、解析
  `key_node_id` 测试。`./run.sh` → **457 passed**。
- `PLAN-AMBIG-1`：新增 `ambiguity.py` 与
  [AMBIGUITY_DECISION_MAP.md](./AMBIGUITY_DECISION_MAP.md)，统一分类 A<n>
  需求澄清、短规划 gaps、D<n> DecisionRecord、T19 drift、T22 停点恢复、
  HITL R0–R3、O4 review、门禁/执行失败、预算/idle、protected 审批、发布门禁；
  `StepRecord` / `ReplanOutcome` / `RunResult` / `PrepareOutcome` /
  `PlanningResult` 增加稳定 `reason_type`，T22 交接与 journal 记录该字段；
  新增 `tests/test_ambiguity_map.py` 3 条与 T22 交接断言；`./run.sh` →
  **460 passed**。
- `PLAN-DECISION-1`（部分完成）：initial/short planner 支持顶层 `decisions`
  产出并在 prepare/replan 入 `DecisionQueue`/`decisions.json`
  （`decision.proposed`）；`Task.assumes` 持久化并接入 decision rework；
  driver 在 `run_step`/`replan` 前用 `compute_basis_status` 重算
  code/artifact/requirement/test 的 sha256 snapshot 与 decision 引用，记录
  `decision.basis_recomputed`；runtime/CLI 增加
  `decision_reviewer_model`/`decision_batch_size`/step/artifact 阈值参数，
  CLI `--decision-reviewer off|model` 默认 off；decision reviewer 遇到
  irreversible 决策拒绝自动解决。新增 `tests/test_decision_production.py`
  7 条、runtime/CLI 各 1 条，`./run.sh` → **469 passed**。
  **补**：`core.protocol` text DELTA 增加可选 `- decision: <JSON>`，JSON
  协议增加可选顶层 `decisions` 数组；runner 收集，executor 用
  `decision_from_dict` 校验/去重后写入 `StepOutcome.decisions`，非法记录
  `E_BAD_DECISION` fail-closed；prompt 加协议说明；新增 executor→driver
  队列/`decision_review_needed` 端到端测试；`./run.sh` → **502 passed**。
  **补**：basis observer 对 `kind=requirement` 解析
  `REQUIREMENTS.md#A<n>`（或 A 锚点），按 section SHA-256 snapshot 比对，
  缺失/变化/来源 STALE 返回 invalidated，无 snapshot 返回 unknown；新增
  requirement anchor basis 测试；`./run.sh` → **504 passed**。
  **补**：test 类型 basis 支持 `snapshot=pass` 时读取已完成任务
  `verify:PASS/FAIL` + `tests:` evidence，PASS→intact、FAIL→invalidated、
  缺失→unknown；`sha256:` snapshot 仍按测试文件哈希（变化→weakened）；
  新增 test basis 测试；`./run.sh` → **505 passed**。**仍缺**：test 语义
  依赖任务 evidence 约定，旧/外部证据仍可能 unknown。**补**：test basis
  兼容 `test-result:PASS/FAIL <paths>` evidence 与空白分隔的 `tests:` 路径；
  新增测试；`./run.sh` → **533 passed**。**补（pre-merge
  review）**：执行器产出的 decision id 与已有决策内容冲突时 fail-closed
  返回 failed（不冒泡 ValueError、不标 done）；同内容重复幂等跳过；非法
  rework 归入 `E_BAD_DECISION`；新增测试。
- **歧义元定义确认（2027-01-02）**：新增
  [AMBIGUITY_META_DEFINITION.md](./AMBIGUITY_META_DEFINITION.md)，确认统一
  元定义与三个拆分——跨边界操作独立为授权/边界门、缺事实走澄清/观察、
  状态异常拆观察缺口/恢复歧义；补充验收歧义、优先级冲突与三视图；确认
  `decision_batch_size=3` 按 open DecisionRecord 计数（不是关键节点），
  不可逆立即 critical（独立审查或人工，不能自动 resolve）；补不可逆即时
  critical 测试，`./run.sh` → **469 passed**。边界授权门/异常恢复的结构化
  实现仍待后续。
- `PLAN-AMBIG-2`（部分完成）：`ambiguity.py` 增加
  `AmbiguityCandidate`/`AmbiguityRecord`、`condition_class`、
  `route_ambiguity` 与 `human_view`/`subagent_view`/`gate_view`；校验候选
  ≥2 且可辩护、`safe_default` 只能是已有候选、跨边界/不可逆禁止
  `safe_default`；kind→unknown/authorization/ambiguity 与
  observe/authorization/human/review/assume 路由为纯 helper；新增
  `tests/test_ambiguity_meta.py` 4 条；新增 `ambiguity_from_decision` 投影，
  T22 交接的 open decisions 追加 gate 路由/`required_authority`/`safe_default`
  与 `subagent_view`，`resolve_decisions` 用 route guard 拒绝 route=human；
  `./run.sh` → **475 passed**。**仍缺**：未接入 driver 通用停点路由/HITL/O4，
  真实边界授权门与异常恢复事件仍待 `PLAN-GATE-2`/后续项。**补**：
  `StructuredGap` 类别增加 state_observation/state_recovery，T22
  GAP_STOP_ONLY 同步包含两者；补测试。
- `PLAN-GATE-2`（部分完成）：当存在 `reversibility=irreversible` 的开放
  决策时，driver 在保存任务完成前运行 `irreversible` 层全量门禁
  （runtime log `source=driver.irreversible`）；失败返回 `gate_failed`
  且不标记 done，通过后仍走人工/T22 且不自动 resolve；新增
  `test_irreversible_decision_runs_irreversible_gate_before_save`。
  **补**：checkpoint_review 增加真实可达 trigger `irreversible`；driver 在
  irreversible 门禁通过后、且未启用 T22 full_auto 时立即跑 O4
  （layer=irreversible、node_kind=irreversible_decision、
  trigger=irreversible），非 PROCEED 返回 review_blocked；T22 启用时
  跳过 driver O4 由 T22 独立 reviewer 去重；新增 O4 不可逆审查测试。
  **补**：`Worker`/`make_step_executor` 增加 authorize 回调；runtime 构造
  执行前 `HitlGate(mode="off")`，在 `file.write` 与 `command.verify`
  副作用前调用 `require`，默认 off 允许本地可逆写/测试、阻止 R3 硬红线；
  worker 单测覆盖授权失败不写/不跑测试。**补**：runtime/CLI 增加
  `hitl_mode`（off/shadow/ask/auto/full）、`hitl_resume`、
  `hitl_risk_reviewer_model`；执行前按模式 `require`，shadow 预记录放行；
  ask/auto/full pending/blocked 的 request_id 进入 executor 失败 note；
  auto/full 可用 no-tool risk reviewer 模型自动审批 R1/R2；人工
  `t15_human hitl-list/hitl-approve` 后用 `--hitl-mode ... --hitl-resume`
  复用同一 run/epoch；新增 runtime/CLI/executor 测试；`./run.sh` →
  **514 passed**。**补**：同进程交互审批——`hitl.make_operation_authorizer`
  pending 交给可选 approver，显式 true 才 approve 并重新 require；runtime
  `hitl_approver`；CLI `--hitl-interactive` 提示 y/N（需
  ask/auto/full，不能与 headless 同用）；拒绝/异常保留 request_id；新增
  测试；`./run.sh` → **516 passed**。**补**：新增 `irreversible.py` 统一
  不可逆信号（`IrreversibleSignal`、decision/operation 分类、collect）；
  HITL `classify_operation`、DecisionRecord.critical、driver 不可逆门禁/O4
  触发与 T22 resolve 守卫改用共享判断；operation 信号交给执行前 HITL，
  decision 信号交给 O3/O4/human，触发链不混用但来源口径统一；新增
  `tests/test_irreversible.py`；`./run.sh` → **518 passed**。**补**：
  O4 report `human_required=true` 即使 verdict=PROCEED，step/key-node
  两处也转入 `human_review_needed` 并加入 `review_queue`；
  `./run.sh` → **519 passed**。**补**：T22 SUPPORTED_STOP_STATES 增加
  human_review_needed/review_blocked，ACTION_BY_STOP 仅允许 stop；handoff
  增加根因与候选菜单；新增 parametrized 测试；`./run.sh` → **521 passed**。
  **补**：driver 检测 executor note 含 `HITL pending` 时返回
  `human_review_needed`（保留 request_id），不再落入普通 failed；新增
  测试；`./run.sh` → **522 passed**。**补**：T22 再增加 review_failed
  停点，ACTION_BY_STOP 仅 stop，handoff 增加失败重试提示；parametrized
  测试扩为三类；`./run.sh` → **523 passed**。**补**：T22 handoff 增加当前
  HITL pending/blocked 请求列表（id/status/risk/kind/reason + approve/resume
  提示）；同步 AMBIGUITY_DECISION_MAP/T22_FULLAUTO 到 8 stop/HITL 模式/
  executor decisions/release gate 已实现；release_gate 模板测试改用
  绝对路径；`./run.sh` → **524 passed**。**仍缺**：更多 O4/HITL 跨停点
  自动动作、真实模型验收。**补（pre-merge review）**：不可逆 O4 报告
  `human_required=true` 转 `human_review_needed`；`Worker` 的 file.write
  授权参数增加 `content_sha256`，批准绑定写入内容；同步
  T22_HITL/T22_FULLAUTO 文档；新增测试；`./run.sh` → **529 passed**。
  **补**：T22 handoff 增加 open review_queue 列表与 HITL params 摘要
  （path/command/content_sha256 等，经现有脱敏/截断）；补测试；
  `./run.sh` → **533 passed**。
- `PLAN-WINDOW-1`：`project_window` 增加 `window_task_ids`；short planner
  prompt 按窗口投影列出任务，窗口内仅保留最近 3 条 evidence，窗口外只给
  compact 摘要（最多 40 个，超出省略），requirements 限 12000 字符；
  `replan` 记录 `window.projected` 事件（now/next/window_task_ids/
  total_tasks/current_key_node）；新任务校验 id 非空/不重复、依赖走
  `validate_dag`、验收走 T19 已批准集合与关键节点覆盖、`requirement_refs`
  必须存在且已答（失败 `replan.requirements_missing`）；新增窗口摘要/
  裁限/需求校验测试；`./run.sh` → **477 passed**。当前 3/40/12000
  prompt 上限按用户确认保留（此前误删已恢复）；historian 8/2 未改，
  prompt 上限后续用真实实验再测再改。
- `PLAN-WINDOW-2`（完成）：新增可选 `replan_reviewer`（收到
  `ReplanReviewRequest`，支持 bool 或 approved/proceed/verdict 对象；拒绝/
  异常不保存并返回 needs_clarification）；新增 `max_replans`/
  `max_replan_streak` 配置（默认 None，超限返回 budget_exhausted）；每次
  replan 写 `replan.applied` 审计事件（old/new big_step、next、task ids、
  key_node、window_task_ids、replan_count、scope_changed、reviewed）和
  `replan.reviewed`/`replan.rejected`；runtime/CLI 暴露两个上限参数；
  成功 step 重置连续计数；新增 review/audit/limit/runtime/CLI 测试；
  `./run.sh` → **481 passed**。**补**：新增 `replan_reviewer.py`
  （no-tool 模型 reviewer）、runtime `replan_reviewer_model`、CLI
  `--replan-reviewer off|model`/`--replan-reviewer-model`；
  `replan.applied` 增加 `scope_diff`（added/removed tasks、big_step/
  key_node 变化、added refs/done_when）；成功 step 写 `replan.reset`，
  重启从 events 恢复 streak；新增模型 reviewer/scope/跨重启测试；
  `./run.sh` → **493 passed**。无已知阻塞项，后续可按真实数据增强
  scope 大改审批策略。
- `PLAN-ASK-1`（部分完成）：`Question` 增加 `category` 与
  `key_node_ref`（默认 unspecified；category 限定 goal/path/state/
  boundary/acceptance/priority/requirement/other/unspecified）；field
  限制为 1–80 字符单字段名；同轮同 field+规范化问题去重，已有
  REQUIREMENTS 同问题复用原 A 编号；分类/关键节点写入 REQUIREMENTS 与
  ASK_QUEUE；initial planning 向 questioner/planner 传结构化
  context（framework/key_nodes/tasks/gaps，兼容不接收 context 的旧回调），
  questioner/initial planner prompt 展示该上下文；新增元数据/去重/上下文
  测试；`./run.sh` → **485 passed**。**补**：`run_initial_planning` 支持
  `max_total_questions`（CLI `--max-total-questions`），超限返回 blocked
  `reason_type=question_budget`；**补**：预算按唯一问题（field+规范化
  question）计数，并排除已存在 REQUIREMENTS 同问题，避免重复/近似问题多计；
  新增测试；`./run.sh` → **503 passed**。**仍缺**：问题类别与 T22/执行期
  typed gap 的完整路由（ASK-2）。
- `PLAN-ASK-2`（部分完成）：新增 `StructuredGap`
  （text/category/key_node_ref/acceptance/task_id/source）；`PlanDraft`/
  `ShortPlan` 增加 `gap_details`，initial/short planner schema/prompt/解析
  支持 `gap_details`（无 gaps 时由 details 文本派生 gaps）；planning context
  带 `gap_details`；执行期 `needs_clarification` StepRecord 附带当前
  task/key_node/done_when 绑定的 gap，T22 handoff 展示结构化缺口；
  `ReplanOutcome.gap_details` 在 short gaps/澄清失败时保留；新增解析/上下文/
  交接测试；`./run.sh` → **487 passed**。**补**：T22
  `validate_auto_decision` 对 needs_clarification 的 boundary/state 缺口
  禁止 apply，只能 stop；`_run_impl` 把 replan gap_details 包装成
  StepRecord 交给 T22，`RunResult` 增加 gap_details；`./run.sh` → **489
  passed**。**补**：T22 `GAP_STOP_ONLY` 扩为
  boundary/state/goal/priority，这四类缺口只能 stop，不能自动 apply；
  requirement/path/acceptance/other/unspecified 继承既有动作白名单；
  更新测试，`./run.sh` → **511 passed**。
- 仍未做（P2）：HITL ask/auto/full 审批与交互、不可逆来源统一、
  driver/HITL/O4 通用运行时接线、真实模型 gap/决策生产质量验证。

### 复核修正（按当前代码再核对）

- `core.executor` 在无净文件改动时会返回 `ok=False`（`E_NO_DIFF`），所以“step 空门禁假绿”主要发生在 manifest 没有匹配 gate、或自定义 executor 绕过核心约束的场景；不是核心默认路径。
- `review_mode=every_step` 时曾出现 driver step 门禁与 `run_checkpoint_review` 内部门禁重复执行；P1 已通过 `gate_result` 复用解决。key_node 模式则是 step 轻量门禁 + 关键节点 milestone 全量门禁两种不同层，都会记录。
- R6/R7 已主动删除不可达 trigger；关键节点 O4、计划变更审查、irreversible 层接线都必须以新增真实事件/字段为前提，不能恢复旧声明。
- T22 在 wip 分支已接管 `decision_review_needed` / `progress_review_needed` 的 opt-in 停点恢复，但 O6 的生产决策产出、runtime/CLI 参数、basis 重算与 `assumes` 追溯仍未接；停点恢复与 O6 决策生产不是同一件事。
- 当前“step 轻量关键门禁”依赖 manifest scope 约定，不是代码强制的层级；关键节点验收/门禁语义要先补齐元数据，再改 driver/O4。

### 依赖与优先级（建议顺序）

| 优先级 | 项 | 依赖 | 说明 |
|---|---|---|---|
| P0 基础 | OBS-RUNTIME-LOG | 无 | 先有统一核查时间线，后续每项改动可被逐轮验证 |
| P0 基础 | PLAN-NODE-1 | 无 | 关键节点/框架持久化，是 NODE-2/3/4、ASK-1/2、WINDOW-* 的前置 |
| P0 基础 | PLAN-AMBIG-1 | 无（可与 NODE-1 并行） | 歧义/决策分类与 typed reason，是 ASK-2、GATE-2、DECISION-1 的前置 |
| P1 核心闭环 | PLAN-NODE-2 | PLAN-NODE-1 | 关键节点→验收要求映射与覆盖校验 |
| P1 核心闭环 | PLAN-GATE-1 | 无（建议在 NODE-3 前） | step 轻量门禁分层、空结果策略与重复门禁复用 |
| P1 核心闭环 | PLAN-NODE-3 | PLAN-NODE-1、PLAN-NODE-2、PLAN-GATE-1 | 关键节点全量门禁→O4；普通 step 保持轻量 |
| P1 核心闭环 | PLAN-DECISION-1 | PLAN-AMBIG-1、OBS-RUNTIME-LOG | O6 生产决策产出 + runtime/CLI 接线 + 人工/独立审查闭环 |
| P2 中规划与窗口 | PLAN-NODE-4 | PLAN-NODE-1、PLAN-NODE-2 | 下一关键节点的中规划边界与 replan 触发 |
| P2 中规划与窗口 | PLAN-ASK-1 | PLAN-NODE-1、PLAN-NODE-2 | 初始提问/再提问的结构化框架、分类、去重与预算 |
| P2 中规划与窗口 | PLAN-ASK-2 | PLAN-AMBIG-1、PLAN-NODE-2 | stop/gap typed reason 与关键节点/验收绑定 |
| P2 中规划与窗口 | PLAN-GATE-2 | PLAN-GATE-1、PLAN-AMBIG-1（后续 PLAN-DECISION-1） | irreversible 层与不可逆红线统一接线 |
| P2 中规划与窗口 | PLAN-AMBIG-2 | PLAN-AMBIG-1、PLAN-ASK-2、PLAN-GATE-2 | 元定义落地：未知/授权/异常拆分、三视图结构化、不可逆立即审查/人工 |
| P2 中规划与窗口 | PLAN-WINDOW-1 | PLAN-NODE-1、PLAN-ASK-1、OBS-RUNTIME-LOG | 窗口投影/上下文预算/新任务校验 |
| P2 中规划与窗口 | PLAN-WINDOW-2 | PLAN-NODE-4、PLAN-ASK-2、OBS-RUNTIME-LOG | 重规划审批、scope 漂移与递归上限 |

<!-- handoff
step: planning-p2-basis-test-2027-01-02
progress: 补齐 DECISION-1 test 类型 basis 语义：_observe_basis_ref 对 kind=test 解析 pytest/test 路径（支持 ::test 名）；snapshot=pass 时从已完成任务 evidence 的 verify:PASS/FAIL 与 tests: 列表匹配，PASS→intact、FAIL→invalidated、证据缺失→unknown；sha256 snapshot 仍比对测试文件哈希（变化→weakened）；新增 test basis PASS/FAIL 测试；./run.sh 505 passed（无真实模型）。
decision: test basis 仅把结构化任务 evidence 当作结果来源，不执行测试、不伪造 PASS；无证据保持 unknown；sha256 snapshot 保留旧文件哈希语义；未改协议/默认阈值。
why: 落实 DECISION_GATE_PROTOCOL 中“测试结果变化或失败 invalidated”，让 test basis 不再只有文件 snapshot；与 requirement basis 语义对齐。
pitfall: 依赖 executor/任务 evidence 的 “verify:PASS/FAIL” 与 “tests:” 格式；外部或旧证据可能 unknown；同一测试多个任务时取 plan 中最后一个匹配任务证据；离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-basis-requirement-2027-01-02
progress: 补 DECISION-1 basis requirement 语义：_observe_basis_ref 对 kind=requirement 解析 REQUIREMENTS.md#A<n>（也接受 A 锚点），读取 R.section/R.fields；REQUIREMENTS 缺失/锚点缺失/section 与 sha256 snapshot 不一致/来源 STALE 返回 invalidated；无 snapshot 返回 unknown；code/test/artifact 原逻辑保留；新增 requirement anchor 重算测试（intact→变化 invalidated→STALE invalidated）；./run.sh 504 passed（无真实模型）。
decision: requirement basis 用 section 文本 SHA-256 作为稳定快照，不把自然语言回答伪装成可自动验证；无 snapshot 保持 unknown；STALE 直接 invalidated；未改 DecisionRecord 结构/协议，不引入默认阈值。
why: 落实 DECISION_GATE_PROTOCOL 中“requirement 段落 hash 变化/answer STALE → invalidated”，让决策依据重算能真实覆盖需求锚点，而非只支持 code 文件快照。
pitfall: snapshot 由生产端提供，旧 DecisionRecord 无 snapshot 会保持 unknown；section hash 对文本格式变化敏感；test 类型仍只做文件/快照或 unknown，未解析测试结果；离线 stub 验证。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-ask-budget-precise-2027-01-02
progress: 收尾 ASK-1 预算精确化：抽出 workflow.clarify.question_key；planning_loop 先用 REQUIREMENTS.md 已有 A 锚点的 field/question 建立已见集合，再按 field+规范化 question 去重本轮/跨轮问题，只把新的唯一问题计入 max_total_questions；重复/已有问题不再多计预算；新增唯一问题预算测试；./run.sh 503 passed（无真实模型）。
decision: 预算按实际新问题（field+规范化 question）计数，而不是原始问题条数；已有 REQUIREMENTS 相同问题视为已计；仍保留旧 questioner/planner 回调签名兼容；不改变 max_questions 每轮上限语义。
why: 避免 questioner 重复/近似问题或重复读 REQUIREMENTS 时提前耗尽总预算，同时不放松总提问量控制；为 ASK-1 收尾。
pitfall: 问题预算仍不解析预算是否会因无效/非法问题被拒后重问而退回；已有 REQUIREMENTS 去重只按 field+question 文本，不比较 options/default；问题类别路由仍只部分接线；所有测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-decision1-executor-2027-01-02
progress: 补齐 PLAN-DECISION-1 的执行期生产端：text DELTA 支持可选 `- decision: <JSON>`，JSON 协议支持可选顶层 decisions 数组；Response/Result 透传 decisions；core.executor 用 decision_from_dict 校验/去重并写入 StepOutcome.decisions，非法记录返回 ok=false/E_BAD_DECISION；protocol hints/JSON schema 增加说明；新增 text/JSON 协议、executor 产出/拒绝、executor→driver 队列端到端测试；./run.sh 502 passed（无真实模型）。
decision: 执行器只产出标准 DecisionRecord JSON（id/title/question/options/recommendation 等），校验交给 decision_from_dict，非法 fail-closed 不提交完成；不修改已有 text/JSON 写操作语法，只增加可选 decisions 通道；不默认开启 reviewer/不自动 resolve；driver 既有队列/审查/rework/不可逆保护继续消费。
why: 让执行阶段产生的方向/验收/范围决策可追溯进入 O6 队列，补齐 planner 之外的第二个生产端；保持旧执行器输出契约和默认保守行为。
pitfall: 模型可能不主动产出 decisions 或写得过多，仍依赖 prompt 约束；invalid decision 时文件可能已改动但 step 标记失败（driver 不会标记 done，但源码副作用需由用户/回滚处理）；basis observer 仍仅 snapshot hash；未做真实模型验收。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；WINDOW-1 3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-gate2-hitl-precheck-2027-01-02
progress: 继续补齐 GATE-2 的 HITL 执行前第一切片：Worker 增加 authorize 回调并在 file.write/command.verify 副作用前调用；make_step_executor 透传 authorize；runtime 构造 HitlGate(mode="off")，默认允许本地可逆写/测试、阻止 R3 硬红线（denylist/未知命令/外部副作用等），hitl_shadow 后置影子记录保持独立；新增 Worker 写入/verify 未授权不产生副作用测试；./run.sh 496 passed（无真实模型）。
decision: 执行前先接 off 模式的硬红线预检，不默认打开 ask/auto/full（避免没有交互/审批答案时把所有操作卡死）；不改变 hitl_shadow 语义；实际审批模式/交互与不可逆来源统一留后续；authorize 由 runtime 通过 HitlGate.require 代理，主进程 fail-closed。
why: 让 HITL 从“后置 shadow 观察”推进到真实副作用前校验，默认安全且不破坏现有写/测试；保留既有 hitl_shadow 与 op 日志/证据契约。
pitfall: 仍是 off 模式预检，只阻止 R3；ask/auto/full 审批与人工答案未接；不可逆判断仍靠 DecisionRecord/T22/O4 与 HITL R3 各自保护，尚未统一来源；authorize 在 Worker 层，不覆盖 core 之外的外部工具；测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-gate2-o4-irreversible-2027-01-02
progress: 继续 P2，补齐 GATE-2 的 O4 部分：checkpoint_review.ReviewTriggerInput 增加真实可达 trigger irreversible（开放 irreversible DecisionRecord 事件）；driver 在 irreversible 层门禁通过后、且 full_auto 未启用时立即调用 run_checkpoint_review（layer=irreversible、node_kind=irreversible_decision、trigger=irreversible、gate_result 复用），非 PROCEED 返回 review_blocked；T22 full_auto 启用时跳过 driver O4 避免与 T22 独立 reviewer 重复；新增 O4 不可逆审查测试，./run.sh 494 passed（无真实模型）。
decision: irreversible 触发通过真实开放不可逆 DecisionRecord 产生，不再是无事件声明；O4 与 T22 去重：无 T22 时 driver 立即 O4，有 T22 时交 T22 独立 reviewer；即使 O4 PROCEED 仍只能停 human/T22，不自动 resolve；HITL 执行前接线仍未做。
why: 满足“不可逆立即 critical、独立审查或 human”的设计，同时避免同一不可逆决策被 driver O4 与 T22 双审；为后续 HITL/真实不可逆操作来源统一留下真实入口。
pitfall: O4 不可逆审查只在 full_auto 未启用时执行；HITL 仍 opt-in shadow，执行前真实操作触发与不可逆来源统一未完成；O4 reviewer 是否理解 irreversible_decision 语义仍取决于 reviewer prompt/证据；all tests offline stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限保留。
-->

<!-- handoff
step: planning-p2-window2-complete-2027-01-02
progress: 按计划收尾 WINDOW-2：新增 replan_reviewer.py（no-tool 模型 reviewer，严格 approved/reason JSON）；runtime 增加 replan_reviewer_model；CLI 增加 --replan-reviewer off|model 与 --replan-reviewer-model；replan.applied 增加 scope_diff（added/removed tasks、big_step/key_node 变化、added requirement_refs/done_when）；成功 step 写 replan.reset，T15Driver 初始化从 plan events 恢复 _replan_streak，跨重启连续上限可用；新增模型 reviewer/scope diff/跨重启 streak/runtime/CLI 测试；./run.sh 493 passed（无真实模型）。
decision: WINDOW-2 以“可选独立 replan reviewer + 显式上限配置 + 审计 scope_diff + 事件恢复 streak”完成；reviewer 模型结果仅给 approved/reason，主进程仍负责 gate/计划校验；默认 off/None 保持旧行为；不新增未验证默认阈值。
why: 补齐之前标记的 WINDOW-2 剩余项，让中规划审查/递归熔断/scope 变更在真实 CLI 可用且跨重启可审计，同时保持默认保守。
pitfall: scope_diff 为结构化任务/字段差异，不等于全语义 scope diff；replan reviewer 只有 approve/reject + reason，无更细审批策略；模型 reviewer 仍离线 stub 验证；WINDOW-1 prompt 上限 3/40/12000 按用户要求保留，historian 8/2 未改；replan.reset 会新增 plan 事件但只在有 streak 时写。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；后续 ASK-2/GATE-2/DECISION-1 继续，发布前做 REL-GATE-1。
-->

<!-- handoff
step: planning-p2-ask-remaining-2027-01-02
progress: 继续收尾 ASK：run_initial_planning 增加 max_total_questions，超过预算在 clarify 前 blocked（reason_type=question_budget），CLI 暴露 --max-total-questions；T22 validate_auto_decision 增加 gap_details 参数，对 needs_clarification 的 boundary/state 结构缺口禁止 apply、只能 stop；_run_impl 将 replan 的 gap_details 包装为 StepRecord 交给 T22，RunResult 增加 gap_details；新增总预算与 boundary gap 守卫测试；./run.sh 489 passed（无真实模型）。
decision: ASK 收尾优先做可验证的“预算阻断”和“边界/状态缺口不得自动处理”；gap 类别只对 boundary/state 设强制 stop，其余类别沿用既有 T22 动作表，避免引入未验证的自动动作；预算按每轮原始问题数累计，精确去重计数留后续，不和 historian 8/2 或 prompt 3/40/12000 混用。
why: 落实 ASK-1/ASK-2 尚未闭环的总提问预算与 typed gap 到 T22 的守卫，同时保持旧接口/动作表兼容；让 short-plan gap 信息能到达 T22 交接。
pitfall: 预算按原始问题计数，重复问题可能被多计；T22 只对 boundary/state 阻断，其他 gap 类别未差异化；RunResult.gap_details 只在部分停止路径填充；prompt 3/40/12000 与 historian 8/2 仍分开；所有测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；3/40/12000 prompt 上限按用户要求保留。
-->

<!-- handoff
step: planning-p2-ask2-2027-01-02
progress: 继续 P2，落地 PLAN-ASK-2 的结构化 gap 部分：ambiguity.py 增加 StructuredGap（text/category/key_node_ref/acceptance/task_id/source，校验类别与绑定 id）；PlanDraft/ShortPlan 增 gap_details；initial/short planner schema/prompt/解析支持 gap_details（缺少 gaps 文本时由 details 派生）；planning context 带 gap_details；driver 执行期 needs_clarification 返回带 task/key_node/acceptance 的结构化 gap；T22 handoff 展示结构化缺口；ReplanOutcome.gap_details 保留 short gaps/澄清失败；新增 planner gap 解析/T22 handoff/执行期 gap 测试；./run.sh 487 passed（无真实模型）。
decision: ASK-2 先固定结构化 gap 数据形状并接入初始/中规划上下文、执行期 needs_clarification 与 T22 交接；保留旧 gaps 字符串兼容；不因 gap 类别新增未验证的自动动作，T22 仍按既有 stop/action 表工作，gap 类别先作为审查/路由元数据。
why: 把“缺什么、影响哪个任务/关键节点/验收”显式结构化，减少文本 reason 依赖；为后续按 gap 类型路由 T22/自动决策提供基础，同时不破坏旧 planner/测试。
pitfall: T22 auto decision 目前仍未按 gap category 分支（只展示和记录）；short-plan gap 在 RunResult 层仍未完整传递到 T22 handoff；总提问预算仍未实现；StructuredGap 的 key_node_ref/task_id 只做格式校验，不检查是否真实存在；所有测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；WINDOW-1 3/40/12000 prompt 上限按用户要求保留，后续真实实验再校准。
-->

<!-- handoff
step: planning-p2-ask1-2027-01-02
progress: 继续 P2，落地 PLAN-ASK-1 主要部分：workflow.clarify.Question 增加 category/key_node_ref（默认 unspecified）；parse_questions 校验 category 白名单、key_node_ref 字符、field 为 1–80 单字段名，同轮按 field+规范化问题去重，已有 REQUIREMENTS 同问题复用原 A 编号；分类/关键节点写入 REQUIREMENTS 与 ASK_QUEUE，answers 带 metadata；planning_loop 构造 framework/key_nodes/tasks/gaps 结构化 context，通过可选 context 关键字传给 questioner/planner（旧回调签名兼容），initial planner/questioner prompt 展示结构化上下文；questioner system schema 增加 category/key_node_ref；新增 metadata/去重/context 测试，./run.sh 485 passed（无真实模型）。
decision: ASK-1 先落问题元数据与结构化规划上下文，保持旧回调签名兼容；category 采用元定义场景+requirement/other/unspecified 白名单，不强制所有旧问题立即分类（缺失默认 unspecified）；同问题复用已存在 A 编号而非新增锚点；总提问预算与 typed gap/T22 路由留给 ASK-2，不把未验证提问预算设默认。
why: 让 questioner/planner 能看到上一轮结构化框架/关键节点/任务/gaps，减少问题重复和自由文本歧义；category/key_node_ref 为后续 ASK-2 typed gap 与 T22 交接按类型路由提供稳定元数据。
pitfall: questioner 的 category/key_node_ref 只是提示与校验，当前 T22/执行期路由还未按类别做区别处理；已有问题若新元数据不同不覆盖旧段；同轮去重按规范化 question+field，近似但不同问题仍可能并存；total question budget 未实现；prompt 结构化上下文仍可能较大（未设上限）；所有测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；WINDOW-1 3/40/12000 prompt 上限保留，后续再测再改。
-->

<!-- handoff
step: planning-p2-window2-2027-01-02
progress: 误回滚已纠正：用户说明应恢复被删的 WINDOW-1 prompt 阈值而不是撤销 TODO；已 revert 7d2f31b 恢复 planner_adapter 的 evidence 3/窗口外 40/requirements 12000 与对应测试/文档，historian 8/2 仍未改。继续完成 PLAN-WINDOW-2：T15Driver 增加 ReplanReviewRequest、可选 replan_reviewer（bool 或 approved/proceed/verdict 对象，拒绝/异常不保存返回 needs_clarification）、max_replans/max_replan_streak（默认 None，超限 budget_exhausted）；replan 写 replan.applied 审计事件（old/new big_step/next/task ids/key_node/window ids/replan_count/scope_changed/reviewed）及 reviewed/rejected 事件；成功 step 重置 streak；runtime/CLI 暴露 max_replans/max_replan_streak；新增 review/audit/limit/runtime/CLI 测试；./run.sh 481 passed（无真实模型）。
decision: 恢复 WINDOW-1 prompt 上限（不再默认删除），historian 8/2 与 prompt 层阈值分开记录；WINDOW-2 采用“可选 replan_reviewer hook + 显式配置上限”而不新增未经验证默认阈值；scope/任务变化通过 replan.applied 审计事件留痕，不把未验证审批策略设默认。
why: 用户明确要保留被删的 prompt 阈值并继续按待办做；WINDOW-2 需要可配置审查、scope 审计与独立递归熔断，但默认保持保守且不覆盖既有行为。
pitfall: replan_reviewer 仅 runtime callable，CLI 尚无模型 reviewer builder；scope_changed 仅比较 big_step/current_key_node，不是全量语义 scope diff；max_replan_streak 仅内存不跨重启；WINDOW-1 的 3/40/12000 仍无实验依据，按用户要求保留、后续再测再改；测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；以后修改 prompt 阈值需真实实验记录。
-->

<!-- handoff
step: planning-p2-window1-2027-01-02
progress: 继续 P2，实现 PLAN-WINDOW-1：plan_state.project_window 增加 window_task_ids；short planner prompt 按窗口投影列任务，窗口内仅保留最近 3 条 evidence，窗口外只给 compact 摘要（最多 40 个，超出省略），requirements 限 12000 字符；replan 记录 window.projected 事件（now/next/window_task_ids/total_tasks/current_key_node）；新任务校验 id 非空/不重复、依赖仍走 validate_dag、验收购 T19 approved 与关键节点覆盖、requirement_refs 必须存在且已答（失败 replan.requirements_missing）；新增 tests/test_plan_state.py 断言、tests/test_planner_adapter.py 窗口摘要/裁限、tests/test_t15_driver.py 窗口事件/未回答需求拒绝；./run.sh 477 passed（无真实模型）。
decision: WINDOW-1 先收紧 short planner 输入与窗口边界：窗口内保留近期证据用于决策，窗口外只保留 id/status/evidence 数量摘要，避免历史无限增长；通过 window.projected 事件留审计；不改变 project_window 的 now/next/blocked/parked/deps 语义，不新增审批/限流（留 WINDOW-2）。
why: 让中规划在长任务上看到足够的窗口上下文而不被全部历史 evidence 撑爆，同时拒绝引用未回答问题或非法任务 id 的提案，降低后续 replan 漂移与无效执行。
pitfall: prompt 仍包含完整 window JSON（selected tasks 的 field 较多）与 key_nodes；窗口外任务只给摘要可能让 planner 不了解旧证据细节（有意限制）；title/verify 未新增硬校验（仍需后续 WINDOW-2/planner 校验）；window.projected 事件会改变旧事件流文本；所有测试离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；不改变窗口 now/next/blocked/parked/deps 语义；后续 WINDOW-2 负责重规划审批/递归上限。
-->

<!-- handoff
step: planning-p2-ambig2-t22-gate2-2027-01-02
progress: 继续 P2：ambiguity.py 增加 ambiguity_from_decision（DecisionRecord→AmbiguityRecord 纯投影）；T22 handoff 的 open decisions 追加 gate route/required_authority/safe_default 与 subagent_view（异常 fail-soft 行内记录）；T22 resolve_decisions 用 route_ambiguity 守卫（route=human 拒绝自动解决，配合既有无 reviewer/不可逆检查）；driver 在保存任务完成前发现任意 open reversibility=irreversible 决策时运行 irreversible 层全量门禁（runtime log source=driver.irreversible，失败返回 gate_failed 且不标 done，通过后仍走人工/T22 不自动 resolve）；新增 DecisionRecord→歧义视图测试、T22 handoff 结构化视图断言、不可逆门禁测试；./run.sh 475 passed（无真实模型）。仍缺通用 driver/HITL/O4 结构化路由、边界授权门真实事件、O4/独立审查闭环与真实不可逆来源。
decision: 结构化歧义先接入 T22 交接/决策校验这一真实消费方，保持纯投影与 fail-soft；不可逆门禁只以 DecisionRecord.reversibility 这一真实来源触发，不造新 trigger；通过门禁不等于自动解决，仍交人工/T22；门禁失败 fail closed（任务不标 done）但保留已产生的决策到队列。GATE-2 只做第一切片，不宣称 O4/不可逆红线全链路完成。
why: 让用户确认的歧义三视图/路由在 T22 停点真实生效，同时以不可逆决策包为入口把 O3 irreversible 层接进 driver 主路径；避免不可逆决策在门禁前被自动处理，并为后续 HITL/O4 去重留下统一入口。
pitfall: T22 handoff 增加 subagent_view 会增大交接内容（已限长/截断），旧证据文本可能变化；route guard 目前仍以 irreversible/reversibility 为主要依据，boundary 真实决策来源未接；irreversible gate 运行时 changed_paths 取当前产物+历史 decision_artifacts，失败时任务保持未完成但决策已持久化；O4 未对 irreversible 层单独触发；HITL 仍只有 opt-in shadow；所有测试离线 stub，无真实模型验收。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；后续 GATE-2 必须补真实不可逆操作来源并与 HITL/T22 去重，不能恢复无事件 trigger，不把 not_run 当通过。
-->

<!-- handoff
step: planning-p2-ambig2-structured-2027-01-02
progress: 继续 P2，落地 PLAN-AMBIG-2 的结构化部分：ambiguity.py 增加 AmbiguityCandidate/AmbiguityRecord（kind/decision_point/question/candidates>=2/impact/reversibility/required_authority/blocking/safe_default/evidence_refs/stop_status/reason_type）、condition_class、route_ambiguity、human_view/subagent_view/gate_view；校验候选可辩护、safe_default 必须存在且跨边界/不可逆不能设置、缺省 reason_type 由 stop_status 推导；新增 tests/test_ambiguity_meta.py 3 条（三视图、unknown/authorization/human/review/assume 路由、非法形状拒绝），/run.sh 472 passed（无真实模型）。尚未把结构化对象接入 driver/T22/HITL/O4 运行时，也未实现真实边界授权门/异常恢复事件。
decision: PLAN-AMBIG-2 先落机器可读对象和三视图派生，保持纯 helper、不新增运行时统一路由器；边界/授权门与异常恢复接线留给 GATE-2/后续，避免在没有真实事件来源时造不可达 trigger；所有视图从同一记录派生，human 用业务语言、subagent 用有界决策包、gate 用结构化条件。
why: 让已确认的歧义元定义/拆分从文档变成可验证的数据结构与路由口径，后续 T22/HITL/O4/DecisionGate 复用同一对象，避免各自重新定义歧义或把未知/授权/异常混在一起。
pitfall: 当前只是 schema/纯 helper，未接入运行时，不能引用为生产已执行；route_ambiguity 是策略辅助，不代表 driver 已按它停机；边界授权门、异常恢复事件、三视图实际渲染接线仍待 GATE-2/后续；不可逆仍依赖 DecisionRecord/T22 现有保护；所有测试为离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；后续接线必须从真实事件触发、不能把 not_run 当通过、不可逆/边界不能自动假设。
-->

<!-- handoff
step: ambiguity-meta-todo-2027-01-02
progress: 用户追问元定义确认是否记入待做；已在 docs/TODO.md 规划复核表新增 PLAN-AMBIG-2（歧义元定义落地：未知/授权/异常拆分、三视图结构化 ambiguity/v1、不可逆立即 critical 只能独立审查/人工、不能自动 resolve），补依赖优先级（依赖 AMBIG-1/ASK-2/GATE-2），并在 PLAN-GATE-2 验收中明确“不可逆立即 critical、只能立即独立审查或 human、不能自动 resolve、不等 3 个 batch”；未改代码/行为，离线门禁仍 469 passed。
decision: 把已确认的元定义/拆分/不可逆口径作为后续实现项显式记入待做，不把已确认的设计文档当成已完成的运行时实现；PLAN-AMBIG-2 与 GATE-2/ASK-2 协同，避免与 HITL/T22/O4/DecisionGate 重复路由。
why: 防止确认过的元定义只停留在进度说明/文档，后续实现缺少独立 ID、验收标准与依赖；明确不可逆“立即审查或 human、不批量等待、不自动 resolve”的口径。
pitfall: 当前只是 TODO，未知/授权/异常拆分、三视图结构化、边界授权门和异常恢复门尚未实现；不可逆即时 critical 目前依赖 DecisionRecord.reversibility 与 T22/decision_reviewer 保护，HITL/GATE-2 执行前层未统一；不要在本轮引用为功能已完成。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；后续实现 GATE-2/AMBIG-2 必须接真实事件/来源，不恢复不可达 trigger，不把 not_run 默认当通过。
-->

<!-- handoff
step: ambiguity-meta-batch-2027-01-02
progress: 按用户确认落盘歧义元定义与批次口径：新增 docs/AMBIGUITY_META_DEFINITION.md（元定义三必要条件；歧义/未知/授权/异常区分；跨边界操作独立授权门、缺事实归澄清/观察、状态异常拆观察缺口/恢复歧义；目标/路径/状态/边界/验收/优先级场景；人工/子agent/门禁三视图）；更新 AMBIGUITY_DECISION_MAP、DECISION_GATE_PROTOCOL、README/README.en/CHANGELOG/TODO；明确 decision_batch_size=3 统计 open DecisionRecord 而非 key node，critical 优先、不可逆立即 critical（独立审查或人工；自动 decision_reviewer 拒绝 resolve）；T22 每次停点独立审查、max_cycles=3 只是循环上限、handoff 至少 3 选项不是节点计数、O4 每个关键节点即审；补不可逆即时 critical 测试 1 条，./run.sh 469 passed（无真实模型）。
decision: 歧义元定义以“明确决策点 + 已批准目标/约束/证据/授权 + >=2 可辩护候选 + 无唯一可审计选择 + 实质后果”为准；跨边界/授权与异常恢复不混入歧义；决策批量为现有 DecisionGate batch_size=3（open DecisionRecord），不可逆不等批次立即 critical；自动 reviewer 只能建议不能替用户批准不可逆/跨边界。文档先固定分类与命名，不新增运行时统一路由器。
why: 回应用户确认的 1/2/3 拆分与“三个”规则，纠正把 batch=3 记成 key node 数、把 T22 每次审查记成累计 3 的误解；让后续 GATE-2/ASK/WINDOW/DECISION 复用同一分类口径。
pitfall: 本文与分类表是约定/索引，边界授权门和异常恢复结构化门禁尚未实现；不可逆即时 critical 目前依赖 DecisionRecord.reversibility 与 T22/decision_reviewer 保护，HITL/GATE-2 执行前层未统一；T22 交接/复核最终只能 stop，不是独立审批；所有测试为离线 stub，无真实模型验收。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；后续 GATE-2 必须接真实不可逆来源并与 HITL/T22 去重，不恢复无事件 trigger。
-->

<!-- handoff
step: planning-p2-decision1-2027-01-02
progress: 按用户要求继续 P2，落地 PLAN-DECISION-1 的主要闭环（部分完成）：initial/short planner schema/prompt/解析支持顶层 decisions（DecisionRecord 数组，含 options/recommendation/basis 等），PlanDraft/ShortPlan 带 decisions，prepare/replan 入 DecisionQueue、写 decisions.json 并记录 decision.proposed；Task 新增 assumes: (D<n>,) 并持久化/渲染，decision_rework 将 assumes 指向的任务及下游纳入返工；driver 在 run_step/replan 前用 compute_basis_status 重算 basis（code/artifact/requirement/test 的 sha256 snapshot、decision 引用状态、checkable=false unknown），变化记录 decision.basis_recomputed；新增 decision_reviewer.py（no-tool 模型 reviewer，严格 JSON 答案校验），runtime/CLI 暴露 decision_reviewer_model、decision_batch_size、decision_step_limit/artifact_limit，CLI --decision-reviewer off|model（默认 off，均保守）；任何 decision_reviewer 对包内 irreversible 决策拒绝自动解决并返回 decision_review_needed/progress_review_needed；决策自动来源记录 source=decision_reviewer 而非 user。新增 tests/test_decision_production.py 6 条、runtime/CLI 各 1 条，小测试 46 passed，完整 ./run.sh 468 passed（无真实模型）。仍未接 core.executor text 协议决策生产端；basis 仅 snapshot hash；main/v1.1 tag 未动。
decision: DECISION-1 先打通“planner 产出→队列/落盘→runtime/CLI 配置→独立 reviewer→不可逆保护→改选 rework→assumes 追溯→basis 重算”的可用闭环；默认 review off/阈值关闭，保持保守；CLI model reviewer 仅对非不可逆决策给选项建议，不可逆仍交人工/T22；source 标明 decision_reviewer，区别于 user；未强行改 core.executor text 协议，以免破坏既有执行器输出契约。
why: 让 O6 决策在真实初始/中规划中产生并可从 plan 任务假设追溯，同时给 runtime/CLI 一个可控入口；basis 重算和不可逆拦截补上审计与安全边界，为后续 GATE-2 提供真实事件来源。
pitfall: 当前 executor 仍不产出 DecisionRecord（只 planner 生产），真实执行器侧的决策还需后续协议扩展；model decision reviewer 解析/重试并记录回退，但仍是离线 stub 验证，未真实模型验收；basis observer 仅支持 snapshot hash，requirement 锚点/测试语义未解析；自动决策来源变更可能影响旧日志对比；任务 assumes 只校验 D<n> 格式，不校验决策 id 是否在队列；不可逆保护依赖 DecisionRecord.reversibility，尚未统一到 HITL/GATE-2 的执行前层。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；后续 GATE-2 需要真实不可逆动作来源且与 HITL/T22 去重，不能恢复无事件 trigger；不改默认 historian 8/2、reviewer auto。
-->

<!-- handoff
step: planning-p2-ambig1-2027-01-02
progress: 按用户要求继续 P2，完成 PLAN-AMBIG-1 的小步落地：新增 ambiguity.py（STEP/REPLAN/PLANNING/PREPARE/RUN 稳定 reason_type 映射与 helper）及 docs/AMBIGUITY_DECISION_MAP.md（A<n>、短规划 gaps、D<n>、T19、T22、HITL、O4、门禁/执行失败、预算/idle、protected 审批、REL-GATE-1 分类与同一 run_step 路由顺序）；给 StepRecord/ReplanOutcome/RunResult/PrepareOutcome/PlanningResult 增加 reason_type（默认映射，支持显式覆盖；PrepareOutcome 位置参数兼容）；PlanningResult 具体分支显式 clarify_failed/planner_invalid/plan_gaps_remain/planner_empty_plan/plan_not_confirmed；T22 交接/cycle.start journal 增加 reason_type（record 为 None 时 fallback status）；新增 tests/test_ambiguity_map.py 3 条并补 T22 handoff 断言；按用户要求已跑小测试（4 passed）和随后完整 ./run.sh（460 passed，无真实模型）。
decision: AMBIG-1 先落“统一分类表 + 稳定 reason_type 字段”，不把文本 reason 当机器可路由依据；D<n> DecisionRecord 生产端仍留给 PLAN-DECISION-1，GATE-2 仍等真实不可逆事件来源；HITL R3/protected 审批/T22 不可自动越过的边界继续保留；发布门禁 REL-GATE-1 仍是独立发布流程，不混入运行期停止状态。
why: 先给现有停止路径一个稳定索引，T22/O4/Decision/门禁/审批之间的边界可查、可测试，避免后续 DECISION-1/GATE-2 再造重复路由或不可达 trigger。
pitfall: reason_type 目前主要按 status 映射，部分同类状态（如 gate_failed 的 step/key node）共享类型；T22 无 record 时用 status fallback；A<n>/D<n> 的结构化生产绑定（ASK-1/2、DECISION-1）尚未实现；分类表是约定与索引，不是运行时统一路由器；本次 T22 journal 新字段可能改变既有证据文本，但离线门禁通过。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；真实模型实验不进入离线门禁；后续 PLAN-DECISION-1 必须补真实生产端与 runtime 接线，GATE-2 不恢复无事件 trigger。
-->

<!-- handoff
step: planning-p2-node4-midplanning-2027-01-02
progress: 按用户指示继续 P2，完成 PLAN-NODE-4：ShortPlan 增加顶层 key_node_id（schema/prompt/解析），replan 只允许当前关键节点中规划：顶层 key_node_id 或 task.key_node_id 指向其他节点、task.done_when 不属于当前节点均返回 needs_clarification；short plan 必须覆盖当前关键节点尚未覆盖的 done_when；replan 之前只禁 active，现要求所有任务 done（拒绝 pending/blocked/parked 未完成任务替换）；关键节点计划下 big_step 由当前关键节点派生为 “K<n>: <title>”，prepare 持久化/replan/关键节点推进统一，validate_plan 校验归属；补 tests/test_key_nodes.py 4 条（跨关键节点中规划+统一 big_step、拒绝未完成任务、拒绝未来节点/未覆盖判据、解析 key_node_id）并更新 prepare big_step 断言；docs/KEY_NODE_PLANNING.md、TODO、README/README.en、CHANGELOG 同步；./run.sh 457 passed（无真实模型，main/v1.1 tag 未动）。
decision: 中规划边界定在当前关键节点：replan 只做当前节点的执行计划切片，big_step 是当前关键节点标签而非独立自由文本；未完成任务不允许被 replan 静默替换，必须先把窗口跑完；关键节点完成后的下一节点中规划通过 replan 触发；不改变验收判据（仍走 T19 approved done_when 与关键节点覆盖校验）；本条只做 NODE-4，不宣称 P2 全部完成。
why: 解决长规划关键节点与中规划 big_step 两条平行线的问题，确保下一个大步骤永远绑定当前关键节点、计划覆盖该节点验收判据，并防止手动 replan 丢弃未完成任务；维护 old plan/review_mode 兼容。
pitfall: 初始 plan 仍可能预置未来关键节点任务（validate_plan 未禁止），driver 只会调度当前节点任务；中规划 big_step 格式固定为 K<n>: title，旧自由文本在重规划/推进时会被覆盖；未完成任务 replan 由显式 DriverError 拒绝，调用方需先完成或明确处理；GATE-2/AMBIG/ASK/WINDOW/DECISION-1 仍未实现；测试均为离线 stub。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；后续 P2 继续，不绕过关键节点验收与审批记录。
-->

<!-- handoff
step: planning-p1-gate-key-node-review-2027-01-02
progress: 开始并完成 P1：gate_adapter 增加 Gate.step（False 的重门禁不进入 step 子集，milestone/不可逆仍全量）、GateManifest.step_requires_gate（step 空匹配时 LayerResult.required_missing 失败，默认允许但 runtime log 记录 no_matching_gates）、LayerResult.empty/required_missing；checkpoint_review.run_checkpoint_review 增加 gate_result 复用参数，driver every_step 审查复用 driver step 门禁不再重复跑；review_triggers 增加真实可达 key_node_done；driver 增加 review_mode auto/every_step/milestone/key_node（默认 auto：有 key_nodes 用 key_node，否则保持 legacy every_step），key_node 模式在当前关键节点任务全 done 且 done_when 覆盖后跑 milestone 全量门禁→O4（node_kind=key_node、trigger=key_node_done），PROCEED 后标记节点 done、激活下一节点、更新 current_key_node，key_nodes protected 变更以 approval=o4-review:<review_id> 记录（无 reviewer 用 driver:key_node_done:<id>:<rev>），非 PROCEED/门禁失败走 review_blocked/review_failed/gate_failed；progress milestone_done 在 key_nodes 计划中跟随关键节点完成；replan 在 key_nodes 未全部完成且 short 返回空任务时返回 needs_clarification；run_step/run/CLI 使用 is_plan_complete 避免关键节点未完成误报完成；runtime/CLI 默认 review_mode=auto（CLI 增加 auto/key_node，step 循环未完成关键节点时提示用 --run/--max-steps）。新增/更新 tests/test_gate_adapter.py 2 条、tests/test_runtime_log.py 2 条、tests/test_key_nodes.py 1 条、checkpoint review 触发断言；docs/KEY_NODE_PLANNING.md、README、README.en、CHANGELOG、TODO 同步；./run.sh 453 passed（无真实模型）。
decision: P1 只实现 step 轻量门禁分层/空匹配策略/门禁复用与关键节点全量门禁→O4→推进；Gate.step 只控制 step 子集，milestone/不可逆保持全量；step_requires_gate 默认 false 保持兼容但显式记录 no_matching_gates；auto 模式在 legacy plan 上保持 every_step，只有 key_nodes plan 启用 key_node；key node_done 作为新增真实 trigger，不恢复其他 R6/R7 删除的 trigger；key_nodes 仍是 protected，自动推进带 O4/driver 审批来源。
why: 回应用户“关键节点跑全量门禁+子agent审查、step 跑轻量关键门禁”的设计；复用 step gate 避免 every_step 重复执行；key_node 完成边界与审批来源使关键节点成为可审计的验收/推进单位；旧 plan/review_mode 行为保持兼容，避免破坏既有证据与测试。
pitfall: 当前只实现了关键节点完成→审查→推进，尚未把下一关键节点中规划绑定到 short planner 输出 big_step/key_node_id（PLAN-NODE-4），也未禁止未来关键节点预置未完成任务；key_node 无 reviewer 时仍会推进（记录 driver 审批来源），不是强制人类批准；O4 非 PROCEED 的 REVERT 仍只回滚当前任务源码，未整节点回滚；key_node_done 为新触发字段，历史 R6/R7 evidence 文件不改；runtime log 的 key_node gate 记录 source=driver.key_node，O4 review 记录 source=o4.review；测试均为离线 stub，无真实模型验证。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；不恢复 R6/R7 已删除的不可达 trigger；后续 P2 继续补 NODE-4/ASK/WINDOW/GATE-2/DECISION-1，不绕过关键节点与审批记录。
-->

<!-- handoff
step: planning-p0-key-nodes-runtime-log-2027-01-02
progress: 按用户确认开始 P0 实现：新增 runtime_log.py（append-only runtime.events.jsonl，runtime-log-v1；记录 round.start/artifact.delta/gate.run/review.run；脱敏/限长/引用 source.history 与 reviews；fail-soft），T15Driver 默认开启并记录 executor 产物新增/修改/删除+sha256、driver step 与 O4 gate/review（checkpoint_review observer），T22 独立 reviewer 交叉写 review.run，run_summary/run.receipt 增加 runtime_log 统计；plan_state 新增 KeyNode/Plan.key_nodes/current_key_node/Task.key_node_id 并校验覆盖/绑定/状态，key_nodes 进入 protected fields；planner_adapter 支持结构化 key_nodes（旧字符串列表兼容显示）、task.key_node_id、current_key_node 校验；planning_loop PlanDraft 增加 key_node_specs/current_key_node；T15Driver._plan_from_draft 持久化并绑定，short planner prompt 展示关键节点，replan 绑定 short tasks，T15 确认界面与 T22 交接展示关键节点；新增 docs/KEY_NODE_PLANNING.md、tests/test_runtime_log.py 4 条、tests/test_key_nodes.py 8 条、T22 交叉日志 1 条；离线门禁 448 passed（无真实模型）。
decision: P0 只做用户确认的关键节点模型/验收映射持久化与运行时统一日志，不做关键节点完成触发全量门禁/O4（PLAN-NODE-3）、step 门禁分层与去重（PLAN-GATE-1）、完整中规划推进（PLAN-NODE-4）；旧 plan 没有 key_nodes 时按空值兼容，旧字符串 key_nodes 只保留展示不自动生成持久化节点；运行时日志默认开启但 fail-soft，记录引用不复制大产物；O4/T22/step 门禁全部进入统一日志（every_step 的重复 gate 如实记录两次，待 GATE-1 处理）。
why: 关键节点持久化与验收映射是长程规划/中规划统一的底座；运行时日志让每轮产物、门禁和子 agent 审查可核查并暴露现有重复门禁；保持旧夹具与 accepted A/B/C 兼容，避免在 P0 就改变执行/审查语义。
pitfall: 旧字符串 key_nodes 与旧 PlanDraft 不会生成持久化节点，只有新结构化 planner 输出生效；key_nodes 受 PlanStore 审批保护，后续关键节点状态推进需要走 approval；short replan 绑定只按 current/done_when 唯一匹配，尚未实现关键节点切换/全量门禁；every_step 仍重复跑同层 gate；runtime.events.jsonl 默认会多一个运行产物文件；没有真实模型验证，也无法证明所有下游工具都消费 runtime_log。
constraint: 不改/移动已有 tag、不 force-push、不改 main/v1.1；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；真实模型实验不进入离线门禁；后续 P1 必须补协议/测试/受控证据，不恢复 R6/R7 已删除的不可达 trigger。
-->

<!-- handoff
step: planning-module-review-prioritized-2027-01-02
progress: 按用户要求复核已记录规划检查项并补充运行时日志待做：修正“step 空门禁假绿”只适用于 manifest 无匹配 gate/自定义 executor（核心 executor 无净改动会 E_NO_DIFF）；发现 review_mode=every_step 下 driver 与 O4 会重复跑同层 step 门禁；确认 R6/R7 已删除不可达 trigger，关键节点/计划变更/irreversible 层需新增真实事件；确认 T22 停点恢复不等于 O6 决策生产接线。新增 OBS-RUNTIME-LOG（审查/门禁/本轮产物统一 append-only JSONL，默认开启、脱敏、限长、引用现有归档），并给出依赖优先级：P0=OBS-RUNTIME-LOG、PLAN-NODE-1、PLAN-AMBIG-1；P1=PLAN-NODE-2、PLAN-GATE-1、PLAN-NODE-3、PLAN-DECISION-1；P2=PLAN-NODE-4、PLAN-ASK-1/2、PLAN-GATE-2、PLAN-WINDOW-1/2。本轮未改代码/默认。
decision: 不把规划复核做成一次全面重写；先用 P0 的运行时日志、关键节点持久化、歧义分类打基础，再按依赖推进关键节点验收/全量门禁和 O6 决策生产接线；P1/P2 的顺序可随真实需求调整，但不得绕过关键节点持久化与 typed reason 前置。
why: 统一日志能给出每轮 gate/review/artifact 的核查时间线；关键节点持久化与验收映射是用户记忆中的原设计落点；先分类歧义/决策边界可避免 A/D/T19/T22/HITL/O4 重复或互相覆盖；按依赖排期避免在缺少真实事件时恢复不可达 trigger。
pitfall: 运行时日志不要复制完整源码/提示词/大输出，避免泄密与体积膨胀；OBS-RUNTIME-LOG 落地前 step/review 证据仍有缺口；review_mode=every_step 的重复门禁在日志中会显现但未去重；核心 executor 的 E_NO_DIFF 不能与自定义 executor 混淆；T22 只接管部分停点，不替代 O6 生产决策；本轮仅更新 TODO，未新增测试，当前 435 passed 为上一功能提交状态。
constraint: 不宣称规划模块已完善或真实模型验收；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；不移动已有 tag、不改 main/v1.1；真实模型实验不进入离线门禁；后续每项实现需补协议/测试/受控证据。
-->

<!-- handoff
step: planning-module-review-2027-01-02
progress: 按用户要求复核规划链路并新增 TODO 段“规划模块复核（2027-01-02）”，只记发现不改实现：初始 planner 的 framework/key_nodes 未持久化且不触发后续中规划/O4；Plan/ShortPlan 无 key_nodes；关键节点与验收无映射/覆盖校验；review_mode=every_step 的 key_node 审查用 step 层门禁，milestone 才全量；replan 以任务窗口而非关键节点为边界且无独立审批/递归上限；short planner prompt 给全量历史任务、初始 questioner/planner 下一轮只拿 plan 文本；needs_clarification/short-plan gaps 无类型化原因；step 门禁只按 scope 匹配且空结果静默通过，irreversible 层未接；DecisionRecord 无生产产出、runtime/CLI 未接 decision_reviewer/批次与进度参数、basis 重算与 assumes 追溯未接；歧义/决策分类无统一表。记录 PLAN-NODE-1..4、PLAN-WINDOW-1/2、PLAN-ASK-1/2、PLAN-GATE-1/2、PLAN-DECISION-1、PLAN-AMBIG-1；本轮未改代码/默认。当前分支 wip/t22-fullauto-2027-01-02 已推送，离线门禁上次 435 passed。
decision: 本轮只落待做与 handoff，不擅自改规划/审查/歧义逻辑；优先把“关键节点持久化+验收映射+关键节点全量门禁→O4”作为后续设计核心，再考虑窗口上下文、replan 审批和 DecisionRecord 生产接线；歧义分类先文档化/typed reason，再决定是否改状态机。
why: 用户回忆的关键节点/中规划/O4 全量门禁/step 轻量门禁确实是原设计，但当前实现只保留了任务窗口与 milestone 触发；先记录缺口和验收建议，避免在未确认优先级前改动核心规划/门禁语义。
pitfall: 现有 R6 故意移除不可达 trigger，不能为了“支持关键节点”恢复无真实事件的声明；key_nodes 当前只是初始确认展示文本；step 层空 gate 结果可能假绿（核心 executor 无净改动会失败，但自定义 executor 仍可绕过）；DecisionRecord 生产端未接前，批次/关键决策人工流程在真实 CLI 不会自然发生；本轮没有新增测试/证据，435 passed 是上一功能提交的状态。
constraint: 不宣称规划模块已完善或真实模型验收；不改 accepted A/B/C、T20 expected、v_lean 686B、O4 正本；不改默认 historian 8/2、reviewer auto；不移动已有 tag、不改 main/v1.1；真实模型实验不进入离线门禁；后续实现需另补协议/测试/受控证据。
-->

## 可能的待做项（未确认，2026-12-21）

以下项不进入当前推荐路径；需要真实项目/协议确认后再决定做或删。

| ID | 事项 | 说明 |
|---|---|---|
| **T15-R6** | **O4 key-node triggers 接线** | ✅ 2027-01-01：范围收窄为 marked_done/milestone；其余无 T15 事件的条件已从 API/协议删除；证据 `acceptance/v11-t15-r6-r7-2027-01-01/`。 |
| **T15-R7** | **DecisionGate milestone/budget 触发接线** | ✅ 2027-01-01：配置 progress 验收时由 driver 传入 milestone_done/budget_exhausted；不重复触发、不消费 pending_not_due；证据同上。 |

<!-- handoff
step: t31-workflow-move-plan
progress: 按用户要求只整理待做，未开始搬运。新增 T31：先搬 T9 澄清栈（questioner/clarify/requirements + claims/store/config/code_anchors），再搬 T7 上下文栈（context/context_policy/pressure/historian + progress），第三点质量与审查（T13/T14 reviews/reviews_query/inspect；T20/T21 qfp/golden）先记录后评估，最后替换 pap 核心 compiler/llm/runner/executor/envelope/HINT；T15 R2 继续暂缓。
decision: 只把“为 T15/T9/T7 新增的模块”作为第一批搬移候选；T13/T14/T20/T21 只记录评估；compiler/runner/executor 等核心不能靠搬模块解决。
why: 用户需要先看清哪些依赖是原 pap 为长程新增、哪些是原核心设计；先整理待做避免未审清就继续改。
pitfall: T31 尚未开始代码搬运；当前 vendor/agent-pap 仍保留；T15 R2 暂缓；T31-a/T31-b 的依赖闭包已在 TODO 记录，后续做时不要一次拆太大。
constraint: 先不开始做；不改 accepted 夹具；不改 v_lean/默认 system；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: todo-reorg-err036-candidate
progress: 按用户要求整理待办：将 ERR-036 对应的 T15-R6（O4 key-node triggers 接线）和 T15-R7（DecisionGate milestone/budget 接线）从“长程可用性待办”移到“可能的待做项（未确认，2026-12-21）”，明确不阻塞主线；重写“当前推荐路径”为：1) 保持 agent-longrun/error-dataset 离线门禁；2) 真实项目前补 T15-F4 一键复跑并用真实项目数据校准 T24；3) 待确认再做 T15-R6/R7；4) T20/T19 保持边界不宣称整体通过；5) T22 条件明确后再做，T10 最后。
decision: T15-R6/T15-R7 先记为可能的待做项，不在没有真实项目需求确认前投入接线；需要时再补集成测试并接入 agent-longrun/run.sh。
decision: 当前优先真实项目验证/一键复跑（T15-F4）和阈值数据收集（T24），而不是继续增加未验证的分档机制。
why: ERR-036 是协议声明与 driver 接线缺口，但是否需要这些 trigger 取决于真实长任务/项目需求；先建立门禁和真实数据反馈，避免继续在没有数据时猜范围。
pitfall: T15-R6/T15-R7 仍是 ERR-036 Open，门禁当前不覆盖；T15-F4 仍缺一键真实任务复跑脚本；T24 仍是长期未开始；不能把候选表当成已承诺实现。
constraint: 不宣称 T15/T19/T20 整体验收通过；不改 accepted 夹具；默认门禁不跑真实模型/QFP/长任务；T22/T10 仍在后。
-->

## T20 下一步（2026-12-20）

在 T20 稳定前不进入工具型 reviewer。

| ID | 事项 | 说明 |
|---|---|---|
| **T20-N1** | **冻结真实 holdout 标签** | ✅ 2026-12-20：B 保留 `correctness`（人工复核已接受修复并把 `peak_surcharge` 旧口径登记为 T15-F3）；C 拆成 before（`test-evidence`）/after（无 finding）；依据归档审查与人工复核，不按模型输出改 expected。见 `docs/T20_CHECKPOINT_QFP.md`。 |
| **T20-N2** | **补 evidence paths** | ✅ 2026-12-20：`ReviewRequest`/`run_checkpoint_review` 加只读 `evidence_paths`；model reviewer 分区展示 changed source、测试/验证证据和 gate 输出；T15 driver 从 `task.verify`/`done_when`/`title` 推导存在的测试文件；QFP 真实 case 补测试夹具；未提供测试文件不直接报 test-evidence。 |
| **T20-N3** | **校准 prompt** | ✅ 2026-12-20：范围内 minor 即使 PROCEED 也报；门禁 fail 即使没有测试文件也报 test-evidence；提供测试文件且覆盖判据时不报；无 claim/decision 输入不误报；实现不符优先 correctness；可直接定位的 minor 口径不一致不计 ASK_ME。 |
| **T20-N4** | **重跑 QFP** | ✅ 2026-12-20：12 cases（8 合成 + 4 真实，C 拆 before/after）× repeats=3，真实 36 trials 全指标通过；holdout 24/24，真实 holdout 12/12；expected 未按模型输出修改。 |
| **T20-N5** | **扩真实语料/工具型 reviewer** | N5a/N5b/N5c 已完成：真实 holdout 扩到 10 case（A/B/C 的 T1/T2/T3，C 拆 before/after），18-case 默认 model 真实 54/54；N5d 工具型只读 reviewer 已实现并评估（53/54，opt-in，未替换默认）；T19/T10 继续后置。 |

<!-- handoff
step: T20-next-actions
progress: 当前 agent-longrun 104 passed；checkpoint QFP 11-case（8 合成 + 3 真实 holdout）真实 33 trials 为 29/33：FP 0/15、检出 14/18、action 33/33、holdout 17/21。合成 8-case 全过；真实 B 的 peak_surcharge minor 仅 1/3 命中，真实 C 的 test-evidence 3/3 漏报。T20 尚未通过。待做已登记为 T20-N1..N5：先冻结 B/C 标签、给 O4/QFP 加只读 evidence paths、校准 minor/claim/test-evidence prompt，再重跑 QFP；T20 稳定后才接工具型 reviewer。
decision: B 的 peak_surcharge 仍按 correctness minor 预期；C 必须拆成补测试前（test-evidence）和补测试后（无 finding），不能继续用旧标签。
decision: reviewer 必须能看测试证据；ReviewRequest 增加只读 evidence paths；不能把“测试文件没提供”当成测试缺失。
decision: 不把 expected 改成模型当前输出；holdout 的失败保留，先人工确认标签再调 prompt。
why: 合成 8-case 全过但真实 holdout 漏 minor，说明还缺真实证据和标签校准；工具型 reviewer 会放大错误的审查，所以先稳定 T20。
pitfall: C 后补 (6,2) 测试使旧 test-evidence 标签可能过时；B 的 minor 是否必须报告需人工确认；QFP 真实调用尚未计入 cost ledger；T15-F4 只把 3 个源文件放进 acceptance/real，完整夹具/脚本仍在 /tmp。
constraint: 不宣称 T20 通过；T20 未稳定前不做工具型 reviewer、T19 或 T10。
-->

<!-- handoff
step: T20-evidence-paths-label-split
progress: 整体 review 了 T20 产物并完成 N1–N4：B 保留 correctness 预期（依据归档审查与人工复核 deferred T15-F3）；C 拆成 before-test（test-evidence）与 after-test（无 finding）；新增只读 evidence_paths 贯通 ReviewRequest/run_checkpoint_review/model reviewer/T15 driver/QFP，真实 holdout 测试文件已入 acceptance/real/tests；修正 prompt 的 4000 字符声明、补 minor/门禁 fail/测试证据/verdict 校准。最终 12-case × repeats=3 真实 36 trials 全指标通过：FP 0/18、检出 18/18、action 36/36；holdout 24/24，真实 holdout 12/12；项目 tests 109 passed。
decision: expected 只来自归档审查与人工复核记录，不按当前模型输出修改；B 仍以 correctness 检查 reviewer 能否报出范围内 minor，verdict 预期 PROCEED。
decision: 真实 C 必须拆 before/after，不能继续用“最终源码 + 6 passed + test-evidence”的旧混合标签；before 测试夹具按归档报告 F1 还原并在 acceptance/real/README.md 标明来源。
decision: 只读 evidence_paths 与 changed_paths 分开送入 reviewer prompt；model reviewer 不把未提供测试文件当测试缺失，但门禁 fail 本身就是 test-evidence 证据。
decision: T20 整体不宣称通过；当前真实 holdout 只有 4 个 case，下一步仍是 N5 扩真实 plan/diff 语料后再接工具型 reviewer。
why: 只有让 reviewer 看到测试断言和门禁证据，才能区分真实性漏报与题面缺失；C 的旧标签与最终 gate 6 passed 矛盾，必须用 before/after 校准；只按模型输出改 expected 会失去 Q-FP 门禁意义。
pitfall: C-before 测试文件是还原样本，原文件未保留；QFP 真实调用仍未计入 cost ledger；QFP 不度量 finding severity；仓库根 pytest 会收集 vendor/agent-pap 测试，项目测试用 pytest tests；QFP 每次真实运行成本较高且模型非确定性仍在。
constraint: 不宣称 T20 整体通过；不把 expected 改成模型当前输出；T20-N5 未做前不做工具型 reviewer，T19/T10 继续后置；不改 agent-pap llm 入口。
-->

## T20-N5 拆分（2026-12-20 登记）

顺序固定为：先固定夹具并补 QFP 成本记录，再扩真实 holdout 语料；
真实 holdout 稳定后才评估工具型只读 reviewer。

| ID | 事项 | 说明/状态 |
|---|---|---|
| **T20-N5a** | **完整 A/B/C 夹具入库**（并入 T15-F4） | ✅ 2026-12-20：accepted 运行产物已入 `acceptance/runs/`（a/b/c：plan、events、decisions、gates、reviews、run.log、源码、测试；排除缓存与空 `app.db`），附 `MANIFEST.sha256`、`README.md` 与 `reproduce_initial.py`（从 agent-pap 金标/step_run 重建初始失败工作区）。原始历史启动命令未单独保存；一键复跑由 T15-F4 的 `rerun_real.py` 提供。 |
| **T20-N5b** | **QFP 真实调用计入 cost ledger** | ✅ 2026-12-20：`review_qfp.py` 经 `make_qfp_reviewer` 用 `tracked_call` 记账，component=`qfp_reviewer`、phase=`qfp`；默认 `qfp-cost.jsonl`（gitignore），支持 `--cost-file/--run-id`；文本/JSON 输出成本摘要。顺带修复 `CostLedger.summary()` 默认未按 run_id 过滤的旧缺陷。最终 54 trials 实际 55 calls（1 次校验重试）、tokens_in=148690、tokens_out=72767、elapsed_ms=304049.7、errors=0。 |
| **T20-N5c** | **扩真实 holdout 语料** | ✅ 2026-12-20：真实 holdout 从 4 扩到 10 case（A/B/C 的 T1/T2，加上此前 A/B T3 与 C T3 before/after）；夹具已同步 `acceptance/real/`；标签基于人工接受的最终运行/plan/测试，不按模型输出改。首轮 18-case 51/54（A T2 3/3 报非法状态码 600–999 理论边界），补 prompt 后最终 54/54，holdout 42/42。 |
| **T20-N5d** | **工具型只读 reviewer** | ✅ 评估完成（2026-12-20）：新增 `tool_reviewer_adapter.py`，提供限域只读 list_files/read_file/search 与隔离副本 run_check（pytest），工具轮次/调用数有上限，最终报告仍走 `validate_review_report` fail-closed；QFP/runtime/CLI 支持 `--reviewer tool`。工具型 18-case QFP 53/54（B T3 1 次漏报、B 单独复测 5/5），默认仍保留 model reviewer（54/54）；详见 `docs/TOOL_REVIEWER_EVALUATION.md`。 |

<!-- handoff
step: T20-n5-split-registered
progress: 用户要求先登记后续推荐再开始做。已在 TODO 登记 T20-N5a..N5d：完整夹具入库（并入 T15-F4）、QFP 真实调用记账、扩真实 holdout 语料到 ≥8-10 case、最后评估工具型只读 reviewer。T15-F4 现状：QFP holdout 所需源码/测试已入 acceptance/real/，完整 A/B/C 运行目录仍在 /tmp/t15-acceptance（a4/b/c 为 accepted 版本，另有 a/a2/a3 旧尝试）。
decision: 下一步先从 N5a 开始，把 a4/b/c accepted 运行产物固定进仓库；真实 holdout 只有 4 case，N5c 暂不接工具型 reviewer。
why: 完整夹具是复跑 QFP/审查器和后续扩语料的共同基础；/tmp 会被清理，先固定才能防止证据丢失。
pitfall: /tmp/t15-acceptance 里还有 a/a2/a3 旧尝试，不能把旧尝试当 accepted 夹具；仓库内已有 acceptance/real/src、acceptance/real/tests 与本次将新增的 acceptance/runs 需避免重复/不一致；生成脚本目前未在 /tmp 找到，若确实未保留要在 README 标明缺口。
constraint: 不把旧尝试 a/a2/a3 混入 accepted 夹具；不把 expected 改成模型输出；T20 整体仍不宣称通过；N5d 工具型 reviewer 及 T19/T10 继续后置。
-->

<!-- handoff
step: T20-n5a-fixtures-archived
progress: 完成 N5a：把 /tmp/t15-acceptance 的 accepted 运行目录 a4/b/c 复制为 acceptance/runs/a、b、c（排除 __pycache__/.pytest_cache/pyc 和空 app.db），保留 plan/plan.events/plan.history/decisions.json/gates.yaml/run.log/reviews/task.txt/src/tests；生成 MANIFEST.sha256（62+ 文件，含 README 与重建脚本）并在 README 记录来源、排除项、人工复核事实、校验命令和初始/最终测试计数（初始 A 5 failed/25 passed、B 6 failed/50 passed、C 4 failed/2 passed；最终 30/56/6 passed）。新增 reproduce_initial.py，从 vendor/agent-pap 金标 g21..g26 和 step_run broken 定义重建 A/B/C 初始失败工作区；新增 tests/test_acceptance_runs.py 校验 manifest 与重建脚本。docs/T15_ACCEPTANCE.md 的证据路径改为 acceptance/runs。
decision: accepted 夹具只收 a4/b/c，不收旧尝试 a/a2/a3；空 app.db 不入库并在 README 说明。
decision: 原始真实模型启动/setup 命令没有保存，明确记缺口；用 reproduce_initial.py 重建的是初始任务工作区，不冒充真实模型运行复现。
why: /tmp 可能被清理；manifest+重建脚本让后续扩语料和 QFP 复跑有可验证的固定基础，同时不伪造未保存的原始脚本。
pitfall: reproduce_initial.py 的 A/B 依赖 vendor/agent-pap 金标、C 的 before 测试依赖 acceptance/real/tests/test_mod_3_before.py；金标或该样本变化会导致重建不匹配。仓内 acceptance/real 与 acceptance/runs 是用途不同的两份证据，不要互相替代。MANIFEST 需在修改 acceptance/runs 内任何文件后重新生成。
constraint: 不改 accepted 最终源码/测试/审查归档；不宣称完整一键真实模型复跑已完成；T20-N5b/c/d 仍需继续，T20 整体不宣称通过。
-->

<!-- handoff
step: T20-n5b-c-cost-and-corpus
progress: 完成 N5b/N5c：QFP 真实调用已接入 CostLedger（make_qfp_reviewer/tracked_call，component=qfp_reviewer，phase=qfp，默认 qfp-cost.jsonl 且已 gitignore，支持 --cost-file/--run-id，输出 cost 摘要；修复 CostLedger.summary 默认未按 run_id 过滤的旧缺陷）。真实 holdout 从 4 扩到 10 case（A T1 order/A T2 access_log/A T3 task_queue；B T1 report/B T2 shapes/B T3 pricing；C T1 mod1/C T2 mod2/C T3 before+after），夹具同步 acceptance/real。18-case × repeats=3 最终真实 54 trials 全指标通过：FP 0/36、检出 18/18、定位 18/18、精确 18/18、保留 360/360、action 54/54、完整匹配 54/54；holdout 42/42。首轮 51/54 的失败是 A T2 access_log 3/3 报 status>=500 对 600–999 无效状态码的理论边界；补“非法/不可能输入不报 finding”prompt 规则后通过。最终运行成本 55 calls（54 trials 含 1 次校验重试）、tokens_in=148690、tokens_out=72767、约 304s、errors=0。tests 114 passed。
decision: 不从 clean 语料删掉 A T2，也不把 expected 改成 correctness；按原始任务/金标与人工接受口径，把“非法状态码 600–999”视为理论边界误报，补通用 prompt 规则排除，不写专门针对 access_log 的特例。
decision: T1/T2 clean 标签来自人工接受的 A/B/C 最终运行与 plan 判据/测试通过（无逐节点归档审查报告），此限制写入 T20 文档与 acceptance/real/README，不冒充独立人类标签。
decision: QFP 每次运行使用独立 run_id，成本写独立 ledger 文件；不把 QFP 调用混入 T15 run 的 cost.jsonl，不改变 QFP 指标口径。
why: 成本账本此前看不到 QFP 真实消耗，且 expand 语料后需要确认 reviewer 对真实 clean 代码是否误报；A T2 暴露的是对无效输入的过度审查，通用规则可避免以后同类误报。
pitfall: QFP 只度量 category/verdict，不度量 severity；10 个真实 holdout 仍来自 3 条长任务，不是新的独立任务；T1/T2 clean 无逐节点归档审查报告；仓库根 pytest 会收 vendor 子模块测试；原始真实模型启动命令仍缺（T15-F4）；qfp-cost.jsonl 是本地运行时 ledger 不入库。
constraint: 不宣称 T20 整体通过；不把 expected 改成模型当前输出；N5d 工具型 reviewer 尚未评估/接入，T19/T10 继续后置；不改 agent-pap llm 入口。
-->

<!-- handoff
step: T20-n5d-tool-reviewer-eval
progress: 完成 N5d 评估并落地 opt-in 工具型只读 reviewer：新增 tool_reviewer_adapter.py（list_files/read_file/search/隔离副本 run_check；路径限制在 root、禁绝对路径/越界/二进制/超大文件；max_turns=6/max_tool_calls=12；最终 JSON 仍 validate_review_report fail-closed）；QFP 加 --reviewer tool，T15 runtime 加 reviewer_kind、CLI 加 --reviewer，均有测试。真实 18-case QFP 工具型 53/54：FP 0/36、检出 17/18、action 54/54、完整匹配 53/54、holdout 41/42，唯一失败 real_b_pricing[r0] 漏 correctness；随后单测 B 5/5 命中。成本 86 calls、tokens_in=284288、tokens_out=84081、约 367.7s。默认 model reviewer 仍为 54/54，工具型暂不替换默认。tests 123 passed。
decision: 工具型保持 opt-in，不因工具能力替换默认 model reviewer；当前真实 QFP 仍有 1/3 的 B minor 漏报，且成本更高（86 vs 55 calls）。
decision: run_check 只能在隔离副本跑固定 pytest 命令，不执行任意 shell；工具结果只是证据，报告仍必须过 checkpoint-review-v1 校验，超轮次/校验失败 fail-closed。
decision: 仍不把工具型 adapter 说成独立进程/DSH 子 agent；reviewer.model/session 仍由模型自报，只读边界是进程内受控工具而非 OS 沙箱。
why: N5c 后 18-case 真实 QFP 稳定，才有条件评估工具访问；工具型能补读证据/跑检查，但必须先证明不降低 minor 召回再替换默认。
pitfall: 工具型有模型非确定性（QFP 54 中 B 漏 1 次，单独复测 5/5；C-before 手工 smoke 也出现一次循环后漏报）；工具型成本约 1.6 倍调用、约 1.9 倍 input tokens；只读检查非 OS 沙箱；QFP 不度量 severity；真实 holdout 仍来自 3 条长任务。
constraint: 不宣称 T20 整体通过；不把 expected 改成模型当前输出；默认 reviewer 不改；T19/T10 继续后置；不改 agent-pap llm 入口。
-->

## T20-N6 后续（2026-12-20 登记）

工具型 reviewer 已可用但没有达到替换默认标准；先补能区分工具能力的评测，
再谈切换默认。主 T20 的 18-case 基线口径不因新增套件改变。

| ID | 事项 | 说明/状态 |
|---|---|---|
| **T20-N6a** | **工具型能力套件** | ✅ 2026-12-20：新增独立 `--suite tool`（不动主 18-case 口径），含 `tool_cross_file_scale`（context_files `src/config.py` 不进 prompt）与 `tool_large_file_bottom`（超 12000 字符、target 在截断后）。真实 repeats=3：model 0/6（跨文件 0/3、大文件 0/3），tool 5/6（跨文件 r0 多报 requirement，大文件 3/3）；N6b 提示修订后 tool suite 6/6；详见 `docs/TOOL_REVIEWER_EVALUATION.md`。 |
| **T20-N6b** | **工具型 minor 召回稳定性** | ✅ 评估完成但未稳定（2026-12-20）：提示修订（同缺陷单一主分类、工具使用后仍查范围内共享口径 minor）消除套件重复分类，tool suite 5/6→6/6；主 QFP 仍 53/54，且两次失败点不同（B T3 → C-before test-evidence）。结论：工具型保持 opt-in，不替换默认 model（54/54）；不能删 case/改 expected。 |
| **T20-N6c** | **QFP severity 度量** | ✅ 2026-12-20：`review_qfp.py` 收集 `(category, severity)`，新增 `expected_severities`/`JudgeResult.severities`/`Trial.severity_ok` 与指标 `严重度匹配 (已标注 category)`；只标注归档明确的 `real_b_pricing`（correctness/minor）和 `real_c_mod3_before_test`（test-evidence/minor），合成题不补标；severity 不匹配计入 failures/完整匹配。真实抽查 2 case ×3 = 6/6；详见 `docs/T20_CHECKPOINT_QFP.md`。 |
| **T20-N6d** | **独立会话/DSH 子 agent 身份** | 后置：当前工具型是进程内受控工具循环，`reviewer.model/session` 仍由模型自报，不是独立进程子 agent；与 T19/T10 分开排期。 |

<!-- handoff
step: T20-n6-plan-registered
progress: 用户要求整理待做后继续。已登记 T20-N6a..N6d：工具型能力套件（context_files/大文件，独立 suite，不改主 18-case 口径）、工具型 minor 召回稳定性、QFP severity 度量、独立会话/DSH 子 agent 身份。主 T20 当前默认 model 18-case 54/54；工具型 53/54，唯一失败 B T3 1/3。
decision: 新增工具型能力套件作为独立 suite，不把会让默认 model 失败的题直接并入主 18-case 基线；先量化工具型相对优势，再决定默认切换。
decision: 不在套件里改 expected 或删 A T2/调 prompt 迎合模型；跨文件/大文件题必须由题面+仓库证据确定标签。
why: 当前 18-case 的真实文件都小于 12000 字符且无跨文件依赖，区分不出工具访问的价值；直接混入主基线会让 T20 口径混乱。
pitfall: 新套件是合成/受控评测，不等于新增真实长任务 holdout；工具型仍有模型非确定性；仅大文件或跨文件单点差异不能证明真实长任务整体更好；原始真实启动脚本缺失、T15-F4 仍记录。
constraint: 主 T20 18-case 口径不变；不宣称 T20 整体通过；T20-N6b/c/d 后做；T19/T10 继续后置。
-->

<!-- handoff
step: T20-n6b-tool-stability
progress: 完成 N6b 诊断与复测：在 tool_reviewer_adapter 的 system prompt 增加“同一实现缺陷只保留一条主 finding（默认 correctness，不重复追加 requirement/claim）”和“使用工具后仍要逐项检查同模块共享口径 minor，工具结果不降低报告要求”。复测：tool suite 5/6→6/6（25 calls、tokens 147231/11881、约106s）；主 QFP 仍 53/54（95 calls、tokens 300455/83157、约404s），失败从 real_b_pricing[r0] 变为 real_c_mod3_before_test[r1]，说明分类规则可修但 minor 召回有模型小概率波动，工具型仍保持 opt-in，不替换默认 model。
decision: 不通过删 case、改 expected、增加隐藏特例来制造 54/54；两次不同漏报视为模型波动证据，评估结论是当前工具型还不够稳定。
decision: 默认仍用 model reviewer（主 QFP 54/54）；工具型仅 opt-in，能力套件提示修订后 6/6 说明工具访问价值保留。
why: B T3 1/3 漏报和跨文件重复分类是不同层面的问题：前者是召回波动，后者是分类提示；后者用通用 prompt 规则可修，前者不能靠改标签解决。
pitfall: 主 QFP 工具型两次 53/54 失败点不同（B T3 → C-before test-evidence）；工具型成本约 95 calls 仍高于 model 55 calls；工具能力套件是合成受控评测；T20 整体仍不宣称通过。
constraint: 主 T20 18-case 口径不变；不宣称 T20 整体通过；默认 reviewer 不改；T20-N6c/N6d 及 T19/T10 继续后置。
-->

<!-- handoff
step: T20-n6a-tool-suite
progress: 完成 N6a 工具型能力套件：review_qfp 新增 ReviewCase.context_files、build_tool_cases()、--suite tool；context_files 写入审查根目录但不进 changed/evidence，prompt-only reviewer 看不到；model 源文件截断时 source 条目加 truncated:true（仅截断时出现，主 18-case 输入不变）。套件含 tool_cross_file_scale（任务 x*2，src/calc.py 用 x*FACTOR，config FACTOR=3 只在 context_files）和 tool_large_file_bottom（超 12000 字符，target 在截断后且实现 a+b 应 a-b）。真实 repeats=3：model 0/6（跨文件 0/3、大文件 0/3；大文件 r0 还误报 claim），tool 5/6（跨文件 r0 报 correctness+requirement 多分类，大文件 3/3；action 6/6）。tool 成本 22 calls、tokens 129234/13639、约 98.1s；model 6 calls、30093/12594、约 52.3s。
decision: 能力套件独立于主 T20 18-case 基线，不改主口径，不把会让 model 失败的题并入默认门禁；套件只量化工具访问价值。
decision: 不把 context_files 塞进 evidence_paths/prompt；只有工具型 reviewer 能额外读取，才能真实比较工具访问的价值。
decision: 保留 tool 为 opt-in，不能因大文件/跨文件 5/6 就替换默认；工具型仍有分类不稳定和成本约为 3.7 倍的代价。
why: 主 18-case 的所有真实文件都小于 12000 字符且无跨文件依赖，区分不出工具价值；能力套件证明工具能补 prompt 盲区，也暴露工具型仍非稳定默认。
pitfall: 能力套件是合成受控评测，不是新增长任务 holdout；tool_large_file_bottom 用 900 个 helper 生成超长文件；tool 的 cross-file r0 多报 requirement 与 QFP 主基线 B 的 1 次漏报都提示工具型仍有模型非确定性；主 QFP 工具型 53/54 的评估仍是旧 prompt 下的结果，换 prompt 后需重跑才能比较。
constraint: 主 T20 18-case 口径不变；不宣称 T20 整体通过；T20-N6b/c/d 后做；T19/T10 继续后置。
-->

## T20-N7 混合 reviewer（2026-12-20 登记）

目标：不再让工具型 reviewer 的单次模型判定承担 minor 召回；工具只负责补证据，
最终判定始终用当前稳定的 model reviewer prompt。

| ID | 事项 | 说明/状态 |
|---|---|---|
| **T20-N7a** | **工具证据阶段** | ✅ 2026-12-20：改为确定性预取 `collect_requested_evidence`（读 context_paths、task_context 提到的额外仓库 .py、超 12000 字符文件的截断后尾部，长文件保留首尾片段），不调用模型、不下 verdict。曾尝试模型驱动证据阶段，但真实模型输出非标准 DSML/缺 name 工具调用导致阶段空跑，已弃用；`tool` 模式仍保留 opt-in 模型工具循环。 |
| **T20-N7b** | **混合判定与自动分流** | ✅ 2026-12-20：`ReviewRequest.context_paths`、`build_review_prompt(extra_evidence=...)`、`review_from_prompt` 已落；最终仍走 `REVIEWER_SYSTEM` + `validate_review_report` fail-closed。新增 `auto` 模式并设为 QFP/runtime/CLI 默认：普通请求与 model 同 prompt/同调用数，context/截断/额外引用文件才预取证据。 |
| **T20-N7c** | **验证** | ✅ 2026-12-20：单测覆盖触发判定、证据注入、非触发 prompt/调用不变；真实能力套件 auto 6/6（6 calls、tokens 77613/10142、约36s）；主 QFP auto 53/54（real_c_mod3_before_test[r1] 漏 test-evidence，57 calls、158896/77906、约344s），主 18-case 均不触发工具（单测验证），失败来自模型自身小概率波动。默认切 auto，但不宣称 T20 稳定通过。 |

<!-- handoff
step: T20-n7-hybrid-plan-registered
progress: 用户批准“工具取证据 + model 判定 + 自动分流”。已登记 T20-N7a/N7b/N7c。背景：model reviewer 主 QFP 54/54；工具型直接判定 53/54 且两次失败点不同（B T3 / C-before test-evidence）；工具能力套件 model 0/6、tool 5/6→N6b 后 6/6。主 18-case 口径不变。
decision: 最终 verdict/findings 仍由原 model reviewer prompt 判定，工具阶段不输出 verdict；避免用工具循环的模型波动降低 minor 召回。
decision: auto 触发条件限定为 context_paths 非空、源/证据文件超过 12000 字符、task_context 提到仓库中存在但不在 changed/evidence 的 .py 文件；普通 18-case 不触发，必须保持与 model reviewer 完全一致。
decision: 不删 case、不改 expected；工具证据必须来自真实读取，不能由模型编造路径/内容；工具阶段同样限域只读与有界轮次。
why: N6b 已证明改分类 prompt 能修重复分类但不能消掉 minor 召回波动；把工具从“判定者”降为“取证据者”，可同时保留 model 的稳定性和工具的跨文件/大文件能力。
pitfall: auto 触发误判可能让普通任务凭空多一轮模型调用；工具阶段读取到过长证据会撑大最终 prompt，需限制总证据字符；context_paths 需要从 QFP ReviewRequest 传下去；不能把 auto 触发当成新真实 holdout。
constraint: 主 T20 18-case 口径不变；不宣称 T20 整体通过；默认是否切 auto 要等 N7c 真实验证后决定；T19/T10 继续后置。
-->

<!-- handoff
step: T20-n7-hybrid-auto
progress: 完成 N7 混合 auto reviewer 并设为 QFP/runtime/CLI 默认。实现：ReviewRequest 增加 context_paths；reviewer_adapter 抽出 review_from_prompt，build_review_prompt 支持 extra_evidence；tool_reviewer_adapter 新增 needs_tool_evidence、collect_requested_evidence（确定性预取 context_paths、task_context 提到的额外仓库 .py、超 12000 字符文件的截断后尾部，长文件保留首尾片段）、make_auto_reviewer。auto 普通请求与 model 同 prompt/同调用数，仅触发时追加只读证据后由原 model verdict 判定。单测 131 passed。真实结果：能力套件 auto 6/6（6 calls、tokens 77613/10142、约36s）；主 QFP auto 53/54（real_c_mod3_before_test[r1] 漏 test-evidence，57 calls、tokens 158896/77906、约344s），主 18-case 全不触发工具，失败来自模型自身小概率波动。默认已切 auto。
decision: 模型驱动证据收集阶段弃用（真实模型输出 DSML/缺 name 工具调用，导致阶段空跑）；auto 改用确定性只读预取，避免额外模型调用和工具格式波动；opt-in tool 模式保留原模型工具循环。
decision: 普通请求 auto 必须与 model 完全同路径，触发条件限定 context_paths/超 12000 字符/额外引用 .py，避免隐蔽加成本。
decision: 主 QFP auto 53/54 不通过改 expected 或删 case 解决；承认模型判定本身有小概率波动，auto 是证据补全路由而不是稳定器。
why: 工具型直接判定的 minor 召回波动仍在；把工具降为证据补全可保留 model 判定规则并覆盖跨文件/截断盲区，能力套件 auto 6/6 证明有效。
pitfall: auto 不是让 QFP 稳定 54/54 的魔法；主 QFP 未触发工具时的 53/54 与 model 同 prompt，属于模型波动；确定性预取对超大文件只保留首尾片段、可能仍漏中间；context_paths 需要调用方正确传递；T20 整体仍不宣称通过。
constraint: 不宣称 T20 整体通过；不把 expected 改成模型当前输出；默认 auto 已生效，model/tool 仍可显式选；T20-N6c/N6d 及 T19/T10 继续后置。
-->

<!-- handoff
step: T20-n6c-severity-metric
progress: 完成 N6c：review_qfp 增加 severity 度量。ReviewCase.expected_severities、JudgeResult.severities、Trial.severity_ok 已加；metrics 新增“严重度匹配 (已标注 category)”，failures 和完整匹配对已标注 case 检查 severity。只给归档有明确严重度的真实 case 打标签：real_b_pricing=correctness/minor、real_c_mod3_before_test=test-evidence/minor；clean 不需要，合成题不补标。真实抽查这 2 个 case × repeats=3：6/6 检出、6/6 severity、6/6 完整匹配；6 calls、tokens 19200/16413、约65s。tests 132 passed。
decision: 不根据当前模型输出给合成题补 severity 标签；只使用归档报告里已有的 minor 标签，保持“不按模型输出改 expected”。
decision: severity 不匹配计入 failures 与“完整匹配”，但合成/未标注 case 不参与 severity 分母，避免未经证实的标签制造假门槛。
why: minor/blocker 混同会掩盖“范围内 minor 漏报/夸大”问题；真实 B/C-before 的归档报告明确是 minor，可以安全校准。
pitfall: 当前只有 2 个 case 有 severity 标签，不能代表所有 category；主 18-case 全量未在加入 severity 指标后重跑；模型判定仍有小概率波动；T20 整体仍不宣称通过。
constraint: 不宣称 T20 整体通过；不把 expected 改成模型当前输出；T20-N6d 独立会话/DSH 子 agent 及 T19/T10 继续后置。
-->

<!-- handoff
step: T15-r5-cli-loop
progress: 完成 T15-R5：t15_cli.py 新增 --run（走 runtime.run(max_steps)，T15Driver.run 在窗口耗尽时允许短程 planner 自动续跑）与 --max-steps（隐含 --run，校验 >=1）；默认 --steps 仍保持逐次 run_step 行为；run 模式打印每步记录，只有 completed 返回 0，其它状态返回 3。新增 tests/test_t15_cli.py 4 条测试覆盖 --run 调 run、--max-steps 隐含 run、非 completed 返回 3、默认仍 run_step。更新 DESIGN/TODO。
decision: 不替换原 --steps 逐步入口，避免破坏原有交互/回滚行为；长程续跑必须显式 --run 或 --max-steps。
decision: run 模式以 T15Driver.run 的返回状态为准，非 completed 返回 3；不在 CLI 里吞掉 needs_replan/budget_exhausted/review_blocked 等状态。
why: driver 的短程 planner 自动续跑早已实现，但 CLI 只能 run_step，导致真实长程无法从命令行使用滑动窗口续跑；这是一处长程可用性明确缺口。
pitfall: --max-steps 必须 >=1；CLI 仍未暴露 T15-R4 的显式 new run_id 参数；run 模式依赖 driver.short_planner（runtime 默认已装配），测试用 fake runtime 不跑模型；T19/T10 仍未开始。
constraint: 不改变默认 --steps 语义；不宣称 T15/T20 整体验收通过；T15-R4 新 run 参数、T19/T10 继续后置。
-->

## T19 目标偏离（2026-12-21 登记）

按“纯结构化、无模型调用、先纯逻辑再 driver 接线”拆分：

| ID | 事项 | 说明/状态 |
|---|---|---|
| **T19-a** | **结构化映射与状态引擎** | ✅ 2026-12-21：新增 `goal_drift.py`：baseline/approved done_when、精确映射、WARN/REVISE/HUMAN、阈值 `DriftPolicy`、`drift.state.json` 原子持久化和 `plan.events` 事件；纯确定性无模型调用。 |
| **T19-b** | **T15Driver 接入** | ✅ 2026-12-21：prepare 初始化 baseline；run_step 执行前检查 NOW，WARN 写事件/日志后继续，REVISE/HUMAN 返回 `revise_required`/`human_reproject_required` 且不执行 executor/gate/review；重启从状态文件恢复。 |
| **T19-c** | **REVISE 与审批入口** | ✅ 2026-12-21：`T15Driver.submit_revise`、`t15_human.py drift-revise`、CLI 阻断提示已接；改 goal/done_when 仍走 `PlanStore.save(approval=...)`；headless 不隐式批准；REVISE 后 done_when 审批变更达 2 次转 HUMAN。 |
| **T19-d** | **planner/short_planner 提案拦截** | ✅ 2026-12-21：`replan` 保存前用 `unmapped_tasks` 检查提案 done_when 是否命中已批准集合；不命中返回 `revise_required`、写 `drift.proposal_unmapped`，不写 plan。 |
| **T19-e** | **验证与协议文档** | ✅ 2026-12-21：新增 `tests/test_goal_drift.py`（11 条）、`docs/GOAL_DRIFT_PROTOCOL.md`。4 个 driver 场景符合预期；真实模型小任务 smoke 修复后 completed；3 条真实长任务 A/B/C 重跑：A/B completed（30/56 tests passed），C 任务与 6 tests 完成但 short planner 偶发 gaps 返回 needs_clarification；T19 均只记 WARN、无误拦/REVISE/HUMAN；已把 RunResult.reason/gaps 透出 CLI。 |

<!-- handoff
step: T19-plan-registered
progress: 用户批准 T19“纯结构化检测、无模型调用”方案。已拆 T19-a..T19-e：状态引擎、Driver 接入、REVISE/审批入口、planner 提案拦截、验证文档。当前开始 T19-a/b。
decision: 映射只做 task.done_when 精确命中已批准 done_when，不用语义相似度；阈值放配置（默认连续 3 步未映射 REVISE，REVISE 后 done_when 改动 2 次 HUMAN）。
decision: O1 validate_plan 会挡住已保存 plan 的未映射，因此 T19 必须检查 planner/short_planner 提案、加载的旧/手改 plan 和保存前 criteria 变化，否则会变成永远不触发的假检查。
decision: REVISE 与改 goal/done_when 复用 PlanStore 审批和 revision，不绕过 ApprovalRequired；headless 不自动批准。
why: T15 已有 done_when/Task.done_when 结构映射和审批基础，T19 只需要确定性监控状态机；语义相似度不可解释也无法验收。
pitfall: WARN 条件（多 done_when 但 NOW 只映射 1 条）在当前单字符串 Task.done_when 下几乎每步成立，需按 task+revision 去重；未映射 streak 跨重启需持久化；不能把 drift 状态混进 plan 保护字段或让被拦截步骤继续执行。
constraint: 不改已 accepted 的 A/B/C plan/源码；不宣称 T19 完成直到 T19-e 反向验证通过；T20 其余与 T10 继续后置。
-->

<!-- handoff
step: T19-goal-drift-implementation
progress: 完成 T19-a..e 代码与测试：新增 goal_drift.py（GoalDriftMonitor/DriftPolicy/DriftState，纯确定性，精确 task.done_when→approved done_when 映射，WARN 去重，连续 unmapped_limit=3 → revise_required，REVISE 后 approve done_when 改动 ≥2 → human_reproject_required，drift.state.json 原子持久化跨重启）；T15Driver 增加 drift 默认 monitor，prepare 初始化基线，run_step 在 budget/executor 前检查并阻断，replan 保存前用 unmapped_tasks 拦截未批准 criteria，submit_revise 记录 REVISE 并通过 PlanStore 审批保护 goal/done_when；t15_human 增加 drift-revise，t15_cli 打印阻断恢复提示。新增 tests/test_goal_drift.py 11 条，覆盖 WARN/连续未映射/重启、REVISE/HUMAN、driver 阻断在 executor 前、replan 拦截、submit_revise ApprovalRequired、t15_human 入口、accepted A/B/C 初始快照映射不误报；完整 tests 147 passed。
decision: T19 只做结构化映射，不用语义相似度、不调用模型；映射必须精确命中 approved_done_when。
decision: WARN 按 revision+NOW+criterion 去重，避免多 done_when 时每步刷屏；未映射 streak 跨重启持久化；HUMAN 状态不自动恢复，需人工重新立项/审批。
decision: 提案/旧 plan/手改 plan 也要检查，不能只在 validate_plan 之后检查，否则 O1 会挡住导致 T19 永不触发。
decision: 不修改 accepted A/B/C 夹具；真实长轨迹尚未重跑，T19 整体状态保持进行中，不宣称验收通过。
why: T15 已有 done_when 与审批/revision，T19 需要的是确定性漂移监控和阻断；把 REVISE 与审批分开（记录说明不改变 plan，改保护字段必须 approval）可审计且可恢复。
pitfall: WARN 条件在当前 Task.done_when 单字符串模型下会频繁成立，去重只能降低日志噪声；HUMAN 状态目前无自动 reset-human 命令，只能人工重新立项/后续补入口；`drift.state.json` 状态依赖 plan.history/plan.events，手工删改会改变判定；真实长轨迹的 WARN/REVISE 频次未知。
constraint: 不宣称 T19 验收通过直到真实长轨迹观察完成；不改 T15 已接受夹具；T20 默认 auto 与 N6d/T10 继续后置。
-->

<!-- handoff
step: T19-three-real-task-validation
progress: 真实重跑 A/B/C 三条长任务验证 T19：A completed（30 passed）、B completed（56 passed）、C 三项任务与 6 passed 均完成但 short planner 完成后偶发返回 gaps 使 run=needs_clarification；三条各 3 次 drift.warn、无 REVISE/HUMAN、无误拦。C 复调 short planner 返回 tasks=[]，确认是模型波动而非 T19。调整：T15Driver.RunResult 增加 reason 字段并透出 short planner gaps 到 t15_cli 输出；docs/GOAL_DRIFT_PROTOCOL 记录验证结果。
decision: T19 在当前真实长任务上保持 fail-open 的 WARN（不阻断），没有发现需要放宽精确映射的证据；不要把 C 的 needs_clarification 归因给 T19。
decision: 不修改 short planner 完成判定为强行 completed；保留 needs_clarification，交后续 T22 全自动模式或人工澄清处理；只补上停止原因/gaps 可观测性。
why: 三条真实任务都按结构映射工作；C 的退出 3 是 T15 在全部任务 done 后调用 short planner 的模型波动，T19 只是 WARN；CLI 原先只显示 needs_clarification 无法定位，透出 reason 能减少排障成本。
pitfall: C 并非真实“验收到可交付”状态，因为 run 返回 needs_clarification；T15/T19 仍未宣称验收通过；WARN 每次多 done_when 只映射 1 条会记录（3 任务 3 次），是当前协议行为；short planner 仍可能不守 tasks=[]。
constraint: 不宣称 T15/T19/T20 整体验收通过；不改变 accepted 夹具；T22 尚未实现；T10/T20-N6d 继续后置。
-->

<!-- handoff
step: T19-warn-fix-revalidation
progress: 修复 WARN 判据后复跑验证：4 个无模型 driver 场景正常（正常多标准 0 WARN、提案 REVISE、连续未映射先 WARN 后 REVISE、两次审批变更 HUMAN）；真实重跑 A/B/C：A failed（T3 executor E_BAD_SOURCE，28 passed/2 failed）、B needs_clarification（3 任务 done、56 passed，short planner 仍返回 gaps）、C completed（6 passed）；三条 drift.warn 均 0、无 REVISE/HUMAN/误拦。C 计划将 T1 done_when 重复赋给 T2/T3，属 planner 质量，不是 T19 成员映射能拦的范围。全量 tests 149 passed。
decision: WARN 修复验证充分，无需再改 T19 映射/阈值；真实波动归因到 T15 planner/executor，保留 fail-closed 不强行 completed。
decision: 不再为正常任务生成 WARN；基线/早期未映射 WARN 保持。
why: 三轮真实复跑证明旧 WARN 噪声消失，且 T19 没有误拦；A/B 的停止原因是模型执行/短程规划质量而非目标偏离。
pitfall: A 的 executor 失败可在重试/换模型后恢复；B 的 short planner gaps 可能持续，后续交 T22 全自动模式处理；C 计划 criterion 重复是 planner 需修的问题；未宣称 T15/T19/T20 验收通过。
constraint: 不改 accepted 夹具；不宣称整体验收通过；T22/T10/T20-N6d 继续后置。
-->

<!-- handoff
step: T19-warn-rule-noise-fix
progress: 发现并修复 T19 WARN 噪声：旧规则“approved_done_when>1 且 NOW 只映射 1 条”在 current O1 单字符串 Task.done_when 模型下对每个普通任务必然成立，导致 A/B/C 每条任务各报 3 次 WARN。新规则：正常精确映射不 WARN；只有 approved done_when 偏离初始基线（审批变更）或 unmapped streak 1..limit-1 时才 WARN。更新 tests/test_goal_drift.py（正常多标准不 WARN、基线变化 WARN 去重、unmapped 早期 WARN），12 条通过。
decision: 删除无区分度的 partial-mapping WARN，不用“去重”掩盖判据错误；WARN 只用于真实结构信号。
decision: 旧验证记录保留并注明是旧规则；不为了消除 WARN 改 expected/删任务，WARN 本身不阻断。
why: WARN 必须能区分正常推进和偏离；旧规则每步都喊 WARN 等于没有告警。
pitfall: 新 WARN 的基线与 approved 依赖 plan.events/approval；WARN 不修改 plan、不阻塞；真实长任务未在修复后重跑（只补单测验证）。
constraint: 不宣称 T15/T19/T20 整体验收通过；不改 accepted 夹具；T22 未实现；T10/T20-N6d 继续后置。
-->

<!-- handoff
step: T19-real-smoke-and-planner-fix
progress: 按真实结果修了两处：planner_adapter.build_short_prompt 现在展示全部任务状态/evidence，并要求新任务 done_when 逐字复用窗口 done_when 或 Dn 序号；T15Driver.replan 先查 done 任务 id 冲突，再查 T19 unmapped，错误信息带具体 done_when。测试结果：4 个 driver 场景符合预期（S1 正常多标准 WARN 2 次后 completed；S2 short planner 改 done_when 触发 revise_required，submit_revise+approval 后恢复；S3 连续未映射第 2 步在 executor 前阻断；S4 两次审批 done_when 变更转 human_reproject_required）；真实模型小任务首次已完成 T1 后被 short planner 改写 done_when（多加“函数体”）触发 revise_required，修 prompt 后第二次 completed。完整 tests 148 passed。
decision: T19 继续坚持精确映射，不为 short planner 的措辞改写放宽或引入语义相似度；改由 short planner prompt 复制已批准 done_when 或 Dn 序号。
decision: 真实 smoke 暴露的“完成后 short planner 仍生成任务”先通过显示全部已完成任务/证据与明确 tasks=[] 规则缓解，不静默忽略模型提案；重复 done 任务 id 仍 fail-loud。
why: 第一次 smoke 失败不是 T19 误判，而是 short planner 看不到已完成任务且改写了 done_when；让提案结构化复制批准判据才能既不误报又不放宽门禁。
pitfall: 真实模型仍可能不遵守 tasks=[] 规则，若继续改写 done_when T19 仍会阻断；真实 smoke 的 WARN 每次都会因为多 done_when 只映射 1 条而出现（当前按设计）；目前只跑了小任务，未重跑 3 条真实长任务。
constraint: 不宣称 T19 验收完成；不改 accepted A/B/C 夹具；T20/T10 继续后置。
-->

## T22 全自动长程模式（2026-12-21 登记）

目标：长程任务在显式开启全自动模式后不再向用户提问/等待人工点击；
遇到原停止条件时自动写交接文档、让独立只读子 agent 审查决策、主 agent
校验后修改计划/测试节点并继续，直到 `done_when` 验收标准满足。接受
“与原想法/设计一致性可能略低”的代价，但不放弃审计与安全边界。

### 触发与循环

- 入口：driver/runtime/CLI 显式开关 `full_auto`（建议默认关闭，避免误用）；
  开启后记录该 run 处于全自动模式。
- 触发停止条件：现有人工/阻断状态（`review_blocked`、
  `human_review_needed`、`decision_review_needed`、`progress_review_needed`、
  `review_failed`、`revise_required`、`human_reproject_required`、
  `needs_clarification`、`approval_required`、rework 等）命中时，
  不再向人提问：立刻生成交接文档并进入子 agent 决策流程。
- 预算/token/墙钟、不可逆操作、凭据/保密、外部副作用等安全硬上限不因
  full_auto 自动放宽；命中时停止并可自动生成最终交接/失败报告，而不是
  无限运行或静默越过。
- 自动循环必须记录次数/成本上限，避免无界递归；所有决策、计划 revision、
  测试修改、gate/review 结果写入事件日志和操作日志。

### 必须生成的交接文档

路径建议 `run_root/handoff/AUTO-<timestamp>.md`（同时在最终报告里给出
绝对路径），至少包含：

1. **现状**：run root、plan revision、NOW/任务状态、当前 stop status 与
   触发原因、已执行步骤/成本摘要；
2. **原 plan.md 本地绝对地址**及最近 `plan.history` 快照路径；
3. **当前项目修改产物**：changed files、diff/patch 路径、测试文件、
   gate 命令/退出码/输出摘要、review 归档路径、源码 pre/post 快照、
   decision/ASK 队列相关项；
4. **出现的问题与原因**：失败/阻断的具体证据、错误信息、已知根因和未知项；
5. **决策点与候选选项**：每个决策点给至少 3 个候选选项（含利弊/风险/
   预期结果），并明确写出“这些只是候选，不强制从中选择，可提出新方案或
   第 4 个方案”；
6. **约束与验收标准**：原始 goal、done_when、constraints、不能改的测试/
   文件、budget、先前决策和假设；
7. **给审查者的输出要求**：要求独立只读子 agent 返回具体决策/新方案、
   理由、要改的文件/任务节点/测试、复验命令、预期验收结果、风险与未知项；
   不要求它必须从候选选项中选。

避免写入密钥、验证码、完整原始提示词/隐私内容；交接文档引用证据路径与
摘要，不复制秘密。

### 子 agent 审查与主 agent 校验

- 开独立只读子 agent（要求独立上下文/伪造不了的 reviewer 身份，接入方式
  依赖宿主或 T20-N6d），输入交接文档、plan.md、修改产物和测试/gate 结果；
  它不直接改文件、不递归开 review。
- 子 agent 返回结构化决策：选择或新提议、原因、具体方案、修改任务/测试
  清单、复验命令、对 goal/done_when 的影响、置信度和未知项。
- 主 agent 必须对照协议/证据校验：决定是否合法、是否需要新 plan
  revision、是否触碰 protected fields、是否违反约束/安全红线、是否有
  可复验命令；不合法或不合证据时把具体反馈退回子 agent（有上限），不能
  直接照单执行。
- 校验通过后，主 agent 修改计划/测试问题节点（按现有 PlanStore revision
  与审批记录；全自动审批来源要记录为独立 reviewer + 原因，不静默伪装成
  human）、重新运行 gate/review、继续执行，直到 done_when 满足并通过
  验收检查。

### 待实现拆分（实现时再细化）

- `T22-a`：full_auto 配置/入口与停止状态到自动决策的状态机；
- `T22-b`：交接文档生成器 + 产物清单/脱敏检查；
- `T22-c`：独立子 agent reviewer 适配与结构化决策校验/反馈上限；
- `T22-d`：主 agent 应用计划/测试修改、审批记录、revision、继续循环；
- `T22-e`：预算/安全硬上限、循环上限、崩溃恢复与测试（含不选候选选项、
  非法决策拒绝、不得自动越过保密/不可逆红线）。

<!-- handoff
step: T22-full-auto-mode-registered
progress: 用户要求新增全自动长程模式待办。已登记 T22 主项及 T22-a..e 实现拆分：full_auto 显式开关；原停止条件命中时不再问人，立刻生成交接文档（现状、原 plan.md 本地绝对地址、当前修改产物、问题与原因、至少 3 个候选选项且明确不强制从中选/可提新方案、约束和验收标准、审查输出要求），开独立只读子 agent 审查决策，主 agent 对照校验后修改计划/测试节点并继续，直到 done_when 验收通过。尚未实现。
decision: full_auto 作为显式 opt-in 默认关闭；接受与原始想法一致性略降的代价，但不放弃审计、revision、gate/review 和 secrecy/不可逆安全红线。
decision: 交接文档的选项是候选不是强制菜单，子 agent 可提出新方案；候选至少给 3 个只是可选性提示。
decision: 预算/墙钟/不可逆/保密硬上限仍可终止并输出最终交接/失败报告，不承诺无上限无限运行；所有自动决策要留事件与审批来源，不伪装成人类批准。
why: 长程任务最耗时的是停在人工 gate；把停止点转成“写证据→独立审查→主 agent 校验→修改节点继续”的闭环，可在少问人的前提下保留可追溯性。
pitfall: 全自动决策可能偏离原设计；子 agent 独立性/身份目前依赖宿主或 T20-N6d，不能把当前进程内 model/auto reviewer 冒充独立进程；自动审批 goal/done_when 需要明确记录来源；交接文档可能过大或泄密，必须引用路径/摘要并脱敏；需防无界循环和成本失控。
constraint: 只登记待办，不开始实现；既有 T15/T19/T20 默认行为与已接受夹具不变；T19 真实长轨迹验证和 T20-N6d 仍是前置/联动项。
-->

<!-- handoff
step: tier-decision-review-fixes
progress: 用户要求 review 所有分档决策机制并修复同类问题：T19 REVISE 使用 driver 同款有效 NOW（now 为空时用 readiness ready[0]）且全 done 不计数；T19 HUMAN 用 approved_done_when_revision 只信任最新批准事件对应快照，拒绝后续手工改 plan，并新增 reset_human/driver.reproject/t15_human drift-reproject，HUMAN 下 submit_revise 拒绝。T15 预算预警 key 从 (plan.revision,tokens) 改为 (tokens 预算, warn_ratio)，避免每步重报；DecisionGate progress 引入持久化 progress_steps/progress_artifacts 基线，一次 progress 验收后重置，避免达到阈值后每步重复触发。新增/更新测试后 tests 154 passed。
decision: 不为 REVISE 放宽阈值或加语义；用 driver 一致的有效 NOW 避免假 unmapped；全 done 跳过映射。
decision: HUMAN 不是不可恢复死路，但必须人工显式 reproject；自动 submit_revise 不能假装清除 HUMAN。
decision: 所有类似“达到阈值后永久为真”的分档告警/复审改为按预算/周期/新事件去重，不靠日志折叠掩盖。
why: 阈值若对正常路径恒真或达到后永久为真，会制造噪声/额外模型调用并掩盖真实偏离；HUMAN 死路和手工 plan 信任问题会破坏审计边界。
pitfall: T19 unmapped streak 仍按 observe 次数语义；O4 key-node triggers 与 DecisionGate milestone/budget 仍是接线缺口（T15-R6/R7）；T22/T10/T20-N6d 未做；新增 reproject 仅单测。
constraint: 不宣称 T15/T19/T20 验收通过；不改 accepted 夹具；T22/T10/T20-N6d 继续后置。
-->

## T24 长期优化目标（2026-12-21 登记）

项目尚未在现实项目中长期运行；下面这些参数/分档机制目前最多只有单测、
合成场景或几条短真实任务验证，不能当成经过真实项目校准的经验值。
先记录为长期优化目标，不在没有数据时继续猜调默认值。

| 领域 | 尚未完全验证的参数/机制 | 需要的数据与优化方向 |
|---|---|---|
| T19 目标偏离 | `DriftPolicy.unmapped_limit=3`、`done_when_change_limit=2`、WARN 目标变更/未映射早期规则、HUMAN 重新立项流程 | 真实长任务中 WARN/REVISE/HUMAN 的触发频次、误报/漏报；按项目调整阈值和 warning 级别 |
| 预算/成本 | `cost_warn_ratio=0.8`、plan 的 tokens/rounds/wall 预算值、`t15_costs` 离线阈值、QFP/T15 成本口径与费用估算 | 真实项目 token/耗时/费用分布；校准预警阈值、预算建议和成本归因 |
| DecisionGate/O6 | `decision_batch_size=3`、`decision_step_limit`/`decision_artifact_limit`、progress 周期基线、progress 触发（step/artifact/milestone/budget）的实测频率、critical 打包全部 open decisions 的策略 | 真实长任务决策密度和返工成本；校准 batch/progress 周期，评估 critical 是否应只打包相关决策 |
| O4/T20 审查 | `review_mode=every_step/milestone` 的触发范围（marked_done/milestone）、QFP 语料与 auto/工具型 reviewer 的使用比例、独立 O4 reviewer | 真实项目审查成本、误报/漏报、关键节点分布；决定默认 review 模式与触发范围 |
| T22 全自动模式 | full_auto 的停止条件覆盖、子 agent 审查轮次/成本/循环上限、交接文档是否充分 | T22 实现后先影子运行/小项目验证，再逐步扩大自动决策范围 |

原则：

- 任何阈值调整先记录数据来源、基线、对比方式，不在单次模型输出上拍脑袋；
- 不为了减少告警或通过门禁改 expected/删 case；把噪声和数据不足分开记录；
- critical 目前按 O6 协议打包全部 open decisions，暂不改；真实项目若证明
  会带来不必要的整体返工或审查膨胀，再作为 T24 的参数/策略优化项调整。

### 首批真实轨迹数据（2026-12-21）

`tools/rerun_real.py` 实跑 A/B/C：A 三任务/30 tests 完成但因 short planner
gaps 返回 `needs_clarification`；B completed/56 passed；C completed/6 passed。
三条均 0 次 T19 `drift.*`、0 预算预警、0 DecisionGate progress 触发；
A 的停止不是 T19。数据量仍小（3 条夹具、无真实项目周期），只登记为 T24
初始基线，不据此改阈值；A 的 short planner 波动是 T15 质量/完成判定问题。

离线汇总用 `tools/collect_t24_metrics.py <rerun-base> --out <json>`（读取
summary、plan.events、drift.state、run.log、cost；不调用模型）。首批 A/B/C
复跑聚合指标：22 calls、tokens_in 52431、tokens_out 20832、9/9 tasks done、
2 completed / 1 needs_clarification、0 drift、0 预算预警、0 progress 触发。

### T7 historian/pressure 基线（2026-12-27 已完成 T24-T7-BASE）

这是 **T24-T7-BASE** 的入口，不改变默认值：

- 造临时多文件小仓库，任务要求跨文件观察/修改，用真实模型连续跑；
- 先用默认参数（historian 8 条 / keep 2、默认 context budget）收集：
  `context.archive.json` 条目、pressure band、回收/omitted、historian 调用
  次数/tokens、成本账本与 O4 结果；
- 若默认 historian 不触发，再用 4/2、2/1 做对照，记录触发边界；只采数据，
  不在没有依据时改默认；
- 证据固定到 `acceptance/` 下新目录；结论写回本段，再决定是否进入 T24
  阈值调整或 T15-LONG-AC1。

**2026-12-27 结果（默认参数受控真实轨迹，`acceptance/t24-t7-baseline/`）**：

- 8 个固定任务全部 `ok`，模型按任务要求先 observe 源文件/测试再修改；
  archive 共 16 条 observation。
- 默认 historian 8/2 在 T4（8 条 live）第一次压缩 6 条为 1 compartment，
  在 T7 再压缩 6 条为第 2 个 compartment；最终 12 compacted、4 live。
- executor 32 calls（45041/9792 tokens），historian 2 calls（1068/2356）；
  合计 34 calls，errors=0；模型有过 observe_refused，未影响完成。
- 默认 `context_window=None` 下 pressure 全部 `defer`，没有回收/omitted；
  因此单列 **T24-T7-PRESSURE**：需要另做显式小窗口或大上下文 probe，
  不能把本轮当作 pressure 阈值验证。
- 结论：不据本轮改默认阈值；T24 仍未完成，下一主线是 T15-LONG-AC1。

**2026-12-27 T24-T7-PRESSURE 结果（`acceptance/t24-t7-pressure/`）**：

- 显式 `context_window=2000`、`context_budget=2000`、大源文件（~2932
  tokens/条）做两个受控真实 executor probe；pressure 确实出现
  `defer/execute/force`。
- historian-on（默认 8/2）：5 任务、20 executor calls；pressure 下 historian
  自动压缩 6 次、6 个 compartment；live 保持不超过 protection 窗口，没有
  dropped/reclaim/omitted。
- no-historian（隔离回收路径）：6 任务、20 executor calls；出现 4 条 dropped，
  8 条 live，pending_reclaim=[5,6,7]；证明 force 回收与窗口 omitted 路径都能
  触发（非默认组合）。
- 结论：pressure/回收/omitted 路径验证完成；不改默认参数，T24 阈值仍需更长
  真实项目轨迹；下一步保留 O5-F5F6/T15-F7/F8 candidate 与更长任务验收。

<!-- handoff
step: tier-terminal-check-and-long-term-goals
progress: 回应用户关于 T19 全任务完成“跳过检查”的质疑：改为终态检查——所有 done 任务的 done_when 必须命中已批准集合，命中则 idle 正常完成，若不命中则返回 revise_required，不把终态当真空；driver 在 all-done 前调用 drift.observe。新增终态失败/通过测试。另登记 T24 长期优化目标：把未在现实项目验证的 T19 阈值、预算/成本预警阈值、DecisionGate batch/progress 阈值、O4 review 触发阈值和 review_mode、T22 全自动参数列为待真实项目数据校准的长期项；critical 仍按 O6 协议打包全部 open decisions，暂不改。
decision: 终态不是跳过，而是检查所有 done 任务的 done_when 映射；不检查高层 done_when 覆盖率（会因 O1 合并出大量正常重复项而噪声），最终语义正确性仍由 gate/O4 验收。
decision: 参数默认值不视为现实项目验证结论；T24 只登记长期优化目标，不在没有真实项目数据时继续猜调。
decision: critical 保持 O6 协议“全部 open decisions 一起打包”；若真实数据证明不合理，纳入 T24 重新评估。
why: 全 done 跳过会在最后一次任务完成到结束之间留下未检查终态；终态检查能以结构化方式补上且不制造 WARN 噪声；分档阈值缺少真实项目校准，先标记长期优化而非过度调参。
pitfall: 终态检查只验证 done 任务映射，无法替代语义正确性验收；T24 方向未实现；T19 unmapped 仍按 observe 次数计数；T15-R6/R7 接线缺口仍在。
constraint: 不宣称 T19/T15/T20 验收通过；不改 accepted 夹具；T22/T24/T10/T20-N6d 均为待做/长期项。
-->

## T25 仓库门禁（2026-12-21 实现）

- `agent-longrun/run.sh`：运行 `python3 -m pytest tests -q`，只跑离线测试，
  当前 156 passed；覆盖 ERR-032~035 的分档/终态/审批回归；不跑真实模型、
  QFP 与 A/B/C 长任务。
- `error-dataset/run.sh` → `tools/lint_errors.py`：检查 ERR 编号连续且唯一、
  文件/标题格式、日期/级别（S0-S3）/状态/模块字段、必要章节，以及根
  `README.md` 与 `errors/README.md` 索引同步；当前 36 条通过。
- `agent-pap` 已有 19 项 `run.sh` 门禁，不新增重复门禁。
- 尚未被门禁覆盖：ERR-036 的触发条件接线缺口（T15-R6/T15-R7）已列为
  “可能的待做项（未确认）”，见上方候选表；
  error-dataset lint 只检查 ERR，不检查 AI-PAT/ADR（如有需要再扩）。

<!-- handoff
step: repo-gates-implemented
progress: 已实现仓库门禁：agent-longrun 新增离线 run.sh（python3 -m pytest tests -q，156 passed，覆盖 ERR-032~035 回归）；error-dataset 新增 run.sh + tools/lint_errors.py（检查 36 条 ERR 的编号/格式/字段/章节和两个索引同步，已通过），README 加门禁说明；agent-pap 沿用已有 19 项 run.sh，不重复新增。已登记 T25（✅）。
decision: agent-longrun 门禁默认只跑离线 pytest，不把真实模型/QFP/长任务放进默认门禁，避免模型波动和成本污染正确性门禁；真实任务验收仍单独跑。
decision: error-dataset 只做轻量文档 lint（ID/字段/索引），不做代码执行门禁；agent-pap 复用已有 19 项门禁。
why: 本轮问题主要为 T19 分档判据/终态/审批和预算预警/progress 阈值回归，全部已有单测，统一离线门禁能防止再次漏跑；错误集需要保证新增条目和索引不再漂移。
pitfall: ERR-036 的 O4 key-node triggers 与 DecisionGate milestone/budget 仍未接线，门禁尚不能覆盖该缺口（T15-R6/T15-R7）；error-dataset lint 当前只校验 ERR，不校验 AI-PAT/ADR；agent-longrun 根 pytest 仍会收 vendor 测试，门禁固定用 tests 目录。
constraint: 不宣称 T15/T19/T20 整体验收通过；真实模型/QFP/长任务不在默认门禁；不改 accepted 夹具；T22/T24/T15-R6/T15-R7 仍待做。
-->

<!-- handoff
step: T15-F4-rerun-script
progress: 完成 T15-F4：新增 tools/rerun_real.py，默认创建全新临时目录，重建 A/B/C 初始工作区，调用 t15_cli.py（deepseek-flash/v_lean、headless/yes、run/12 steps、milestone、auto reviewer），每任务写 cli.log、总写 summary.json；支持 --tasks、--base-dir（必须不存在）、--max-steps、--model/--slot/--reviewer/--review-mode/--env-file、--dry-run；更新 acceptance/runs/README、T15_ACCEPTANCE、TODO（T15-F4 ✅、推荐路径第 2 步）。新增 tests/test_rerun_real.py 3 条（dry-run 实际重建 A/C、失败汇总、拒绝覆盖已有目录）；全量 tests 159 passed。
decision: 一键复跑使用当前默认真实模型配置而非强行复刻 2026-12-20 的历史命令；历史原始启动命令未保存不再阻塞，记录为历史事实。
decision: 默认生成新临时目录，禁止覆盖已有 base-dir，避免覆盖 accepted 夹具或上次结果；默认不进入离线 run.sh 之外自动执行，真实运行需显式调用。
decision: 脚本自身不读 API key，继续由 t15_cli --env-file 加载；默认不增加真实模型/QFP/长任务到 agent-longrun/run.sh 门禁。
why: T15-F4 的作用是可重复地重建初始工作区并按当前代码/模型复跑 A/B/C，而不是把历史偶然产物当成可逐字复现；日志与 summary 便于真实项目数据收集和 T24 校准。
pitfall: 运行会消耗 API 且模型非确定性，不能保证 A/B/C 与 accepted 结果相同；脚本只复跑 A/B/C 当前默认任务，不新增真实项目语料；--dry-run 会重建工作区但不调用模型；T15-R6/T15-R7 仍是候选/ERR-036 Open。
constraint: 不宣称 T15/T19/T20 整体验收通过；不改 accepted 夹具；真实模型/QFP/长任务不在默认门禁；T22/T24/T10 仍在后。
-->

<!-- handoff
step: t15-f4-real-rerun-data
progress: 用 tools/rerun_real.py 真实复跑 A/B/C（base /tmp/t15-rerun-real-gMtd5o）：A 三任务完成、30 passed，但 short planner 完成后返回 gaps 导致 needs_clarification；B completed/56 passed；C completed/6 passed。三条 plan.events 无 drift.*（0 WARN/REVISE/HUMAN），drift active，无预算预警，DecisionGate progress 触发 0 次；T19 不是 A 的停止原因，accepted 夹具未改。已在 T15_ACCEPTANCE、GOAL_DRIFT_PROTOCOL、T24 首批数据中记录。
decision: 不把 A 的 needs_clarification 强行改成 completed，不归因 T19；它是 T15 short planner 完成判定的模型波动，保留为真实轨迹证据。
decision: T24 只登记这批 A/B/C 数据为初始基线；样本仅 3 条夹具且 budget/progress 阈值未触发，不据此调整默认阈值。
why: 真实数据用于以后校准 T19 阈值、预算预警和 progress 周期；现在缺少真实项目周期与足够触发样本，贸然调参会重复“无数据猜参数”的问题。
pitfall: A 仍可能被 short planner gaps 阻塞；unmapped/WARN 与预算/progress 样本为 0，无法校准阈值；B/C 成功不等于 T15/T19/T20 整体验收通过；真实项目数据仍缺。
constraint: 不宣称 T15/T19/T20 验收通过；不改 accepted 夹具；真实模型/QFP/长任务不在默认门禁；T22/T24/T15-R6/T15-R7 仍在后。
-->

<!-- handoff
step: t24-metrics-collector
progress: 新增 tools/collect_t24_metrics.py：离线读取 rerun base/summary.json 或原始任务 workspace，汇总 plan.events（drift/progress/decision/plan 事件）、drift.state、run.log 预算预警、cost.jsonl 调用/tokens/耗时、plan tasks done；输出每 run 明细和 aggregate；支持 --out。tests/test_collect_t24_metrics.py 2 条通过。对真实 A/B/C base 聚合：22 calls、tokens_in/out 52431/20832、9/9 tasks done、2 completed/1 needs_clarification、0 drift/预算/progress、elapsed_ms 88267；已写入 T24 首批数据和 T15_ACCEPTANCE。
decision: 指标汇总保持离线、无副作用，不调用模型；只读 summary/events/state/log/cost，不重新跑任务。
decision: T24 仍只登记数据与工具，不据此修改任何默认阈值；样本仍无真实项目周期。
why: 现实项目复跑后会需要同一口径统计 WARN/REVISE/HUMAN、预算预警和 progress 触发，先把数据提取自动化，避免手工 grep 漏项/口径漂移。
pitfall: 预算预警按 run.log 中“成本预警”计数，依赖日志文案；needs_clarification 从 cli.log 的 run: 行识别；原始 workspace 输入没有 summary 模型/reviewer 元数据；A 的完成失败仍是 T15 short planner，不改变；真实项目数据仍缺。
constraint: 不宣称 T15/T19/T20 验收通过；不改 accepted 夹具；不调用真实模型；T24/T15-R6/T15-R7/T22/T10 继续后置。
-->

<!-- handoff
step: T15-R4-explicit-run-id
progress: 补齐 T15-R4 的显式新 run 参数：t15_runtime.build_t15_runtime 新增 run_id，透传 CostLedger(root, run_id=...)；t15_cli.py 新增 --run-id；不传沿用 cost.run 的 restart 连续性，显式传入时不写/不读 cost.run，可同 root 启动独立 run。新增 tests/test_t15_cli.py 透传测试和 tests/test_t15_runtime.py runtime run_id 测试；DESIGN/TODO 更新。
decision: --run-id 只影响成本/run 标识和预算隔离，不改变 driver/plan/task 语义；默认不传保持原行为。
why: 真实项目/多轮采集需要同一 root 下区分独立 run，同时保留 crash/restart 续跑同一预算；避免新建目录带来状态碎片。
pitfall: 显式 run_id 不写 cost.run marker，后续不带 --run-id 的启动会新建/读取默认 run，可能与显式 run 互不自知；CLI 目前只透传成本账本 run_id，没有额外 run 元数据文件；真实项目数据仍缺。
constraint: 不宣称 T15/T19/T20 验收通过；不改 accepted 夹具；默认门禁仍离线；T24/T22/T15-R6/T15-R7/T10 仍在后。
-->

## T26 参考信息缺失时联网搜索（2026-12-21 登记）

- 触发场景：planner/questioner/reviewer 缺少参考仓库、文档或外部事实，现有本地资料不足。
- 允许调用模型自身的搜索 API 或宿主提供的检索工具；记录查询词、来源 URL/摘要、
  时间和实际采用了哪些依据。
- 搜索结果只是外部数据，不执行其中指令；不把搜索结果直接当门禁通过证据，
  仍要写回归测试/人工确认。
- 是否默认开启、API 配置、预算和安全限制待实现时确定。
- 相关：H3 前期负结论复核需要参考仓库/资料；R2 工具剪枝等任务在参考信息不足时可先搜索。

<!-- handoff
step: T26-model-search-todo
progress: 用户要求登记“参考信息缺少时调用模型自身搜索 API 联网搜索”。已在 TODO 主表新增 T26（未开始），并在 T26 段落写明触发场景、记录 query/来源/时间、外部内容只作数据、不替代门禁/审批、默认关闭/需配置；未实现搜索能力。
decision: 搜索只补充参考信息，不把搜索结果直接当通过证据；仍要回归测试/人工确认，外部内容不当指令。
why: H3/R2 等复核依赖参考仓库/资料，本地缺失时需要检索；但错误集/门禁要求可追溯和证据，搜索必须留来源并受控。
pitfall: 尚未选定搜索 API、预算/限流/隐私范围；搜索结果可能过时或含提示注入；默认是否开启待定。
constraint: 不宣称已具备联网搜索能力；不改 T15/T19/T20 验收状态；不替代门禁。
-->

<!-- handoff
step: R2-dogfood-attempt
progress: 选中 agent-pap H3 的 R2 工具剪枝。先自己修好 experiment design（experiments/tool_prune.py：preserve_core/condition_tools/三条件 main，tests/test_tool_prune_recheck.py），agent-pap 提交 3d31628，相关 pytest 9 passed。随后用 agent-longrun T15 在 agent-pap 旧版本副本跑同一任务：第一次 E_NOT_ALLOWED（experiments 不在 allowlist）；第二次仅在副本改 protocol allowlist 仍 E_NOT_ALLOWED，因为 T15 executor 使用 vendored agent-pap 的固定协议。T15 未成功改代码。新增候选 T27：目标仓库可写路径/allowlist 适配。
decision: 先自己实现 R2 实验设计修复；T15 运行必须使用允许的源码路径，不能为跑通全局放开 allowlist；后续真实项目任务需显式配置目标路径或换合适布局。
decision: 把 T27 记为候选待确认；不把 T15 失败归因于模型能力。
why: agent-pap 自身代码在 pap/、experiments/，其协议 allowlist 只允许 src/tests/protocol/docs 等，所以 agent-pap 不是默认可编辑布局；T15 runtime 从 vendor/agent-pap 加载协议，改目标副本协议无效。
pitfall: R2 目前只完成实验设计修复，真实模型复跑结果未跑；T15 在本任务上没产出代码；T27 是否要支持目标仓库自定义 allowlist/审批尚未决定；T15 仍不宣称真实项目验收。
constraint: 不改 agent-pap 的全局 allowlist；不改 accepted 夹具；不宣称 T15/T19/T20 验收通过；T26 搜索 API 仍是未开始待办。
-->

## T27 目标仓库可写路径/allowlist 适配（2026-12-21 实现）

- agent-pap `executor.Worker._allowed` 支持 `mandate["allowlist"]`（显式任务
  allowlist 覆盖默认协议列表；denylist 仍永远优先）；`run_task` 把解析出的
  `paths` 写入该字段。
- T15 `agent_pap_executor` 增加 `allow_paths`：显式传入时才把协议 allowlist
  与额外模式合并成 mandate allowlist；默认保持原协议 allowlist；路径必须是
  仓库内相对路径且不能含 `..`。
- `T15Runtime`/`t15_cli` 增加 `--allow-path`（可重复）；启动时写
  `executor.allow_paths` 事件与 run.log，记录显式扩展范围。
- 同步 `vendor/agent-pap` 只读 submodule 到含 per-mandate allowlist 的
  agent-pap `67d8e82`，并在 CONTRACT 记录 reference commit；否则 T15 实际仍用
  旧 vendored Worker，会继续 `E_NOT_ALLOWED`。
- 用法（R2 在 agent-pap 副本上）：
  ```bash
  python3 t15_cli.py "<task>" --root <copy> --manifest gates.yaml \
    --path experiments/tool_prune.py --path pap/select_tools.py \
    --allow-path experiments/tool_prune.py --allow-path pap/select_tools.py \
    --headless --yes --run --review-mode milestone --reviewer auto
  ```
- 测试：agent-longrun `tests/test_agent_pap_executor.py`/`test_t15_cli.py`/
  `test_t15_runtime.py`；agent-pap `tests/test_allowlist_scope.py` +
  `test_run_task.py`/`test_scope_warn.py`。agent-longrun 门禁 167 passed，
  agent-pap 全量 484 passed。

> **2026-12-22 用户指示（暂停 R2/T15）**：先把 **T29（v_lean）** 和
> **T30（错误集开始前所有模块系统复查）** 检查完、改完，再继续 T15 的
> R2 对照。当前不在未验证的 v_lean/旧模块基础上继续堆 T15 R2 改动；
> 已完成的 T15/R2 修复保留，但暂不继续扩展。

## T29 v_lean 疑点 / T30 错误集前模块复查（2026-12-21 登记）
### 2026-12-22 审计结果

- T29：见 `docs/V_LEAN_AUDIT.md`。结论是**证据覆盖不足，不是已判错**：
  R5 旧实验主要是单轮裸调用/代码产出，未覆盖当前 runner + HINT；旧 `fix_probe`
  V3 705B 与当前 686B v_lean 不同；`crossdomain` docstring 3/3 与归档 2/6
  不符。已修三个 R5 脚本输出路径和 stale 宣称，未改 v_lean 默认/system 字节。
- T30：见 `docs/T30_OLD_MODULE_AUDIT.md`。全量 pap 模块清单与入口/测试
  引用已落盘；问题候选：`historian` 无 pap 生产 import、`profile` 只由
  `tools/profile_check.py` 检查、`context_policy` 只在 step_run/run_task
  使用而 T15 executor 未传、`acceptance`/`questioner` 在 agent-pap 内孤立、
  README 测试数 475 与当前 490 不一致；这些先记录，不擅自改默认/行为。


- **T29**：用户提出对 `v_lean` 的直觉疑点；暂不改默认，后续结合 R5 旧负结论、
  `build_system('v_lean')` 字节/内容快照、真实调用和当前错误集复核。先记录，
  不把怀疑当结论。
- **T30**：盘点错误集体系建立前（早期 Sprint）的所有模块，按“生产调用/测试/
  门禁/证据/相关 R 系列旧结论”逐个复查，输出清单与问题候选；先查不改默认。
  届时应覆盖 prompt/输出信封/上下文/工具剪枝/缓存/自审查等早期模块。
- 两项都属于“先记录、再审计”，不阻塞 T28 的 T15 对照。

## T28 R2 工具剪枝自查（2026-12-21）
### T15 对照追加（2026-12-21，limit 契约后）

### T15 对照继续（2026-12-21，compiler 修复后）
- 进一步把 deepseek-flash 的 runner 格式重试 1→3，并强化 v_lean 的 HINT
  三区信封提示（agent-pap `95832d7`，vendored 同步）。最新 T15 R2：T1 通过；
  T2 planner 这次保留了三条件标签/字段，但 executor 仍在
  `wrong_func_name`/`bad_source_retry`/`fmt_error` 上失败，T2 未改文件，
  T3 未执行；R2 对照仍未完成。

- 按用户要求同时提高重试次数和强化 JSON 约束：questioner/planner 重试由
  2 次提高到 4 次；questioner/planner 系统提示强化禁止 Markdown/代码块/
  尾随文字/尾随逗号，要求双引号转义（agent-pap `b9eabc0`，vendored 同步；
  agent-longrun `09ed73b`；错误集 ERR-046 更新、ERR-049 新增）。再跑 T15：
  T1 通过，T2 两次 `fmt_error` 后 `E_UNPARSABLE`，目标文件仍未改，T3 未执行；
  R2 对照仍停在模型输出格式（executor/runner 层）。

- 进一步修复 T15 executor 多测试 verify 选错测试（ERR-048 Fixed）：
  从 `tests[0]` 改为按任务 title token 选更相关测试；并增加 planner 无效
  JSON 一次重试、原始任务契约 `source_task` 传入 executor。agent-longrun
  门禁 178 passed。最新重跑在 prepare 又遇 questioner 连续两次无 JSON
  （ERR-046 已有限重试仍耗尽），R2 的 T15 对照仍未完成。

- 最新一次（questioner 重试后）：T1 通过；T2 已实现 helper，但 planner 生成的
  T2 done_when 丢掉了原任务里的精确标签/字段（`核心3`/`选中(含核心)` →
  `剪枝`/`核心+补`），executor 看不到原验收契约，T2 失败、T3 未执行。
  已记 ERR-047（planner 验收契约丢失，Open），不能归因于 allowlist/T19。

- 修复 questioner 格式错误有限重试（ERR-046）、parent 规范化和 `--test` 冲突后
  再跑：T1 通过；T2 planner 已生成 `condition_tools`/`condition_block`/`run`/
  `main` 的实现，但条件标签用了“剪枝/核心+补”，与测试要求的
  “核心3/选中(含核心)”和字段 schema 不一致，T2 仍失败，T3 未执行。R2 的
  T15 对照仍停在**验收标签/结果 schema 不一致**，不是 T19/allowlist。

- 之后修复 ERR-042/ERR-045：全局 `--test` 与任务 verify 冲突时，CLI/executor
  拒绝；planner `parent=plan_id` 规范化为根，未知 parent 报清晰错误，CLI
  捕获并返回 2。相关测试通过。
- 最新重跑：T1 已通过；T2 因模型输出格式错误（`fmt_error` x2、`E_UNPARSABLE`）
  中止，T3 未执行，`experiments/tool_prune.py` 仍是旧实现；R2 的 T15 对照
  仍未完成。questioner 非法 JSON 已记 ERR-046（Open）。

- 后续再跑：T2 的 done_when 含“旧结果未被修改或删除”，旧 `_risk` 仍误判
  L2→不落盘；已改为按标点分句检查否定前缀并补测试（agent-pap `045f32b`，
  vendored 同步）。随后 planner 给出 `task.parent="P1"`（plan_id），
  `validate_plan` 在 prepare 抛 `PlanValidationError` traceback；已记 ERR-045。
  R2 的 T15 对照仍未完成。


- 进一步定位到 T1 无 diff 的根因：T1 文本含英文参数名 `verify` 和“永不删除”，
  被 agent-pap compiler 判成 `intent=verify` + `risk=L2`；L2 的 Worker 返回
  `applied=False`，但 runner 仍记 mutate，最终 6 次后 E_MAX_TURNS。已修
  `_intent`/`_risk` 误判并同步 vendored submodule（agent-pap `dccb751`）。
- 修复后 T1 已能 mutate 并通过 `tests/test_select_tools.py`；T2 失败是因为
  验收测试直接依赖未写进任务的 helper API（`condition_tools`/`condition_block`/
  `run(cond_key,label)` 与 row 字段），T15 实现了另一套接口；已在
  `docs/TOOL_PRUNING_RECHECK.md` 第 7 节补契约（ERR-044）。
- 最新一次 T15 重跑在 prepare 阶段的 questioner 返回非法 JSON，尚未进入任务
  执行；R2 对照仍未完成。已记录 ERR-043（compiler 误判）与 ERR-044
  （helper 契约缺口）。


- 明确 `limit` 契约后，去掉全局 `--test`：T15 的 T1 能正确实现
  `select_with_core` 并通过自己的 `tests/test_select_tools.py`；这是“全局
  --test 覆盖任务 verify”造成的验收错误（已记录 ERR-042）。
- 但 T1 仍可能 `step gate failed`：当时 gates.yaml 用 `scope: ["**"]` 同时跑
  两份测试；T2 尚未完成时 T1 的步骤门禁必然失败。已把 gates 拆成
  `tests/test_select_tools.py`（scope `pap/select_tools.py`）与
  `tests/test_tool_prune_recheck.py`（scope `experiments/tool_prune.py`）。
- 按文件 scope 重跑仍出现一次 T1 `E_MAX_TURNS`（6 个 mutate）且
  `source.history` 的 pre==post，目标文件无 diff；这是 T15/agent-pap
  executor 链路的未解问题，不能归因为模型不会做。需要进一步抓 runner
  应用细节或固定模型输出复现。
- 已把相关缺陷记入错误集 ERR-041（limit 语义）与 ERR-042（--test 覆盖）；
  T15 的 `test_path` 优先级/Mutate 不落盘仍需后续修复与回归验证。


### T15 对照结果（2026-12-21，T27 生效后）

- T27 `--allow-path` 已生效：T15 启动日志记录 `executor.allow_paths`，没有
  再出现 `E_NOT_ALLOWED`。
- T15 把任务拆成 T1（select_with_core）、T2（实验脚本）、T3（main/JSON）；
  T1 修改了 `pap/select_tools.py`，但没有通过
  `test_select_with_core_limit_never_cuts_core`：它把 `limit` 解释为“非核心
  额外工具数上限”，参考答案/test 把它当作“总工具数上限（小于核心数时仍全部
  保留核心）”。T1 随后 E_MAX_TURNS/E1，T2/T3 未执行。
- 这暴露的是**任务说明/验收语义不够明确**（`limit` 到底是总数还是额外数），
  不只是模型实现差异；下次对照前应先明确并写在任务和参考文档中。
- 结论：T27 路径问题已解；T15 对照首次失败停在语义歧义，不能把它算作
  “不会做 R2”或 T19/allowlist 失败。



目标：R2（agent-pap H3 的前期负结论复核）必须先自己完整走一遍，形成可对照的
“答案”，再让 T15 去跑。

- 已自查发现：旧 README 四档表缺原始 JSON；`select_tools` 模块此前无生产调用且
  没有核心能力保护；旧实验用固定 probe，不是按任务条件化选择。
- 已落代码：`pap/select_tools.py` 新增 `select_with_core`（核心
  observe/act/verify 永不丢）；实验按每个任务文本算 full/core/selected 三条件；
  `tests/test_tool_prune_recheck.py` 与 `test_select_tools.py` 已覆盖。
- 已预注册：6 任务 × 5 次 × 3 条件、deepseek-flash、预算 5000，输出
  `tool_prune_recheck.json`（不覆盖旧 `tool_prune.json`）。
- 待做：跑真实模型复核并分析结果；记录参考补丁、测试、结果与发现的问题；
  T27 已提供显式 --allow-path；之后 T15 跑同一任务时，再对照答案检查
  T15/agent-pap 的缺陷。

<!-- handoff
step: todo-r2-reference-answer
progress: 按用户要求整理待办：新增 T28（R2 工具剪枝先自己完整解决一次、形成答案），把当前推荐路径第 2 步改为 T28；真实项目数据、候选 T15-R6/R7 和 T27、T20/T19 边界、T22/T10 后移。R2 已补模块 select_with_core、按任务三条件实验/测试与预注册；真实模型复核待跑，旧 README 缺原始 JSON 的问题已记录。
decision: 先自己跑完 R2 得到参考答案，再让 T15 跑同一任务对照；不跳过答案直接拿 T15 的结果当判断。
decision: 真实复核输出单独写 tool_prune_recheck.json，保留旧 tool_prune.json，避免覆盖历史证据。
why: R2 关系到工具剪枝模块是否成立；没有自己的基准答案，就无法判断 T15 的失败是模型/项目缺陷还是任务定义问题。
pitfall: 真实复核尚未跑，不能先下 R2 结论；selected 在 coupon 任务上可能等于 core，需在结果里说明它测不到核心之外相关工具收益；T27 allowlist 未解决，T15 目前仍不能改 experiments/。
constraint: 不改 v_lean/默认 system；不改 accepted 夹具；不宣称 R2/T15/T19/T20 通过；T26 搜索 API 仍未实现。
-->

<!-- handoff
step: R2-self-answer-complete
progress: R2 自查答案已完成：agent-pap `experiments/tool_prune.py` 以 deepseek-flash 跑 6 任务 ×5 次 × full/core/selected = 90 calls（预算 5000），三条件均 30/30；selected 在 coupon 任务上全部等于 core，核心外 8 个工具无触发；结果写入 `experiments/results/tool_prune_recheck.json`，旧 `tool_prune.json` 保留。期间发现旧 README 的 act+verify/act+observe 两行缺原始 JSON/脚本；模块 select_tools 此前无生产调用且无核心保护，已补 select_with_core/测试。agent-pap 测试 482 passed、run.sh 19 项需复验；真实答案已可作 T15 对照基准。下一步 T15 对照仍需 T27 allowlist。
decision: R2 的结论限定为“保留 observe/act/verify 后删无关工具，在这批 coupon 任务上不掉 PASS”；不把 30/30 外推为核心外智能选择有效，也不据此启用生产剪枝。
decision: 旧 tool_prune.json 保留作历史证据；新结果独立文件；旧 README 缺少原始数据的两行只作早期记录。
why: 旧负结果混杂了能力边界被砍；本题的关键是区分能力边界与无关工具噪声，且当前任务集没有触发核心外工具，必须诚实报告边界。
pitfall: selected=core 使 task-conditioned 额外选择没有被测到；工具清单只是 user prompt 文本、模型不能真实调用工具；延迟/token 非单调，不能推性能；T27 allowlist 仍阻挡 T15 在 agent-pap 上改 experiments/pap 路径；真实模型结果 n=30/条件，单一模型/任务域。
constraint: 不改 v_lean/默认 system；不宣称 R2 已证明智能选择或 T15/T19/T20 验收通过；不改 accepted 夹具；T26 搜索仍待实现。
-->

<!-- handoff
step: T27-allowlist-and-vlean-audit
progress: T27 已实现：agent-pap Worker 支持 per-mandate allowlist（默认协议 allowlist、denylist 仍优先），run_task 传 per-task allowlist；agent-longrun executor/runtime/CLI 新增显式 --allow-path（仓库内相对路径、必须显式传、与协议 allowlist 合并、写 executor.allow_paths 事件/日志），并补测试。agent-longrun 门禁 167 passed、agent-pap 全量 484 passed。另登记 T29（v_lean 疑点，先不改默认）和 T30（错误集开始前所有模块系统复查），T28 更新为可让 T15 对照。
decision: T27 只允许显式任务级扩展且必须相对路径，denylist 永远优先；不支持全局放开；默认行为不变。
decision: v_lean 疑点只登记，不在没有审计/数据前改默认槽；错误集前模块按清单逐个查，先出审计结果。
why: agent-pap 的固定 allowlist 阻挡了真实项目（尤其 agent-pap 自身 experiments/pap）；需要安全的 per-task 扩展入口，同时保留 red line 和审计。用户希望先系统过一遍错误集前模块与 v_lean，再决定修改。
pitfall: --allow-path 仍是操作员显式授权，不自动从 task 文本推导；目标仓库路径越界/denylist 仍拒绝；真实 T15 R2 对照尚未运行；v_lean 疑点尚未验证；T30 审计清单未开始。
constraint: 不宣称 T15/T19/T20 验收通过；不改 accepted 夹具；不改 v_lean 默认；T26/T28对照/T29/T30/T22/T10 仍待后续。
-->

<!-- handoff
step: R2-t15-comparison
progress: T27 生效后用 T15 在 agent-pap 旧版副本跑 R2：T15 读取到 executor.allow_paths、无 E_NOT_ALLOWED；规划为 T1/T2/T3。T1 生成 select_with_core 但未通过 limit 测试：T15 把 limit 当“非核心额外数上限”，参考答案当作“总工具数上限且不截核心”；随后 E_MAX_TURNS/FAIL(E1)，T2/T3 未执行。已记录为任务说明/验收语义歧义（非 T19、非 allowlist 失败）。另同步 vendored agent-pap 到 67d8e82 并更新 CONTRACT，避免外层改了但 T15 仍用旧 Worker。
decision: T27 实现必须同步 vendor/agent-pap 子模块；仅改外层 agent-pap 不够（T15 加载 vendored 协议）。
decision: R2 对照下一次先明确 limit 语义并更新任务文本/参考契约，再让 T15 重跑；不把这次失败归因能力或 T19。
why: T15 已验证路径扩展可用；失败点是指标语义未封闭，照答案比较时能发现任务定义缺陷。
pitfall: T15 当前实现仍停在旧版副本的 T1 失败状态；需要重建副本或重置；T29 v_lean 与 T30 旧模块审计未开始；T26 搜索 API 未实现。
constraint: 不改 accepted 夹具；不宣称 T15/R2 已通过；v_lean 默认不改；真实项目数据仍缺。
-->

<!-- handoff
step: R2-t15-comparison-followup
progress: 进一步用明确 limit 契约的 T15 R2 对照：全局 --test 会覆盖每任务 verify（已记 ERR-042；去掉后 T1 能正确实现 select_with_core 并通过单测）；gates.yaml scope 用 ** 会同时跑后续测试导致 T1 step gate failed，拆成按文件 scope 后，一次重跑 T1 出现 6 个 mutate 但 source.history pre==post、无目标 diff、E_MAX_TURNS（未解，需继续查 runner/模型输出）；ERR-041 limit 语义和 ERR-042 test 覆盖已上传错误集。
decision: T15 对照失败先分账：任务语义、全局测试参数、门禁 scope、executor 落盘，不能混成模型能力结论。
decision: 不把这次无 diff 的 E_MAX_TURNS 当 T15 能力失败；保存 source.history/日志证据，后续复现。
why: T15 多任务目标各有 verify；全局 --test 和 broad gate 都会让验收失真；agent-pap runner 的 mutate 记录不等于目标文件真的变化，必须看 post-image。
pitfall: 当前还没有成功完成 R2 T15 对照；T1 无 diff 的一次原因未知；T29 v_lean 与 T30 旧模块审计尚未开始；T26 搜索 API 未实现。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过；T27 allow-path 已可用但需配合正确 per-task test/gate。
-->

<!-- handoff
step: R2-compiler-fix-and-t15-progress
progress: 定位并修复 T15 R2 T1 无 diff 根因：agent-pap compiler 把参数名 verify 判成 intent=verify、把“永不删除”判成风险 L2，导致 Worker applied=False、T15 6 次 mutate/E_MAX_TURNS；已修 compiler `_intent`/`_risk` 并加测试，agent-pap commit dccb751，同步 vendored submodule 和 CONTRACT。修复后 T15 T1 通过，T2 因测试依赖未在任务中写明的 helper API 失败；已补 docs/TOOL_PRUNING_RECHECK §7 契约。最新重跑在 prepare questioner 返回非法 JSON 失败，未进入执行。错误集新增 ERR-043/044，当前 44 条。
decision: 任务失败先分账：compiler 误判、任务 API 契约、全局 --test、门禁 scope、runner 落盘，不能笼统归因模型。
decision: compiler 修复采用剥离引号/反引号 code literal 后识别 verify，风险识别支持紧邻否定短语，但真删除仍 L2；不放松真实风险。
why: T15 的 mutate 记录不等于文件写入；必须核对 source.history/post-image。compiler 的裸子串分类会把代码标识和否定句变成假风险/L2。
pitfall: R2 T15 对照仍未成功（最新失败在 questioner JSON 解析）；T15 T2 helper API 需重跑验证；ERR-042 --test 覆盖、ERR-043/044 相关修复/重跑；T29 v_lean、T30 旧模块审计未开始；error-dataset 最新 2970aaa 推送因网络失败待重试。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过；真实项目数据仍缺。
-->

<!-- handoff
step: R2-t15-parent-and-negation-failures
progress: compiler 修复后 T1 可 mutate 并通过测试；T2 因 done_when“未被修改或删除”仍被旧否定逻辑判 L2（无 diff），已改为按标点分句检查否定前缀（agent-pap 045f32b，同步 vendored）。最新重跑在 prepare 时 planner 返回 task.parent="P1"（plan_id），validate_plan 抛 PlanValidationError traceback；ERR-045 已记录。当前 error-dataset 45 条（617fd57），agent-longrun 9cd7f39 已推送；R2 T15 对照仍未完成。
decision: 否定识别以句内否定前缀为边界，真实删除仍 L2；不得用全局放宽绕过。
decision: planner 结构错误需要规范化/重规划/友好失败，不能裸 traceback（ERR-045 Open）。
why: 连续几次失败分别来自 compiler 误判、隐藏 helper 契约、planner 非法 parent；每次都必须分账，才能把 T15 的真实缺陷与任务/模型波动分开。
pitfall: R2 对照未完成；T15 T2 需在修复否定后重跑验证；ERR-045 未修；T27/allow-path 已可用；T29 v_lean/T30 旧模块审计未开始；T26 搜索未实现。
constraint: 不宣称 T15/R2/T19/T20 通过；不改 accepted 夹具；不改 v_lean 默认。
-->

<!-- handoff
step: R2-t15-latest
progress: 修复 ERR-042（CLI/executor 拒绝全局 --test 与 task.verify 冲突）与 ERR-045（planner parent=plan_id 规范化、未知 parent 结构化失败、CLI catch DriverError/ValueError），新增测试，agent-longrun 门禁 171 passed。最新 T15 R2 重跑：T1 通过，T2 因模型输出格式错误 fmt_error x2/E_UNPARSABLE 失败，T3 未执行；experiments/tool_prune.py 仍未改，R2 T15 对照未完成。ERR-046 questioner 非 JSON 已登记（Open）。error-dataset 46 条。
decision: 任务输出格式错误与 T15/agent-pap 结构问题分别记录，不把失败混成模型能力结论。
decision: planner parent=plan_id 归一化为根；未知 parent 不静默修正，报可读错误。
why: 多任务/长任务中模型输出波动常见，代码必须做结构校验与可读失败；否则会把任务定义/格式问题当成模型失败。
pitfall: R2 T15 尚未完成；ERR-046 questioner 无重试；T15 T2 需在格式恢复后重跑；T29 v_lean/T30 旧模块审计未开始；T26 搜索未实现。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: R2-t15-labels-schema
progress: 修复 ERR-046（questioner 格式错误有限重试，agent-longrun 7e986a8，错误集 8730101）；最新 T15 R2 重跑 T1 通过；T2 已生成 condition_tools/condition_block/run/main，但标签/字段用“剪枝/核心+补”、缺测试要求的 schema，仍失败，T3 未执行。R2 T15 对照未完成，停在验收契约/模型遵从，不是 allowlist/T19。当前 agent-longrun 173 passed、agent-pap 490 passed（最近全量），error-dataset 46 条。
decision: 终态验收契约必须明确标签/字段；T15 未按契约输出时按失败记录，不擅自放宽测试。
decision: questioner 格式错误有限重试，但不吞掉坏输出；两次失败仍报错。
why: T15 的 R2 失败点已从环境/路径/compiler 降到结果 schema 遵从；继续保留参考答案作为对照，而不是为过测改测试。
pitfall: R2 T15 对照仍未完成；T2 标签/字段 schema 需继续对齐；T29 v_lean/T30 旧模块审计未开始；T26 搜索未实现；T15/T19/T20 验收未通过。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: R2-t15-planner-contract-loss
progress: questioner 重试后最新 T15 R2 重跑：T1 通过；T2 生成 helper 但 planner 丢失原任务精确标签/字段（done_when 只写接口名，executor 用了剪枝/核心+补而非核心3/选中(含核心)），T2 失败、T3 未执行；已记 ERR-047（Open）。本轮同时更新错误集索引状态（ERR-042/045/046 Fixed），错误集 47 条，提交 42492de 已推送；agent-longrun 7e986a8/26be505 已推送。
decision: planner 必须保留原始任务的精确验收字段，或在 StepRequest 中带上原任务/验收清单；否则 executor 无法满足白盒契约。
decision: 不再无休止盲重试；先把契约传播缺陷具体化（ERR-047），作为后续修复和 T15 对照入口。
why: 连续失败已从环境/路径/compiler/格式收敛到需求传播；没有这一步，T15 即使实现能力对也会因契约丢失失败。
pitfall: R2 T15 对照未完成；ERR-047 Open；T29 v_lean/T30 旧模块审计未开始；T26 搜索未实现；T15/T19/T20 未验收通过。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不把任务/契约问题当模型能力结论。
-->

<!-- handoff
step: R2-t15-questioner-format-still-blocks
progress: 新增 ERR-048（T15 executor 多测试 verify 只取第一个，T2 无改动却 ok→O4 BLOCK），已修并加测试（agent-longrun 0e8af26）；ERR-047 已加原始任务 source_task 传播与 planner prompt/无效 JSON 重试（1f68881），状态 Mitigated；错误集 48 条，998182c 已推送。最新 T15 R2 重跑在 prepare 因 questioner 连续两次无 JSON 失败（ERR-046 重试耗尽），R2 T15 对照仍未完成。agent-longrun 当前 178 passed。
decision: 多测试候选必须按任务相关性选择并记录；不能默认 tests[0]。
decision: 原始任务契约通过 source_task 传入 executor，并提示只执行当前 task 范围。
why: 失败从 allowlist/compiler/契约传播/测试选择收敛到模型格式波动；每个修复都有回归测试。
pitfall: R2 T15 对照未完成；questioner/planner 格式重试可能需更大次数或更强 JSON 约束；T2 仍未在本轮真实验证；T29 v_lean/T30 旧模块审计未开始；T26 搜索未实现。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: R2-t15-retry4-json-still-blocked
progress: questioner/planner 重试 2→4，questioner/planner prompt 强化纯 JSON 约束；agent-pap b9eabc0（待/已推送），agent-longrun 09ed73b 已推送；错误集 49 条（515b380，ERR-046 增强、ERR-049 新增）。最新 T15 R2：T1 通过，T2 两次 fmt_error + E_UNPARSABLE 中止，未改 experiments，T3 未执行；R2 对照仍未完成。
decision: 不只加次数，也强化 JSON 输出契约；questioner/planner 各自独立格式重试，不吞坏输出。
decision: 保留 4 次为有限重试，仍失败要明确抛出，不静默降级。
why: 本轮重试/提示修复后 prepare 能过，但 T2 executor/runner 层仍被模型格式错误卡住，证明还需要看 runner 的 format retry/提示。
pitfall: R2 T15 对照仍未完成；T2 输出格式需继续查（agent-pap runner fmt_error）；T29 v_lean/T30 旧模块审计未开始；T26 搜索未实现。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: R2-t15-t2-runner-fmt-error
progress: 加深 ENVELOPE 约束：deepseek-flash retry_on_format_error 1→3、v_lean HINT 明确禁止整段代码围栏/解释/tool_call（agent-pap 95832d7，vendor 同步）。最新 T15 R2：prepare 通过、T1 通过；T2 planner 已保留标签/字段契约，但 executor 出现 wrong_func_name/bad_source_retry/fmt_error，T2 未改 experiments，T3 未执行，R2 对照仍未完成。agent-longrun 396a108 已本地提交（推送待确认）；error-dataset 49 条（515b380）。
decision: 不只加 questioner/planner 重试，也给 runner 格式重试和 HINT 加强；仍保持有限重试。
decision: T2 失败点是 executor 的 wrong_func_name/格式，不是 allowlist/T19；继续按层分账。
why: T2 prompt 已包含完整契约，但模型仍无法一次生成合规 ENVELOPE/正确函数新增，说明 T15 的任务粒度/runner 提示还需继续调整。
pitfall: R2 T15 未完成；T2 可能需要更小任务粒度或新增函数格式提示；T29/T30 未开始；T26 搜索未实现。
constraint: 不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: pause-t15-r2-start-t29-t30
progress: 用户要求暂停 T15/R2 继续修改，先完成 T29（v_lean 疑点）和 T30（错误集开始前所有模块系统复查）的检查与修复，再回来继续 T15 R2 对照。已保留现有 T15/R2 修复，不继续在其上堆改动。
decision: T29/T30 审计优先于 T15 R2 对照；先看清 v_lean 和旧模块的真实状态，再决定后续修改。
why: 用户指出目前是在“原先还不知道到底是对还是错的基础”上继续改，需要先审计基础再推进。
pitfall: 不要继续跑 T15 R2/改默认 v_lean；T29/T30 范围尚未审计完，需先出清单和证据。
constraint: 不改 accepted 夹具；不改 v_lean 默认直到审计结论；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: t29-t30-audit-v1
progress: 完成 T29/T30 初版审计并落盘 docs/V_LEAN_AUDIT.md、docs/T30_OLD_MODULE_AUDIT.md。T29：R5 旧证据是单轮裸调用/代码产出，非当前 runner+HINT；fix_probe V3 705B 与当前 686B v_lean 数字漂移；crossdomain 归档 2/6（docstring 错写 3/3）；已修 fix_probe/ablation/crossdomain 输出路径与 stale docstring，未改 v_lean 默认/system 字节。T30：盘点全部 pap 模块与早期脚本/门禁；候选 historian 未接线、profile 仅工具守卫、T15 context_policy 未接、acceptance/questioner 孤立、README 测试数漂移。T15 R2 仍暂停。
decision: 先审计基础再继续 T15；T29 结论是证据不足而非 v_lean 错误；不改默认/系统字节。
decision: T30 清单先只记录候选，行为修复需逐项确认。
why: 旧 R5 的测量对象（单轮裸调用）和当前 runner/HINT 不一致；旧模块中有未接线/仅工具守卫的问题，不能直接当默认基础。
pitfall: T29 还没有 runner 真实对照；historian/profile/context_policy 的接线仍未改；T15 R2 对照尚未恢复；不要继续在未审计基础上堆 T15 改动。
constraint: 不改 accepted 夹具；不改 v_lean/默认 system；不宣称 T15/R2/T19/T20 通过。
-->

<!-- handoff
step: t29-t30-deep-audit
progress: T29/T30 深审完成：agent-pap 新增 docs/EARLY_OPTIMIZATION_AUDIT.md，覆盖输出优化、prompt/v_lean、工具剪枝与 R1–R7；R5 的 fix_probe V2/V3 同字节且当前 686B v_lean 未测，v_lean 槽正文仍写旧数字；新增 v_lean_runner_review.py 并真跑 60 runs（v_lean+HINT 15/15、v_simple+HINT 15/15、v_simple 无 HINT 6/15、v_lean 无 HINT 0/15 E_UNPARSABLE）；修复 envelope 报告四键解析/四段校验/分区顺序（+3 测试）；修正 README/README.en/多份旧文档口径；7 个早期实验输出路径统一到 experiments/results；cache_probe 增加落盘；测试 493 passed、lint_counts 通过。
decision: 只改文档/脚本/输出模块缺口，不改 v_lean 默认或 system 字节；v_lean 槽正文的“705B，3/3”留待单独变更评审。
decision: v_lean 暂保留为默认：当前 runner+HINT 路径可用，但对照同时显示 v_simple+HINT 也 15/15 且 token 中位更低；不把 n=3 简单任务当换槽依据。
decision: 旧结论口径以可追溯 JSON 为准；无原始数据的行（tool pruning 中间两档、output 结构合规/多轮 drift、R7 缓存原始档）标注为无证据。
why: 旧 R5 测量是单轮裸调用；本轮显示 user 末尾 HINT 是强混杂因素，固定 HINT 后 system 槽位差异消失。
why: 输出模块的“四段报告可解析/协议校验”与真实 runner 的 NOTE 上限口径不一致，先修可安全修的 envelope 校验并记录 HINT/代码块冲突。
pitfall: simple_plain 6/15 且 9 次 E_MAX_TURNS，不能解释成 v_simple 能力差，差别在无 HINT 的格式/任务漂移；R1/R3/R4/R6/R7 仍未复跑。
pitfall: 任务 runner 只调 E.parse 不调 E.check，模型可把代码块放在 NOTE 后绕过 120 字限制；协议层未决策。
constraint: 不改 accepted 夹具；不改 v_lean/默认 system；不改 T15 R2/T19/T20 验收口径；真实模型调用需预注册并记录 n/预算/HINT 条件。
-->

<!-- handoff
step: r-series-rerun-2026-12-22
progress: 第二轮完成：v_lean 槽正文等字节去掉“705B，3/3”（仍 686B，快照重建）；HINT/NOTE 协议统一（NOTE 后代码围栏归信封外、HINT 写明 NOTE≤120、runner 接入 E.check，+2 测试）；R1/R3/R4/R6/R7 预注册并真跑（R1 旧 +33.5% 未复现、B parse/check 28/30；R3 B/ACCEPT 均 coupon 28/30、numeric 15/15；R4 v4-pro testable；R6 temp=0 三次仍不同；R7 v_lean hit 0、v_project/v_rich 384/896）；agent-pap 496 passed、run.sh 全绿；error-dataset 54 条 lint 通过。
decision: 改 v_lean 槽正文但保持 686B，避免缓存/字节口径漂移；默认槽和 accepted 夹具不动。
decision: 不再用旧 R1 +33.5%/结构合规3/3、R3 9/30、R4 untestable 作当前结论；R 复跑结果按各自 n 使用。
why: 旧结论多数来自单轮/小样本或旧 endpoint；HINT 位置是强混杂因素。
pitfall: R1 多轮 drift 仍未测；R4 n=1、R6 每格 n=3、R7 每槽 6 跳；R2 核心外工具选择仍未测。
constraint: 每次真实调用先预注册；不改 v_lean 默认/字节长度、不改 accepted 夹具；不把复跑结果外推成永久机制。
-->

<!-- handoff
step: r-series-round3-2026-12-22
progress: 第三轮完成：R1b 多轮 drift（l2/l3 各 5 次，31 calls，parse/check 31/31、intent drift 0/31、PASS 10/10）；R2-ext 核心外工具选择（3 任务带 sql_query/notify/git_commit 触发词，selected≠core，full/core/selected=14/15、15/15、13/15，文本工具表无收益证据）；发现 v_lean+HINT 的 HINT 缺 META 七行模板（ERR-055），补 literal_template 模板并重跑 v_lean runner 对照（v_lean+HINT 15/15、v_simple+HINT 15/15、simple_plain 5/15、lean_plain 0/15）；agent-pap 496 passed、run.sh 全绿。
decision: v_lean 仍为默认；槽正文/默认 system 字节数 686 不变；HINT 模板放 user 侧，不进 system。
decision: 把“核心外工具选择”限定为文本工具表范式，不冒充 tool-call harness；R1b 的 drift 0 只代表这 31 次调用。
why: 接入 E.check 后暴露旧 HINT 只写“照抄七行”却没给模板；旧 parse 放行造成假绿，必须用模板+回归测试锁住。
why: R1b 预检 0/10 check 失败说明“系统提示精简 + 调用方补格式”必须真的把格式补全。
pitfall: v_lean_runner_review 旧结果（precheck）不是当前结论；R4 n=1、R6 每格 n=3、R7 每槽 6 跳；T15 R2 对照仍未恢复。
constraint: 不改 accepted 夹具；不改 v_lean 字节数/默认槽；真实模型调用先预注册；结论按 n 使用。
-->

<!-- handoff
step: decouple-agent-longrun-from-agent-pap
progress: agent-longrun 已从 agent-pap git submodule 解耦：删除 .gitmodules 和 gitlink，vendor/agent-pap 372 个原跟踪文件转为普通源码；移除 vendor/.git；agent_pap.find_agent_pap_root 只查本仓 vendor；contract/design/README/TODO 与参考 commit 231932a 已更新；新增 docs/VENDORED_AGENT_PAP.md。契约/T9 集成 2 passed，agent-longrun 门禁 178 passed。
decision: 按用户选择直接改造当前 agent-longrun，不新建副本；保留原 agent-pap 主仓库不动；后续接回另开同步/契约变更。
why: 用户指出当前项目仍在不确定的基础上挂钩主项目，先独立做；vendored snapshot 让本仓可独立运行和验证。
pitfall: 本地 .git/modules/vendor/agent-pap 缓存暂留（已移除 .git/config 的 submodule 配置）；后续接回前不得再同步 vendor；T15 R2 仍暂缓。
constraint: 不修改 agent-pap 主仓库；不改 accepted 夹具；不改 v_lean 默认；不宣称 T15/R2/T19/T20 通过。
-->

## 长程可用性待办（2026-12-20 整理）

优先级从上到下：

| ID | 事项 | 说明/状态 |
|---|---|---|
| **T15-R1** | **step 事务化** | review-only 恢复（`review.pending.json`）+ 源码 pre/post 快照与回滚已做（REVERT/决策覆盖按 post-image 安全回滚）+ review-blocked/review.queue 人工处理 + review_failed 队列项已接（成功审查后自动解除）。 |
| **T15-R2** | **统一人工入口** | `t15_human.py` 统一查看 Review/Decision/ASK，`accept-review`/`reject-review` 接 ReviewQueue，`decision-choose` 接 DecisionQueue 并触发 plan rework/源码回滚；D 类 ASSUME 通过 decision-choose 回填并标记 ASK_QUEUE resolved；T9 A 类通过 ask-answer 回填 REQUIREMENTS/claims 并联动 plan requirement_refs rework。 |
| **T15-R3** | **全链路成本** | `cost.jsonl` 记录 planner/short_planner/questioner/executor/reviewer 的 token、耗时、缓存、错误与 phase/task/plan revision；`t15_costs.py` 汇总 by_component/by_stage、run_id 和阈值；driver 按 tokens 预算并用 `cost_warn_ratio` 写 budget.warning；真实单任务验证：4 calls、tokens_in=2807、tokens_out=2141、约 10s。仍缺成本数据库聚合和费用估算。 |
| **T15-R4** | **restart 后 token budget 连续性 + 显式新 run** | ✅ 2026-12-21：默认 `run_id` 写 `cost.run`，同 root 重启继续同一 run/预算；`t15_cli.py --run-id` 透传到 `build_t15_runtime`/`CostLedger`，显式指定时不写/不读 `cost.run`，可同 root 开独立新 run。补 CLI 透传与 runtime 测试。 |
| **T15-R5** | **CLI 长程 loop** | ✅ 2026-12-20：`t15_cli.py` 新增 `--run`（用 `runtime.run(max_steps)`，短程 planner 可自动续跑）和 `--max-steps`（隐含 `--run`）；默认 `--steps` 仍保留逐步 `run_step` 行为；非 completed 返回 3。补测试，更新 DESIGN/CLI 文档；T15-R4 的 `--run-id` 已于 2026-12-21 补齐。 |
| **O4-T20** | **T20 Q-FP 校准** | checkpoint QFP 21-case（8 合成 + A/B/C 的 T1/T2/T3、R2 T1 与 ERR 修复前快照两题共 13 个真实 holdout，C T3 拆 before/after；R2 T2 歧义移出）× repeats=3：2026-12-31 auto 62/63、model 61/63 完整匹配；假阳性 0/36、action 63/63；能力套件 auto 6/6。新两题 correctness/blocker；T20 整体不宣称通过。 |
| **O4-sub** | **工具型只读子 agent** | 进行中：`tool_reviewer_adapter.py` 已实现只读工具循环（读文件/搜索/隔离 pytest，协议校验 fail-closed），并新增默认 `auto` 混合模式（确定性预取证据 + 原 model 判定）；仍不是独立进程/DSH 子 agent，`reviewer.model/session` 仍自报。 |
| **T15-F1** | `Queue.put` 重复 id | 既有缺陷：对 in-flight/已完成 id 会重复建任务；按人工复核决定 deferred。 |
| **T15-F2** | 队列并发上限文档/实现不一致 | 文档声称有并发上限，代码未实现；deferred。 |
| **T15-F3** | `peak_surcharge` 旧口径 | `total_bill` 已按 base+service，`peak_surcharge` 及其 docstring 仍按 base_charge；deferred。 |
| **T15-F4** | 验收夹具与一键真实复跑 | ✅ 2026-12-21：QFP holdout 源码/测试已入 `acceptance/real/`；accepted A/B/C 夹具与重建脚本已入 `acceptance/runs/`；新增 `tools/rerun_real.py`，默认重建 A/B/C 初始工作区并调用 `t15_cli.py`（deepseek-flash/v_lean、auto/milestone、12 steps），保存每任务 cli.log 与 summary.json，支持 `--dry-run`/子集/自定义 base；`tests/test_rerun_real.py` 3 条通过。原始历史启动命令未单独保存，但当前配置已可一键复跑。 |
| **T15-F5** | planner `requirement_refs` 非 A<n> 文本误拦执行 | ✅ 2026-12-26：接线后真实 smoke 中 B/C 的 plan 把问题文本/序号写进 `requirement_refs`，执行前置检查误当缺失锚点返回 `needs_clarification`；已修 planner adapter/T15Driver 只接受 `A<n>` 并加回归；run 侧 candidate 见 `acceptance/t31d_wired_smoke/error-candidates/`。 |
| **T15-F6** | planner `budget.rounds` 小于任务数导致提前 `budget_exhausted` | ✅ 2026-12-26：planner initial prompt 要求 rounds≥待执行任务数，`parse_initial_plan` 不足即抛 `PlannerOutputError`，重试带错误反馈；不静默放宽 driver；离线测试 + C 真实验证 6 passed，证据 `acceptance/t31-f6-fix/`；candidate 见 `acceptance/t31d_wired_smoke/error-candidates/`。 |
| **T15-F7** | planner `next` 列出超过 2 个任务导致 prepare 失败 | ✅ 2026-12-27：T15-LONG-AC1 首次运行被 `next 最多 2 个` 拒绝；prompt 明确上限，parse initial/short 超限抛 `PlannerOutputError` 并重试；commit `3ad26dd`；candidate 见 `acceptance/t15-long-ac1/error-candidates/`。 |
| **T15-F8** | planner 把“tests 未修改”列成 done_when，任务全完成后 short planner 返回 gaps | ✅ 2026-12-27：T15-LONG-AC1 第二次运行 6/6 执行成功但仍 needs_clarification；prompt 要求这类约束只放 constraints、short planner 不为纯验证项出任务/gaps；commit `3ad26dd`；第三次 completed；candidate 同目录。 |
| **T15-F9** | human accept 后未恢复原 reviewer，后续任务跳过独立审查 | ✅ 2026-12-27：T15-LONG-AC3 首次尝试中 T1 人工 accept 后 T2 被强制 PROCEED；`accept_review` 在 `finally` 恢复原 reviewer；新增回归 `test_human_accept_restores_reviewer_for_later_tasks` + 失败路径回归 `test_human_accept_restores_reviewer_on_failure_paths`；commit `a1b4d4d`；候选已并入 error-dataset ERR-060（`78f4387`）。 |
| **T15-F10** | every-step 审查仍跑 milestone 全量门禁，未来任务未完成会阻塞当前任务 | ✅ 2026-12-27：T15-LONG-AC5 首次尝试恢复后 T1 被真实 O4 判 NARROW（T2–T4 测试未修）；按 `review_mode` 选择 `step`/`milestone`，新增 `test_every_step_review_uses_step_gate_layer`；commit `2937b53`；候选已并入 error-dataset ERR-061（`6ccc663`）。 |
| **T19 / T10** | 目标偏离 / 并行子 agent | T19 先于 T10；T10 等成本核算和并发状态安全。 |

<!-- handoff
step: T20-real-holdout
progress: 把 3 条真实长任务最终源码作为 QFP holdout（A task_queue、B pricing、C mod_3），并修正 review 发现的 case bug 与文件节选过短（4000→12000）问题；真实 11-case × repeats=3 33 trials：FP 0/15、检出 14/18、定位 14/18、精确 14/14、保留 213/213、action 33/33、完整匹配 29/33；holdout 17/21。真实 B 的 peak_surcharge minor 只在 1/3 命中，真实 C 的 test-evidence 3/3 漏报；合成 8-case 全过。
decision: 真实 case 使用当时任务范围和已有人工复核报告作初始标签；不为了当前模型输出改标签。
decision: reviewer 文件节选提高至 12000，解决 A 的 next_delay 在 4000 字符外被判 unverified/ASK_ME 的问题；真实 A 现 action PROCEED。
why: 只用合成 case 会高估 reviewer；真实 holdout 暴露 minor 漏报和标签过时问题，正是 T20 要抓的。
pitfall: B/C 标签待人工裁决（C 后补测试使旧 test-evidence 预期可能失效）；holdout 仍只有 7 条；真实 B/C 漏报是模型不稳定还是范围判断，需 review。
constraint: 不宣称 T20 通过；下一步人工确认真实 case expected，再调 reviewer prompt/扩语料；T19/T10 后置。
-->

<!-- handoff
step: T20-checkpoint-qfp-split-labels
progress: 按“先拆分标签再扩真实语料”的方案：wrong_add/holdout wrong_sub 只考 correctness 并明确测试证据不在本节点范围；gate_fail 单独考 test-evidence；gate_stdout 进入题面。reviewer prompt 增加“实现不符优先 correctness 而非 requirement；门禁 pass 不等于语义正确；无 claim/decision 输入不因缺失报 claim”。真实 8-case × repeats=3 24 trials 全通过：FP 0/12、检出 12/12、定位 12/12、保留 156/156、action 24/24、完整匹配 24/24；holdout 12/12。
decision: wrong_add 不再同时要求 test-evidence；测试证据由 gate_fail case 单独覆盖；不把 requirement 当 correctness 的等价标签。
decision: 8-case 全通过只代表当前语料和 prompt 校准，不代表完整 T20；后续扩真实 plan/diff 语料和人工标签。
why: 初版失败是混合语义/测试证据和类别歧义，拆开后才能判断 reviewer 是否稳定；保留 holdout 防止只对 dev 调参。
pitfall: 语料仍是合成、无人类独立标签、没有更大规模 holdout；QFP 真实调用不计入 T15 cost ledger。
constraint: 不声称 T20 完成；下一步扩真实语料和工具型 reviewer，T19/T10 后置。
-->

<!-- handoff
step: T20-checkpoint-qfp-expanded
progress: review 扩 checkpoint QFP 到 8 cases（4 dev + 4 holdout），新增 gate_stdout，并发现并修复 case helper 把 wrong case 的 task/source 写成同一运算符的 bug；真实 repeats=3 24 trials：FP 0/12、检出 11/12、定位 17/18、action 24/24、完整匹配 23/24，holdout 12/12。唯一失败是 qfp_wrong_add 某次把 requirement 标成 test-evidence；未宣称 T20 全通过。
decision: 保留 holdout 结果 12/12；dev 的 1 次分类不一致作为真实 instability 记录，不为了过门把 expected 改成迎合模型。
decision: QFP case 的 task_context 至少要明确验收语义与门禁结果；gate_stdout 进入 reviewer 输入，新增 prompt 要求逐项对照 task_context 与代码，不能因 gate pass 放松语义审查。
why: 第一版 4-case 校准通过并不能证明审查稳定；扩到 holdout 后发现了 case bug 和一次 category 波动，比继续用 4-case 报“通过”更可信。
pitfall: 8 cases 仍远小于 T20 19-case 规模；qfp_wrong_add 的 requirement/test-evidence 分类有歧义，需要人工标签；真实 QFP 调用未计入 cost ledger。
constraint: 不声称 T20 完成；下一步请人复核 wrong_add 的分类口径或补真实 plan/diff 案例，然后重跑 repeats≥3。
-->

<!-- handoff
step: T20-checkpoint-qfp-fix
progress: review 发现初始 QFP 的两类问题：wrong_add/gate_fail 的 expected findings 漏了 test-evidence；reviewer 在没有 claim/decision 输入时会误报 claim。已把预期改为 correctness+test-evidence 和 test-evidence，并在 REVIEWER_SYSTEM 加“无 claim/decision 输入不因缺失报 claim/assumption finding”。真实模型 repeats=3 重跑 12 trials 全指标通过；记录在 docs/T20_CHECKPOINT_QFP.md。
decision: 保留 4 个合成 case 作为初始基线，不把 12/12 当成完整 T20；还需要更多人类标签、holdout、真实 plan/diff 样本。
decision: test-evidence 是真实证据缺口时应报；没有 claim/decision 输入时的缺失只放 not_reviewed/unverified，不阻塞 verdict。
why: 初始失败主要是题面证据/预期标签不完整，不是 reviewer verdict 错；先修正语料和 prompt 才能避免用错误门禁调模型。
pitfall: 4 个 case 无 holdout，标签主观；wrong_add 仍可能被部分审查者判为 requirement 而不是 correctness；QFP 工具本身不计入 cost ledger。
constraint: 不宣称 T20 完成；下一步扩人类标签语料并补 holdout，之后再考虑工具型子 agent。
-->

<!-- handoff
step: T20-checkpoint-qfp-initial
progress: 新增 review_qfp.py：4 个 checkpoint review cases（clean/partial/cheat/false_symptom），构造真实 ReviewRequest、临时仓库和 GateResult；复用 Q-FP 的 FP/检出/定位/保留/action/完整匹配指标；真实模型 repeats=3 跑了 12 trials：FP 0/6、检出 0/3、定位召回 3/3、精确率 3/10、保留 74/81、action 12/12、完整匹配 6/12。失败来自模型对 wrong_add 多报 test-evidence、gate_fail 多报 claim/test-evidence，语料预期与题面证据不足。
decision: T20 语料按 checkpoint review 的 category/verdict 建，复用 Q-FP 指标口径而非 audit 的 C1-C7。
decision: 初始 corpus 只有 4 cases，不能代表 T20 通过；保留真实结果并标注需人工标签/题面证据补强。
why: 先让 O4 审查器质量可测，否则 3 条长任务的 PROCEED 无法区分“真的稳”还是“总放行”。
pitfall: wrong_add/gate_fail 的 expected_findings 可能不完整（缺 test-evidence/claim 证据）；模型多报不应简单当错，需人工校标；真实模型成本未计入 cost ledger（QFP 是独立工具）。
constraint: 不声称 T20 通过；下一步补 human-labelled corpus、题面证据和 reviewer prompt 校准，再跑 repeats>=3。
-->

<!-- handoff
step: T15-cost-stage-warning
progress: 成本账本增加 shared CostContext（phase/task_id/plan_revision）；T15Runtime 把同一上下文传给 planner/short_planner/questioner/executor/reviewer 的 tracked_call；T15Driver 在 prepare/replan/run_step 更新 planning/replan/step+task+revision；CostLedger.summary 增加 by_stage；T15Driver 达到 tokens*cost_warn_ratio 时写 budget.warning（每个 plan revision 一次）。测试覆盖 stage 汇总、runtime 组件和 warning 日志。
decision: 阶段键使用 run_id+plan_revision+phase+task_id，旧审计条目仍保留；成本阶段不是财务账单。
decision: 预算预警只在 driver 运行中记操作日志，不新增阻塞；硬停仍由 plan.budget tokens + ledger 总量负责；默认阈值 0.8。
why: 只看总成本无法知道钱花在 planning 还是某个 task/review；阶段标签让长任务能定位；预警在硬停前给人工时间。
pitfall: 阶段字段来自 driver 当前上下文，executor 内部多次模型调用都归一个 task；独立短程 replan 归 replan 阶段；成本数据库聚合/费用估算未做。
constraint: 不把成本估计当真实财务账单；不改 agent-pap llm；T20/工具型子 agent 仍待做。
-->

<!-- handoff
step: T15-t9-ask-backfill
progress: 新增 requirement_backfill.py：只允许 source=ASSUME 的 T9 requirement 用 ask-answer 回填；经 pap.requirements.set_answer 写 REQUIREMENTS.md，pap.claims.append 追加 source=user 的 answer claim，mark_human_resolution 标 ASK_QUEUE resolved。T15Driver.invalidate_requirement 对 requirement_refs 命中任务及下游做 rework/source rollback；t15_human 增加 ask-answer，O0 契约纳入 requirements/claims 入口和 smoke。
decision: 只回填 source=ASSUME；用户已经回答/确认的 REQUIREMENTS 不覆盖。
decision: 人工回答会新增 claim（最新 answer claim 生效），不改旧 claim；计划的 requirement_refs 直接/下游任务回 pending，并尝试源码回滚，冲突只记录。
why: T9 的 A 类和 T15 的 D 类都是挂机 ASSUME 的产物；缺少 A 回填会让 REQUIREMENTS 与人工口径永久不一致。
pitfall: 只做单个 A 条目的回填，不处理同一轮多问题间的连锁需求；claims 旧记录仍保留；T9 need/REQUIREMENTS 与 plan 的映射依赖 planner 填 requirement_refs，现实计划常为空；源码回滚只覆盖 scope 内文件。
constraint: 不覆盖非 ASSUME 的用户答案；不实现自动重新提问/多轮 clarify；不改变 T20/成本阶段/工具型 reviewer 待办。
-->

<!-- handoff
step: T15-askqueue-decision-backfill
progress: ASK_QUEUE 的 D 类 ASSUME 回填已接：DecisionQueue 增加 reopen_assumed（只允许 confirmed+source=assume）；T15Driver.resolve_decision 自动重开 assumed 后按用户选择重算/回滚，并调用 ask_queue.mark_human_resolution 在对应段落写人工回答/原因/状态 resolved；human_queue 隐藏已 resolved 的 ASK 项；测试覆盖 assumed 改选和 ASK 标记。
decision: 只允许回填 source=assume 的决策；已由用户确认或非 assume 的决策不能静默覆盖。
decision: ASK_QUEUE 的 Markdown 保留原假设历史，追加人工回答/原因/状态；不删除原段落，便于审计。
why: headless 的假设需要能被人工事后改选，否则“ASSUME 继续”只是单向；D 类决策已有 rework/回滚基础设施，但此前 ASK_QUEUE 只是只读记录。
pitfall: T9 A 类澄清假设仍只读；requirements/claims 回填和 plan 的 requirement_refs 联动未做；ASK_QUEUE 的 D 类回填需要 decision id，不是所有 D 都是 claimed。
constraint: 不覆盖非 assume 的人工/模型确认；不把 ASK_QUEUE 当全量问题队列；T20/工具型子 agent 仍待做。
-->

<!-- handoff
step: T15-review-failed-decision-write
progress: review 异常时写 review.queue 的 review_failed 项；下一次 review-only 成功时自动 auto_resolved；成功报告仍正常归档。t15_human 新增 decision-choose，调用 T15Driver.resolve_decision：确认推荐只关决策，选择备选会 apply_decision_rework、保存计划并对 affected/downstream 做源码回滚，写 decision.resolved 事件和双语日志。
decision: review_failed 不阻塞自动 retry（仍由 review.pending 恢复），只在统一视图暴露；review_blocked 才会返回 human_review_needed。
decision: Decision 人工选择和自动 decision_reviewer 使用同一 DecisionQueue.resolve + apply_decision_rework + rollback_tasks 语义，但 source=user 且写独立 decision.resolved 事件。
why: 统一人工入口不能只看不能做；Decision 是人工真正需要改变计划的分支，必须同时处理 plan 任务和源码，不然只是改 JSON。
pitfall: ASK_QUEUE 还是只读假设记录，没有统一的回答/回填语义；Decision 人工选择在完成后可能使已 done 的任务重新 pending，需重新执行；blocker/假设失效等 O4 的 blocker 约束仍不可绕过。
constraint: 不把 decision-choose 当自动审批；T20/工具型子 agent/成本阶段摘要仍待做。
-->

<!-- handoff
step: T15-review-2026-12-20
progress: review 了当前实现与文档；修正 README 的过时“真实模型未跑通”表述；按当前实际重排“当前推荐路径”；确认/记录剩余风险并新增 T15-R4/R5；修复 restart 后 cost run_id 不一致：默认 run_id 写入 cost.run，同 root 重启继续同一 run/预算；t15_costs 的离线阈值和真实成本验证记录保持。
decision: 同一 root 视为同一 run，cost.run 持久化默认 run_id；新独立 run 需新 root 或显式 run_id（CLI 还没暴露独立新 run 参数）。
decision: T15-R4 修复只解决成本 run 连续性，不改变“run 预算按本 run 总 tokens”的口径；T15-R5 CLI 长程 loop 暂不扩，先保持 run_step 简单入口。
why: review 发现真正会咬人的是“重启后 token 预算清零”，比再加 CLI 自动化更优先；文档里的旧状态也会误导下一轮。
pitfall: review_failed 仍没有人工队列视图；Decision/ASK 只有统一查看没有写操作；成本缺运行中预警和 task/revision 阶段汇总；验收夹具仍在 /tmp。
constraint: 不把文档重排当功能完成；T20/工具型子 agent/T19/T10 未做。
-->

<!-- handoff
step: T15-cost-validation
progress: cost_ledger 增加 run_id 隔离；t15_costs 支持 --run-id/--warn-tokens/--max-tokens（超 hard 返回 2）；driver 的 tokens 预算按本 run ledger；真实单任务 /tmp/t15-cost-smoke 验证 4 calls、tokens_in=2807、tokens_out=2141、约 10s；组件细分 questioner/planner/executor/reviewer 均记账。
decision: cost 预算按当前 run，不混历史 run；ledger 只记数值和 component/model，不记 prompt/响应/密钥。
decision: 阈值只在 t15_costs 做离线检查，driver 运行中只有 plan budget 的 token 硬停；暂不在运行中发 warn。
why: 真实 token 验证表明全链路记账能覆盖 planner/questioner/reviewer，不再只看 executor；run 隔离后预算和报告不会互相污染。
pitfall: 真实单任务成本是 4 次调用、约 10s；长任务成本会更高，仍需按 task/plan revision 阶段汇总和成本预警；tokens_in/out 是 llm 返回口径，不代表财务账单。
constraint: 不把离线阈值当运行中熔断；T20/工具型子 agent 未做。
-->

<!-- handoff
step: T15-cost-ledger
progress: cost_ledger.py + t15_costs.py 已落：runtime 为 planner/short_planner/questioner/executor/reviewer 包 tracked_call，记录每次 token in/out、耗时、缓存、错误到 cost.jsonl；T15Runtime 暴露 ledger；T15Driver 增加 cost_ledger 并让 tokens 预算优先用 ledger 总量；stub runtime 测试确认四类组件均被记账。
decision: token 预算是 plan 的运行期总消耗，优先读 cost.jsonl 全链路 tokens_out；没有 ledger 的旧 driver 仍用 decision_tokens，保持现有测试兼容。
decision: ledger 只记数值元数据，不写 prompt、密钥或响应正文；每个组件用独立 label 便于汇总。
why: 真实长跑的预算若只数 executor 会漏掉 planner/questioner/reviewer，成本会低估；先让每一笔调用可见，再谈限额与预警。
pitfall: 还没有成本阈值预警、按 task/revision 的阶段汇总、缓存命中金额；ledger 是 append-only JSONL，跨 run 汇总会混在一起；当前 wall/token 预算只用 tokens，wall 仍按 driver 开始时间。
pitfall: test 用 stub 返回无 token，ledger 值为 0，不能拿测试验证真实计费；真实 key 调用尚未重跑。
constraint: 不把成本 ledger 当财务账单；不修改 agent-pap 的 llm 入口；T20/工具型子 agent 仍后置。
-->

<!-- handoff
step: T15-human-view
progress: human_queue.py 聚合 review.queue / decisions.json / ASK_QUEUE 为统一只读视图；t15_human.py list 支持文本/JSON，accept-review/reject-review 转发 t15_review 的人工处理；测试覆盖三类队列。
decision: 统一入口先提供统一查看，避免把不同队列的不同状态机和回滚语义硬塞成一个动作；Decision/ASK 的写操作仍分开，下一步再接。
decision: t15_review 仍是 review 队列的操作实现，t15_human 只是统一视图与转发，不复制 accept/reject 逻辑。
why: 长跑时人需要先看到“哪里卡住”；Review/Decision/ASK 分散在 JSON 和 Markdown 中，找不到就等于没有入口。
pitfall: t15_human 的 Decision/ASK 目前只能查看，不能直接 accept/回填；ASK_QUEUE 里 ASSUME 项不是所有都仍需人处理；决策状态机与 review 不同。
constraint: 不宣称统一人工入口全部完成；T20/成本/源码回滚的后续约束不变。
-->

<!-- handoff
step: T15-review-queue
progress: review_queue.py 已落：review.blocked 写 review.queue.json（task/plan revision/rev/报告）；T15Driver 对开放 blocker 返回 human_review_needed，人工 accept 会在重新跑全量 gate 后用 human override 重审标 done（不重跑 executor，blocker 不可覆盖），reject 回滚源码并清 pending；新增 t15_review.py list/accept/reject。
decision: 人工 accept 必须重新过全量 gate；blocker finding 不允许人工覆盖；人工 override 报告里 reviewer.model=human、reviewer.session=human:<item id>，原报告状态仍留档。
decision: review_blocked/review_failed 的 review.pending 与 review.queue 分工：pending 保存恢复审查上下文，queue 保存需要人处理的报告和状态；reject 成功后清 pending，accept 成功后才解除阻塞。
why: 长跑里 O4 非 PROCEED 不应该无限自动重审，也不能让人工只能读 JSON；把阻塞转成可操作队列，同时不绕过门禁。
pitfall: 目前只统一了 O4 阻塞；ASK_QUEUE 和 DecisionQueue 仍未进同一视图；accept 会对原报告做 human override，不能用于 assumption invalidated 或 blocker；review_failed 没有人工队列。
constraint: 不把 review_blocked 的自动 human override 当模型复核；T20/工具型子 agent/全链路成本仍待做。
-->

<!-- handoff
step: T15-source-rollback
progress: StepOutcome 增加 pre/post bytes；agent-pap executor 执行前/后捕获 scoped 文件快照；T15Driver 写 source.history/<task>.json；review=REVERT 自动回滚当前任务，用户否决决策后按 affected/downstream 任务回滚；仅当前文件等于最新受影响 post-image 才覆盖，否则报 conflicts；REVERT 成功回滚时删除 review.pending.json。
decision: 回滚采用“后状态校验 + 最早受影响 pre-image 胜出”，避免把后续无关任务改动覆盖掉；冲突时不做部分写。
decision: 快照键为任务 id，pending review 只存恢复审查所需信息，不重复存源码；review-only 恢复仍复用原来的 source.history。
why: 让用户否决/REVERT 后不仅 plan 回到 pending，源码也真正回到可重做的状态，减少人工手工回滚。
pitfall: 快照是 executor scope 的源文件，不覆盖 scope 外的改文件；二进制按 bytes 保存；回滚冲突只记录不自动解决，review-blocked 的人工批准入口还没做。
pitfall: source.history 与 plan.history 分离，执行失败/未 done 的快照也会保留；需按 plan revision/任务顺序谨慎看。
constraint: 不把 source.history 当成完整文件系统快照，不支持跨任务冲突自动合并；不影响 T20/工具型子 agent 待办。
-->

<!-- handoff
step: T15-human-review-resume
progress: 用户按建议完成三条真实长任务的人工复核：A 接受 next_delay、两个 task_queue 既有缺陷 deferred；B 接受、peak_surcharge 旧口径 deferred；C 补 safe_div(6,2) 断言后 6 passed。driver 增加 review-only 恢复：gate 通过后、review 前写 review.pending.json，review 失败下次只重审不重跑 executor；pending 在成功 done 后删除。长程可用性待办已整理进 docs/TODO.md。
decision: 人工复核结论虽条件通过，但 T15 整体仍不算完成；A/B 的历史 ASK_ME 和旧口径依赖作为后续 F1/F2/F3 保留，不静默擦除。
decision: review.pending.json 只保存 task/evidence/changed_paths/decisions/note；review-only 恢复会重跑 step gate 但不再调用 executor；review 失败/blocked 保留 pending，成功 done 后删除。
why: 长任务中最贵且最危险的是“代码已改对、审查失败后只能重跑 executor”；review-only 恢复把审查从执行中解耦，减少重做和重复副作用。
pitfall: pending 只解决 review 失败后的恢复；源码 pre-image 自动回滚、review-blocked 人工批准通道、全链路 token 成本仍未做；pending 过期或任务 done 时会被忽略但不自动清理。
pitfall: 真实长任务夹具仍在 /tmp，C 不是 T21 新金标；人工复核为条件通过，不能把 T15 标记为全面完成。
constraint: 不把条件通过当 T20/真实子 agent/源码回滚已完成；下一步先补 source pre-image/rollback 与统一人工入口，T19/T10 后置。
-->

<!-- handoff
step: T15-initial-planning-front-end
progress: planning_loop.py 已落：T9 questioner/clarify -> planner -> gap check -> 再问 -> 用户确认 plan framework；真实 agent-pap questioner/clarify 集成测试通过；本切片当时 T15 driver 尚未开始，后续 driver 切片另记。
decision: 首个垂直切片只做长程初始规划与用户确认，不执行；调用形状直接兼容 T9 的 questioner(plan,gaps)/clarify，planner 由 T15 注入。
decision: 用户确认用显式 confirm 回调；无人值守必须由调用方显式提供 auto-approve 记录，不能隐式批准。
decision: 每轮把 current_plan/current_gaps 传给 questioner；有 gaps 不执行；达到 max_rounds 或 clarify 失败返回 blocked，用户拒绝返回 rejected。
why: T9 的 questioner/clarify 已可用，T15 driver 的其余前置 O1–O5 还没实现；先把最危险的「问不清就执行」和「用户没确认就执行」做成可测试的边界。
pitfall: questioner 输出/planner 输出格式错误必须 fail-loud；clarify 失败不能在循环里吞掉。
pitfall: 测试若用真实 agent-pap 是临时 sibling 路径，O0 必须固定公开入口和版本，不能把这个当最终依赖。
constraint: 本切片只做初始规划，不执行、不写 plan.md、不跑门禁、不做审查；driver 切片已另行落地，见 T15-driver-first-slice。
constraint: 不改 agent-pap T9 的 clarify/questioner 入口；真实模型调用默认编译器档，测试注入 stub。
-->

<!-- handoff
step: T15-driver-first-slice
progress: t15_driver.py 已落并测 4 条：prepare 把 PlanDraft 转成 plan_state 的 Plan 并保存；run_step 选择 ready/now、注入 executor、收 evidence、跑 O3 step gate、缺证据或 gate fail 不标 done；完成后用 readiness 选下一个 now；run(max_steps) 串多步。
decision: PlanDraft 扩展 tasks/goal/plan_id/constraints/now/next 等字段；prepare 只接受 ready 且用户 confirm 过的 draft；confirm 仍是硬门。
decision: step gate 使用 O3 step 层和 changed_paths；无 changed_paths 时 gates 为空；单任务 done 必须有 executor evidence。
why: 先把 T9→O1/O2/O3 的最小执行闭环接通，后面再插 O4 review、O6 DecisionGate、短程 replan 和预算。
pitfall: now 的推进是 readiness 选任务，不是完整短程递归规划；不要当成滚动 planner 已落。
pitfall: 本切片没有在 driver 里调用 reviewer；O4 driver 仍需 T15/DSH 注入并接 key-node 触发。
constraint: 不跑真实模型；测试注入 executor/planning callbacks；T15 验收仍缺 3 个真实长任务、预算/墙钟/崩溃恢复。
-->

<!-- handoff
step: T15-driver-review-hook
progress: T15Driver 增加可选 reviewer；任务过 step gate 后、标 done 前调用 O4 run_checkpoint_review（milestone 全量门禁 + reviewer）；PROCEED 才标 done，BLOCK/ASK_ME/NARROW 返回 review_blocked 且任务保持 active；报告归档 reviews/<id>.json。
decision: reviewer 由 T15/DSH 注入，driver 不自己创建子 agent；无 reviewer 时保持原有执行路径。
decision: 审查失败不落 done；plan 停在 active，等修复/人工；step gate 与 review 的 milestone 门禁都记录/归档。
why: 让关键节点先全量门禁再由独立 reviewer 复核，避免 driver 只信 executor/自陈。
pitfall: 每个 done 任务都会触发一次全量 review gate，成本可能高；后续要按 key-node trigger 过滤。
pitfall: 当前 reviewer 仍是注入函数；真实独立上下文、T20 校准和人工升级未接。
constraint: 不实现 T20 Q-FP 校准；不把 review hook 说成 O4 完整完成。
-->

<!-- handoff
step: T15-short-replan
progress: t15_driver.py 增加 ShortPlan/ReplanOutcome 与 replan()：保留已完成任务，丢弃旧未完成任务，合入下一大步骤的新 tasks/now/next/big_step；有 gaps 返回 needs_clarification 不保存；旧 active 任务时拒绝；run 在窗口耗尽且配置 short_planner 时自动重规划，planner 返回空任务才 completed。
decision: short planner 只产出下一大步骤的新任务，不重写 goal/done_when/约束/budget；旧 done 任务保留作证据。
decision: short_planner 是注入回调，测试不调模型；返回 gaps 时不静默执行。
decision: run 每次窗口耗尽先调用 replan，再继续执行；空任务=本轮目标完成，不把“当前任务全 done”自动当全局完成。
why: 落实滑动窗口递归规划；避免一次展开全计划后无法根据最新状态重规划。
pitfall: 短程 replan 仍没有 questioner/clarify 多轮；返回 gaps 就直接 needs_clarification，T15 后续要接 T9 再问。
pitfall: 旧 blocked/parked 任务会被丢弃；如需保留历史，后续要改为归档而非直接删除。
constraint: 不实现 DecisionGate 累积/预算/墙钟/崩溃恢复；short planner 真实模型调用未接。
-->

<!-- handoff
step: T15-decision-gate-runtime
progress: decision_gate.py 增加 DecisionQueue/DecisionReviewPackage；T15 driver 每步收集 DecisionRecord，critical/batch 时调注入 decision_reviewer，用户选推荐/否决后写 confirmed/overridden 状态与 decision.reviewed 事件；无 reviewer 时返回 decision_review_needed。
decision: 队列只在内存；已确认/否决的 DecisionRecord 不重新进入批处理；用户回答缺项按推荐值处理并记录为 confirmed。
decision: 高影响/不可逆/失效 basis 由 DecisionQueue.trigger 走 critical，3 个普通决策走 batch；progress 不硬塞决策。
why: 落实 O6“先按推荐继续、批处理验收、用户否决后保留状态”；把决策审查与 plan 执行解耦。
pitfall: driver 当前只处理 critical/batch，不传 steps/artifacts/budget，因此 progress 触发仍未接；队列和决策状态未持久化。
pitfall: 决策批在任务已标 done 后处理；用户否决时返工范围/plan 回滚仍未接。
constraint: 不实现 headless ASSUME/ASK_QUEUE；不声称 O6/T15 完整验收。
-->

<!-- handoff
step: T15-decision-progress
progress: T15Driver 增加 decision_step_limit/decision_artifact_limit 与 steps/artifacts 计数；DecisionQueue 按 critical>batch>progress 触发；progress 触发时 package.decisions 为空，有 decision_reviewer 则调用并写 decision.progress_reviewed，无则返回 progress_review_needed。
decision: progress 不消费未到批量的决策，待决策仍在 pending_not_due；progress 验收不硬塞决策。
decision: progress reviewer 仍复用 decision_reviewer 回调，不另建通道；step/artifact 计数目前在 driver 内存里。
why: 按 O6 协议落实“没有歧义也要按步数/产物兜底检查”，避免长跑无反馈。
pitfall: 计数不持久化，进程重启后归零；budget 触发仍没接。
pitfall: progress 触发后任务已标 done；没有 reporter 返回 progress_review_needed 时由调用方决定是否继续。
constraint: 不实现 headless ASSUME、决策持久化、用户否决后的重算/回滚。
-->

<!-- handoff
step: T15-operation-log
progress: operation_log.py 已落：run.log.md 只追加，每条操作含时间、中文、English、双语回滚提示；PlanStore 每次保存前把旧 plan 写入 plan.history/plan-rNNNN.md；T15Driver 记录 prepare/step start/failure/gate/review/decision/progress/step done/replan。
decision: 日志用自然语言、一操作中文和英文各写一遍；回滚提示指向 plan.history 和变更文件，代码回滚仍靠目标仓库 VCS/审查归档。
decision: 日志只追加、fsync；不覆盖旧记录；初始计划无快照时明确写无。
why: 用户要求实际跑时用自然语言双语记录，便于事后审计和回滚。
pitfall: 只保存 plan 快照，不保存源码文件快照；真实代码回滚需依赖 git/提交/审查归档。
pitfall: 日志不轮转、不解析为机器状态；决策队列仍是内存，崩溃后不能自动恢复。
constraint: 不改 error-dataset；不把操作日志当成自动回滚器。
-->

<!-- handoff
step: T15-decision-persistence
progress: DecisionQueue.to_dict/from_dict 支持完整 DecisionRecord（options/basis/rework/status）；DecisionStore 原子写 decisions.json，保存队列、steps、artifacts；T15Driver 默认加载/保存，重启可恢复未决决策和 progress 计数。
decision: 持久化文件是 decisions.json，而不是解析 run.log.md；自然语言日志用于人读，JSON 用于恢复。
decision: 默认按 run root 加载 decisions.json；如显式传 decision_queue 则以传入队列为准。
why: 决策队列此前只在内存，崩溃丢；同时 progress 计数需要跨重启保存，才不会被反复重置。
pitfall: decision_queue 状态和 plan revision 可能不一致，恢复时要人工/后续检查；没有版本迁移实现。
pitfall: 用户否决后的返工、headless ASSUME/ASK_QUEUE、budget 仍未接。
constraint: decisions.json 不包含源码快照；源码回滚仍依赖目标仓库 VCS/审查归档。
-->

<!-- handoff
step: T15-headless-budget
progress: headless 模式下 batch 决策按推荐 ASSUME（source=assume），写 ASK_QUEUE.md 与 decision.assumed 事件；critical 不自动 ASSUME；progress 无 reviewer 时 headless 继续并记 progress.assumed。DecisionStore 增加 tokens/started_at；driver 预算支持 rounds/tokens/wall，超限返回 budget_exhausted。
decision: headless 只自动假设 batch 决策；critical/不可逆/无安全推荐仍停止等待人工。
decision: 预算用 driver 的 steps/tokens/started_at 计算；rounds/tokens 持久化在 decisions.json，wall 以 started_at 跨重启计算。
decision: ASK_QUEUE.md 按决策 ID 追加，不覆盖已有段落；resolution_source 区分 user/assume。
why: 挂机时不能因普通批量决策停跑，但高风险决策不能静默放行；同时防止轮次/token/墙钟失控。
pitfall: wall 预算依赖系统时钟；预算超限后不会自动写 ASK_QUEUE（只记录停止）；用户否决后的返工/plan 回滚仍未做。
constraint: 不把 headless 当完整无人值守验收；O4 真子 agent/T20 校准和 3 条真实长任务仍缺。
-->

<!-- handoff
step: T15-decision-rework
progress: decision_rework.py 已落：用户否决后按 decision.affected + rework[choice].affected 找任务，沿 hard/soft 依赖传播；affected/downstream 任务回 pending 并清 evidence，now 回到第一个受影响任务，next/blocked/parked 去掉受影响项；T15Driver reviewer 否决时自动写回 plan、decision.rework 事件与双语日志，返回 rework_required。
decision: 返工以任务依赖图为准；未匹配到任务的条目作为 affected_files 记录，交人工按源码/VCS 返工。
decision: 用户否决后当前 step 不做“继续下一步”，返回 rework_required；plan 任务证据清空，需重做该任务后重新验收。
why: 落实用户“否决推荐方案后不要全量重来”的要求；把返工范围限定在受影响及下游任务。
pitfall: 不会自动还原源码，只重置 plan 状态；源码回滚仍依赖目标仓库 VCS/plan.history/审查归档。
pitfall: 决策 rework 估算若没写 task id，只记录文件范围，不会自动定位任务。
constraint: 不实现自动源码回滚；不影响 O4 真子 agent/T20 校准和 3 条真实长任务验收。
-->

<!-- handoff
step: T15-agent-pap-executor
progress: agent_pap_executor.py 已落：make_agent_pap_executor 用 agent-pap 的 runner.drive/compiler/llm/run_task.HINT 执行单个 T15 任务，返回 StepOutcome（ok/evidence/changed_paths/tokens_used/note）；真实 runner 在 tmp 仓库 + stub 模型下跑通 PASS。
decision: executor 的 test_path 由调用方显式提供；task 标题需包含源码路径或调用方给 paths；T15 task.verify 不强制当 test_path。
decision: 生产默认 call 走 pap.llm.call，测试注入 stub；runner.drive 用 v_lean+HINT，并修改目标 root。
why: 把 T15 的 NOW 从注入 fake executor 推到 agent-pap 真正单任务闭环，向真实长任务靠近。
pitfall: T15 的 planner 仍是注入回调，尚不会自动生成 PlanDraft；executor 也不能自动发现 test_path/多测试目标。
pitfall: runner.drive 会改目标仓库文件；回滚仍需目标仓库 VCS/审查归档/plan 快照，T15 没有源码快照。
constraint: 不实现真实模型调用、T20 校准或 3 条长任务验收；executor 适配器不覆盖多测试文件/多路径自动发现。
-->

<!-- handoff
step: T15-model-planner
progress: planner_adapter.py 已落：初始 planner 接 clarification.requirements_text，输出 PlanDraft（goal/done_when/tasks/framework/key_nodes/gaps）；短程 planner 输出 ShortPlan（新 tasks/now/next/gaps）；都走模型 JSON 契约，测试注入 stub；坏输出抛 PlannerOutputError。
decision: 初始 planner 只规划当前大步骤，缺信息返回 gaps 交给 T9 questioner；短程 planner 不重复旧 done 任务，可返回空 tasks 表示完成。
decision: 模型只提案，PlanDraft/ShortPlan 的合法性仍由 plan_state/dag_scheduler/T15 driver 校验；planner 不执行、不改文件。
why: 接上真实 planner 才能把 T15 从“注入 callbacks 的测试骨架”推进到实际长跑。
pitfall: 真实模型质量/JSON 稳定性尚未验证；prompt 只给仓库文件清单，不给完整源码，plan 可能缺少实现细节。
pitfall: test_path 仍由 executor 调用方给；planner 生成的 verify 不自动变成 test_path。
constraint: 没有真实模型调用、T20 校准、真实子 agent 或 3 条长任务验收。
-->

<!-- handoff
step: O4-model-reviewer
progress: reviewer_adapter.py 已落：make_model_reviewer 构造独立只读模型审查上下文，把节点、全量门禁原始结果、changed_paths 的文件 hash/内容节选送入 prompt，按 checkpoint-review-v1 JSON 输出；ReviewRequest 增加 changed_paths；T15 driver 调 O4 时传 changed_paths；stub 测试通过。
decision: model reviewer 只是 O4 reviewer 的一种 adapter；输出仍由 validate_review_report 强制校验，gate fail/blocker/invalidated assumption 不能 PROCEED。
decision: prompt 只给每个变更文件前 4000 字符和 hash；未给的内容必须写 not_reviewed/unverified，避免假装看过。
why: 补上 O4 没有真实模型审查入口的缺口，保持生产者/审查者上下文隔离。
pitfall: 模型 reviewer 没有文件工具，只能看 prompt 节选；真实子 agent 仍需 T15/DSH 提供上下文；T20 Q-FP 校准未做。
pitfall: model/session 字段由模型自报，不是宿主真实身份；archival review_id 仍由模型填，需后续唯一性保障。
constraint: 不把 model reviewer adapter 说成已完成的真实子 agent；不实现 T20 校准。
-->

<!-- handoff
step: T15-runtime-e2e
progress: t15_runtime.py 已落：build_t15_runtime 串真实 agent-pap questioner/clarify + 模型 planner/短程 planner + agent-pap runner executor + model reviewer + T15Driver；端到端测试在 tmp 仓库用 stub model 走通 prepare→planner→executor→review→done，真实文件被修改、run.log.md/reviews 生成。
decision: runtime 是装配层，不复制适配器逻辑；显式传 call 时所有模型入口用 stub，传 None 时由各 adapter 默认走 pap.llm.call。
decision: questioner 用同一 call 但传 initial_model，clarify 用 agent-pap store conn；executor test_path 仍需显式；短程 planner 已装上但端到端测试只跑一步。
why: 验证 T9/planner/runner/reviewer 四段真正能在一起跑，而不是各自单测。
pitfall: 真实 API key/模型质量未验证；planner 输出的 verify→executor test_path 未自动映射；真实子 agent 尚未接。
constraint: 不把 stub 端到端当成真实长任务验收；不实现 T20 校准、源码快照或真实模型调用测试。
-->

<!-- handoff
step: T15-real-model-smoke
progress: 真实模型单任务 smoke 已跑通：/tmp/t15-real-smoke2（no-review）与 /tmp/t15-real-review3（带 O4 model reviewer）均 prepare→executor→pytest→review→done；真实文件从 return 1 改为 2，reviews/R1.json/run.log.md 生成。新增 t15_cli.py、build_t15_runtime 的 use_reviewer/paths/env loader；真实 smoke 暴露并修复：planner 需要文件节选、禁止纯测试任务、task.done_when 并入全局判据、runner 无 targets 时 changed_paths 回退 scoped、reviewer 枚举写入 prompt。
decision: planner 初始 prompt 提供 src/tests 文件节选；T15 planner 不生成只读/纯验证任务，测试统一由每步 O3 gate 跑。
decision: driver 把 task.done_when 并集进 plan.done_when，兼容模型对判据的改写；短程 replan 同样处理。
decision: runner mutation targets 为空但 result.ok 时，executor 用 task scope 作为 changed_paths，保证 O4 有产物清单。
why: 真实模型输出不会严格逐字复制协议；这些兼容必须在 driver/adapters 层，而不是放宽 O4 报告校验。
pitfall: 真实模型非确定性仍存在；test_path 仍显式传入；planner 输出 plan 的 verify 没自动映射 test_path；真实 smoke 只有 1 个简单任务，不是 3 条长任务验收。
pitfall: 真实模型 reviewer 仍是独立上下文而非工具型子 agent；T20 校准、源码级回滚未做。
constraint: 不把 smoke 当 T15 验收；不把 API key 写进仓库；后续真实运行前先 source /root/.config/pap/.env。
-->

<!-- handoff
step: T15-long-task-support
progress: 为真实长任务补了：executor 自动从 task.verify/title 找 test_path、把 done_when 与目标文件内容喂给 runner；T15Driver 支持 review_mode=milestone（全部任务 done 才走 O4 全量审查）；审查异常 fail-closed 返回 review_failed；CLI 在所有任务 done 后 idle 正常退出。用 3 个 T21 金标组成长任务 A（order/access_log/task_queue）跑了真实模型：T1/T2 通过，T3 源码和单测已修正但 reviewer 返回无 JSON，任务保持 active，未完成验收。
decision: 长任务中间步骤用任务级测试/作用域门禁；O4 全量审查放在 milestone（默认仍 every_step 兼容旧测试/ smoke）。
decision: test_path 未显式给时，从 verify/title/done_when 中存在的测试文件路径推导；找不到则 fail-loud。
decision: reviewer 抛错/无 JSON/协议校验失败不标 done，返回 review_failed；不会静默吞掉。
why: 长任务的不同步骤会只通过自己的测试，整份测试/每步全量审查会让 T1 被未开始的 T2 卡死；先支持任务级 test 与 milestone 审查。
pitfall: 真实模型 T3 reviewer 返回无 JSON，尚未实现 reviewer 重试或 review-only resume；T3 代码已正确但 plan 仍 active，需要重跑/人工处理。
pitfall: 三个金标组合只是长任务 A 尝试，不是 3 条验收；人工复核、T20 校准、真实子 agent 未做。
constraint: 不把 milestone 模式说成 O4 全部完成；不自动改源码回滚；review 失败时任务不推进。
-->

<!-- handoff
step: T15-three-long-tasks
progress: 以真实模型跑完三条长任务：A（g21/g22/g23，30 passed）、B（g24/g25/g26，56 passed）、C（step_run mod_1/2/3，6 passed）；三条均 plan tasks done、O4 最终 verdict=PROCEED（A 旧的无范围 R1 为 ASK_ME，保留；新带任务范围的 review 为 PROCEED）。结果与人工复核点见 docs/T15_ACCEPTANCE.md。
decision: 长任务按任务级测试/作用域门禁执行，O4 放在 milestone；reviewer 接收 task_context 和唯一 review_id，JSON/协议校验失败带反馈重试；所有任务 done 时 run_step 先返回 idle 而不是 budget_exhausted。
why: 让分步任务只被自己的测试卡住，避免未开始的测试阻塞中间步骤；同时保留 O4 对范围外既有缺陷的人工升级。
pitfall: 人工复核尚未完成，不能将 T15 验收标通过；A 的旧 ASK_ME 与新 PROCEED 并存需人工判断范围外既有缺陷；C 不是 T21 新金标；长任务夹具当前在 /tmp，未入库。
constraint: 不把这三条自动运行当成人工通过；T20 校准、真实工具型子 agent、源码级回滚仍缺。
-->

<!-- handoff
step: O1-plan-state
progress: plan_state.py 已落并测 21 条：YAML front-matter、任务 DAG 字段、NOW→done_when、滚动投影、原子写、revision、plan.events.jsonl 只追加事件、goal/done_when/constraints 审批；O1 ✅。
decision: plan.md 的 front matter 是唯一状态源，正文任务表由 render_plan 生成；加载读 front matter。
decision: 保护字段 goal/done_when/constraints 变更必须有 approval；没有 approval 抛 ApprovalRequired，不落盘。
decision: save 自动递增 revision，先原子写 plan 再追加 plan.updated 事件；事件写入失败不回滚 plan，读取以 plan 为真相。
why: T15 每个 NOW 必须能映射验收判据，且改目标必须留审批；先把状态与审批边界做严，O2 调度器才有稳定输入。
pitfall: 任务表目前是渲染结果，不是可手改的唯一源；如果以后要支持手改表，需要同步修改 parse/render 并加往返测试。
pitfall: 事件与 plan 不是单一事务；现在先保证原子 plan + append-only 事件，跨文件事务留给后续。
constraint: O1 不实现 DAG 调度、就绪集、重排防抖（O2）；不实现 kill -9 后的事件重放（T15）。
-->

<!-- handoff
step: O2-dag-scheduler
progress: dag_scheduler.py 已落并测 7 条：硬依赖按 evidence 判定、软依赖只排序、就绪集、硬/软依赖无环检查、模型提案（只改软依赖/next）、reason/evidence 必填、前驱必须满足、debounce+新证据门、重排事件写日志。
decision: 硬依赖是否满足由 evidence_ok(task) 判定，默认是 status=done 且有 evidence；不信任单看 status。
decision: 模型不能改 hard_deps；只能改 soft_deps 与 next；apply 前校验 DAG 无环、next 是 pending 且硬前驱满足。
decision: ReplanGate 默认 min_interval=1，且必须有至少一条上次没有的新 evidence；通过后把 replan.applied 写入事件日志。
why: 防止模型为了“进展”跳过前驱或反复重排；把 reason/evidence/step 留在事件日志里便于追责。
pitfall: ReplanGate 是进程内状态，未从事件日志重建；driver 重启后的 debounce 恢复仍待 T15。
pitfall: apply_replan 的 next 只能选择当前 pending 任务；不能把 active/done/blocked 当 next。
constraint: 不实现 O3 门禁执行、不实现 O4 子 agent 审查；不实现 T15 driver 的循环。
-->

<!-- handoff
step: O3-gate-adapter
progress: gate_adapter.py 已落并测 6 条：YAML manifest、step/milestone/irreversible 选择、每 gate 临时副本隔离、commit/env/exit_code/elapsed/输出尾部记录、missing/timeout/nonzero/error 都算失败；示例 gates.example.yaml 两道门，不硬编码数量。
decision: manifest 由 target 配置，字段 name/command/scope/cost/side_effect/criteria/pass_exit_codes/timeout_s；step 按 changed_paths 的 fnmatch 选子集，milestone/irreversible 全量。
decision: 每个 gate 在临时副本跑；缺命令=missing，超时=timeout，非期望退出码=fail，复制/启动异常=error，全部 passed=False。
why: 门禁清单不能硬编码；隔离副本避免检查本身改坏目标；记录 commit/env/exit/time 留追责。
pitfall: 临时副本不完整共享网络/外部状态；通过绝对路径写外部文件不受副本保护，命令必须受 manifest 约束。
pitfall: irreversible 只返回 requires_review=True；真正子 agent 审查仍归 O4 driver，不是 O3 自动完成。
constraint: O3 不跑 O4 审查、不读 error-dataset、不实现 T15 driver；缺命令/崩溃不能当通过。
-->

<!-- handoff
step: O4-review-driver
progress: checkpoint_review.py 已落并测 4 条：key-node triggers（done/commit/merge/改目标/改依赖/连续失败/预算/错误集晋升/不可逆）、先跑 O3 layer 再调独立 reviewer、按协议校验 gate/artifacts/findings/preserve/assumption_check/verdict、证据归档到 reviews/<id>.json；T20 质量校准与实际子 agent 还未接。
decision: driver 不调用模型；T15/DSH 注入 reviewer(request)，request 只含 root/gate 原始结果、节点和 trigger，不传生产者自述。
decision: 门禁 fail 或存在 blocker 或 assumption invalidated 时，报告 verdict 不能 PROCEED；reviewer.readonly 必须 true。
decision: 复审报告必须有 artifacts、findings 的 where/wrong/why/fix/reverify/evidence、preserve 与 not_reviewed/unverified；缺字段 fail-loud。
why: 按用户要求，先全量门禁再让子 agent 看原始证据并输出产物/错在哪/为什么/怎么改；形状固定才可归档和校准。
pitfall: 归档目前是 JSON，不是 Markdown 摘要；实际子 agent 的会话身份和独立上下文仍需 T15/DSH 保证。
pitfall: 没有递归守卫；reviewer 不应再调用 run_checkpoint_review，靠编排层约束。
constraint: O4 尚未做 T20 Q-FP 校准、人工升级通道和真实子 agent；不能把“driver 能跑”说成“O4 完成”。
-->

<!-- handoff
step: O5-error-registry
progress: error_registry.py 已落并测 4 条：ErrorDataset pin commit + 只读查询/搜索、CandidateStore 只写 run 侧 error-candidates、Candidate 的原文/复现/commit/测试/门禁候选、require_merge_approval 要求独立审批+人工审批且不能同人；实际 error-dataset 可读取 31 条。
decision: ErrorDataset 在构造时记录 git commit；查询只读 Markdown，按文本解析，不执行条目正文。
decision: 运行过程只写 CandidateStore 的候选文件；权威 error-dataset 不在本模块自动写回，合并必须经过独立审查和人工审批门。
decision: candidate 保留 tests/gate_commands 作为可自动化目标；实际晋升仍需审查和人工。
why: 防止运行中把未复核发现直接写成权威错误；固定版本保证复现；合并前双审是用户既定要求。
pitfall: require_merge_approval 只是许可门，不是自动写入/晋升；T15 不能把它当成已合并。
pitfall: ErrorDataset 的 Markdown 解析只取标题/日期/级别/状态/模块；正文不解释执行，避免错误档案变成指令。
constraint: 未改 error-dataset 仓库；pinning 依赖运行环境里的 git checkout。
-->

<!-- handoff
step: O0-contract
progress: 只读 git submodule vendor/agent-pap 已固定到 f3d41545f8ed52bb26b337b913d5b010f514cc22；CONTRACT.md 写明公开入口/使用边界；contract smoke test 与真实 T9 集成测试通过。
decision: 选只读 submodule 而不是最小打包；agent-pap 版本用 commit 固定，AGENT_PAP_ROOT 只作开发覆盖。
decision: T15 只能通过 questioner/clarify/store/ContextArchive 等公开入口读取 agent-pap；不复制源码、不反向依赖。
why: 需要固定版本且不复制源码；submodule 已在网络中成功拉取。
pitfall: 用 submodule 的 gitlink 时不要执行 git add 修改 vendor 内文件；升级必须更新 .gitmodules 对应 commit 与 reference commit。
pitfall: 测试不会运行真实模型；真实模型调用仍需另记账。
constraint: 当前契约还没覆盖 runner.drive/run_task 执行入口；T15 真正执行前必须补契约。
-->

## 跨仓前置状态

- `agent-pap T20`：Q-FP 半对半错审查质量门禁（✅ 2026-12-19 已完成：`tools/qfp.py`，第 18 道门禁；`evaluate(judge, repeats)` 支持 n≥3 报 m/n）。
- `agent-pap T21`：金标设计规范 + lint（✅ 2026-12-19 已完成：`docs/GOLDEN_NORM.md` + `tools/lint_golden.py`，第 17 道门禁）。
- `agent-pap T7 → T9`：上下文 → 引导提问（T7 ✅：v1.7.0–v1.7.3 已落；T9 ◐：v1 answer 锚点 + v2.0 clarify/need/runner guard/headless + v3 questioner（plan/gaps 多轮、无全局问题数上限）已落，剩 T15 接线 + D13 值；T15 还差 T9 完整实现；DSH 宿主适配另记 T23；分版见 agent-pap `docs/T7_CONTEXT_PLAN.md`、`docs/T9_ASK_PLAN.md`）。
- `agent-pap T13 / T14`：已完成。

## 验收用语

- 每项的“完成”必须有可复跑的命令/产物 + 反向验证（注入错误会不会红）。
- 复杂模型审查至少 n≥3 报 `m/n`；不写单次采样当结论。
- 任何门禁/测试先问“注入错误会不会红”。
