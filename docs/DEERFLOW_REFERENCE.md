# DeerFlow 2.0 参考笔记（2027-01-01）

> 来源：[bytedance/deer-flow](https://github.com/bytedance/deer-flow) 的 main 分支
> README、[架构概览](https://github.com/bytedance/deer-flow/blob/main/docs/ARCHITECTURE.md)、
> [Context / Goals](https://github.com/bytedance/deer-flow/blob/main/docs/guide/context.md)、
> [Sub-Agents](https://github.com/bytedance/deer-flow/blob/main/docs/guide/subagents.md)、
> [Task Continuity](https://github.com/bytedance/deer-flow/blob/main/docs/task-continuity.md)、
> [Skills & Tools](https://github.com/bytedance/deer-flow/blob/main/docs/guide/skills-and-tools.md)、
> [Observability](https://github.com/bytedance/deer-flow/blob/main/docs/guide/observability.md)、
> [Long-Term Memory](https://github.com/bytedance/deer-flow/blob/main/docs/guide/memory.md)。
> 本笔记只记录可参考机制和边界，不是本仓验收证据，也不引入 deer-flow 依赖。

## 1. 它是什么

DeerFlow 2.0 是字节跳动开源的 MIT 协议 **super agent harness**，基于
LangGraph/LangChain 做了彻底重写（与 1.x 不共用代码）：一个 lead agent 编排
sub-agents、持久 memory、sandbox 和可扩展 skills/tools；有 Gateway/Web/IM/
定时任务等产品面。

**定位差异**：DeerFlow 偏通用 agent 平台；agent-longrun 偏可审计、验证优先的
长程任务 harness。对它应当“借机制，不搬整套架构”。

## 2. 可参考机制

### 2.1 Session Goal：类型化阻塞与自动续跑

DeerFlow 把 `/goal` 做成 thread 级持久状态，跨轮次有效，即使上下文被压缩、
原始消息被移除，goal 仍会在每次模型调用时可见。每次 Gateway run 结束后用
非 thinking 的 evaluator 对照 goal，要求返回一个带类型的 blocker：
`missing_evidence` / `needs_user_input` / `run_failed` / `external_wait` /
`goal_not_met_yet`，并附可见证据。

只有同时满足“最新 assistant turn 已持久化 checkpoint、blocker 是
`goal_not_met_yet`、评估期间 thread 未变化、无进展熔断未触发”时，才注入一次
hidden continuation；默认最多 8 次，连续两次相同的无进展评估后停止。用户新输入
优先于排队 continuation，goal 达成后自动清除并记录 `goal_outcome`。

**对本仓的启发**：T22 opt-in 全自动/T15 续跑可以借鉴“类型化停止原因 + 续跑
预算 + 无进展熔断 + 用户新输入优先”。但 evaluator 只能作为续跑建议，**不能
替代** `done_when`、gates、O4 审查作为完成判定的权威。

### 2.2 Sub-agent 委派策略与上下文模式

DeerFlow 明确把 sub-agent 当作优化而不是复杂任务的默认拆分方式：只有在并行
缩短耗时、专业能力或上下文隔离有明确净收益时才委派；有依赖或重叠副作用的
工作不并行，少用 sub-agent，每批结束后重新评估。

每个 sub-agent 有独立上下文、工具和终止条件；普通 `task` 支持
`context_mode="isolated"`（默认，只给委派 prompt）和 `snapshot`（额外带父
对话/压缩摘要作为历史背景）。工具 allowlist/denylist 对 middleware 声明的工具
也生效，denylist 优先；最终检查再验证工具策略。返回结构化结果后由 lead agent
验证并汇总。

持久 `batch_task` 还有批次依赖、容量/恢复策略、按 run/工具调用/响应区分的
委派台账，以及“已派发但结果未知”时不自动重试的 conservative recovery 语义。

**对本仓的启发**：

- **V11-O4-INDEP** 应优先借鉴 isolated context + 只读工具 allowlist/denylist +
  结构化报告 + fail-closed；独立 reviewer 不应阅读 producer 的自述或主 agent
  上下文。
- **T10 并行子 agent** 在实现前应先定义“净收益才并行”、共享文件/依赖约束、
  每 run 子 agent 上限、持久委派台账和“结果未知不自动重试”的恢复语义。

### 2.3 Evidence-based decisions：用 producer 元数据，不用文字猜

DeerFlow 的工具结果/失败策略要求使用 producer 元数据、原生退出码、真实异常
类型和结构化 HTTP/provider 字段；页面标题、引用错误、文本里的 “timeout”/
“no results” 不能单独证明失败类别。文件/内容检查区分
`holds` / `does not hold` / `UNVERIFIED`；receipt/证据引用用于报告，报告没有
引用时应显示为未验证，不能把未引用叙述视为事实。

**对本仓的启发**：我们的 gates/O4/QFP 已经走证据路线，可以进一步把
`UNVERIFIED`、receipt/evidence_refs 和“无证据不计入已确认”标准化到
O4/T19/T20 的判定口径里；这与“不按模型当前输出改标签”的原则一致。

### 2.4 上下文压缩、历史回查与授权新鲜度

DeerFlow 的压缩按 chunk 处理，失败或超限时保持原历史不变；摘要 prompt 要求
保留 active user requirements 和审批条件。`history_search`/`history_read` 可
回查当前任务的活跃/已压缩历史，返回原文偏移，适合核对被摘要掉的来源。任务
笔记有容量上限。文档还明确：历史用户消息不代表当前授权，旧回答不能让 agent
获得新权限。

**对本仓的启发**：T7 的 `ContextArchive`/historian 继续保持 fail-closed，可以
考虑加“可检索 + 按 offset 回读原文”的 archive 查询；T9 的旧回答/旧用户消息
在回填或自动放行前必须重新确认，不能当作当前人工授权。

### 2.5 安全边界与运行上下文信任

DeerFlow 把 thread 数据隔离、sandbox 隔离、loopback 默认监听作为安全基线；
客户端可写的 `body.context`/`body.config` 中，`non_interactive`、
`disable_clarification` 等只允许内部可信调用者设置，其余会被清除并重建为
认证身份。运行时 tool approval 默认关闭并在启动时告警。

**对本仓的启发**：`headless`、`allow_assume`、自动审批/自动放行等不能由模型
输出或 executor 返回内容自行开启，必须来自受信任运行配置；T22 做全自动前先把
这条 trust boundary 固定下来。

它还拒绝客户端注入 `system`/`developer` 消息，并明确旧 checkpoint 可能继续
保存历史上被接受的注入指令，重启不会清除，必须用新 thread 或人工清理。对本仓
意味着：旧 REQUIREMENTS、旧审批和旧消息都不能自动算当前授权；恢复旧状态时也要
审查其中是否夹带过期权限。

### 2.6 可观测性：累计消耗与当前占用分开

DeerFlow 的界面同时给出累计 token 使用、当前上下文的 composition/window
占用和缺失用量的 unknown 标记；检查结果和工具执行状态也保留 producer
元数据。

此外，每次 run 会记录终态 `run.delivery` receipt（包括零输出和崩溃恢复的
run，且先于终态状态持久化，孤儿恢复做幂等回填）；每次 run 后还生成
`workspace`/`outputs` 的变更摘要（created/modified/deleted，必要时带文本
diff，排除 uploads 和内部临时文件）。trace id 可跨 run、subagent 和后台
任务关联；默认 trace 可能保存完整 prompt/tool 输出，使用时要认识泄露风险。

**对本仓的启发**：V11-OBS-1/T24 的成本视图应分开“累计 spend”和“当前上下文
占用/预算比例”；缺失用量要显式记 unknown，不要填 0。V11-OBS-1/V11-RUN-TOOL
可加“终态回执 + 工作区变更摘要 + trace id”，回执在终态前写入、恢复时幂等
回填；不要把完整 prompt 默认写进长期日志。

### 2.7 文件型验收判据与三值结果

DeerFlow 的 subagent 验收支持 `file:<path> json-valid`、
`json-keys:[...]`、`markdown-headings:[...]` 等通用文件判据，统一返回
`holds` / `does not hold` / `UNVERIFIED`；文件超限、非法 UTF-8、读取不完整
或不在授权范围都明确 `UNVERIFIED`，而不是猜通过。文件大小、路径边界和内容
检查是确定性的，不只靠模型口头判断。

**对本仓的启发**：T15 的 gates/`done_when` 可以增加一组声明式文件判据，把
“证据不足”作为显式状态进入 O4/T20 口径；先做少量通用判据，不替代 pytest/人工
验收，也不改 accepted 夹具。

本仓已按此启发实现 `file_criteria.py`、gate 可选 `file_criteria` 字段、CLI
与 `docs/FILE_CRITERIA.md`；仍是离线/确定性检查。

### 2.8 HITL 工具审批：按操作授权，而不是永久授权

DeerFlow 的审批有 `Ask` / `Auto` / `Full`：`Auto` 会先做一次独立的、无工具
审查调用再决定是否要人批；审批卡支持 allow、reject、修改参数；支持可撤销的
“精确操作”授权；root 审批可跨重启保留，但 delegated 审批会因 run 停止、
超时或 worker 重启失效；无人值守 run 不能等待人工审批。默认 `hitl_approval`
关闭并在启动时告警（这一点不照搬）。

**对本仓的启发**：T22 可参考“风险审查与执行分离、按操作授权、可撤销、重启
失效、无人值守 fail-closed”；不要把“用户曾同意某个工具/项目”扩大成无限
授权，也不要让无人值守模式用等待人工替代明确 BLOCK。

本仓已实现 `hitl.py`（Ask/Auto/Full、R0–R3、精确哈希+epoch 授权、撤销/过期、
重启失效、无人值守快速阻断）、`hitl_risk_reviewer.py` 无工具风险审查、
`t15_human.py hitl-*` CLI 与 `docs/T22_HITL.md`；默认 off，尚未接入当前 T15
executor 或 T22 全自动状态机。

### 2.9 持久批次与子 agent 的恢复语义

除了并发限制，DeerFlow 还提供批次 `depends_on`、完成后接续、租约和容量公平
调度；已派发但结果未知的子任务不自动重试（conservative recovery），需要人工
检查可能的副作用；框架归类为 provider-unavailable 的连续失败达到阈值会自动
暂停批次，成功或其它失败类型会重置计数；取消/清理会等待子进程退出。

**对本仓的启发**：T10 不能只加并发；先要持久委派台账、依赖/副作用隔离、
lease/取消清理、unknown-outcome 的保守恢复和每次 run 的子 agent 上限。T15
的崩溃恢复也可以借鉴“先持久化意图，再派发；结果未知不盲目重放”。

### 2.10 Task continuity：搜索回查与生命周期边界

DeerFlow 的 task continuity 提供最多 8 条短笔记（750 字、4 个来源引用）和
`history_search`/`history_read`：搜索返回最多 8 条、600 字符摘录、可按
user/assistant/tool 过滤并按最新或相关性排序；读回按原文 4000 字符分页并返回
`next_offset`。笔记/检索文本永远是历史数据，不是新指令，也不是操作成功的
证明；归档绑定 user/thread/checkpoint，旧 checkpoint 不能访问未来批次；
分支不复制归档文件；存储失败保留普通压缩摘要并把历史标为 `unavailable`；
保留上限会导致 `partially_expired`，要重新验证。

**对本仓的启发**：T7 的 archive 可以增加 offset 回查、scope 绑定和明确的
unavailable/partially_expired 语义；T9 回填要把历史回答与当前授权分开。

本仓已按此启发实现 `ContextArchive.recall/read`（offset + next_offset）、
user/thread/checkpoint scope、可选 `retention_limit`、`unavailable`/
`partially_expired` 状态，以及 `requirements.current_authorization` 的
current 授权口径；详见 `docs/T7_RECALL.md`。

### 2.11 可选/更远的功能参考

- **Long-term memory**：按 scope/durability/authority 分类后做确定性写入门，
  支持 project pool、修正保护、混合淘汰（confidence/confirmation/access
  heat）、shadow 评估，不额外调用模型。将来做项目级长期记忆时参考；当前
  任务级 REQUIREMENTS/上下文栈不迁移。
- **Skills / MCP**：按需加载 skill、延迟发现工具、安装前做确定性 SkillScan
  再交 LLM 审查；插件配置由 operator 控制。将来扩展工具生态时再引入。
- **Scheduled tasks**：停止条件与任务指令分离，`max_runs`/`end_at` 保险上限，
  unmet 与 failure 分开，连续 unmet 会暂停。适合未来 T22/无人值守自动化，
  不是当前主线。

## 3. 不直接搬的部分

- LangGraph/LangChain 依赖、PostgreSQL、FastAPI Gateway、Next.js 前端、IM
  渠道、定时任务、MCP/技能市场等产品面；
- 长期用户 memory（和本仓任务级 REQUIREMENTS/上下文栈不是同一问题）；
- “由模型 evaluator 决定 goal 完成”的权威性；本仓完成判定仍应由
  `done_when`/gates/O4/人工确认承担；
- 默认关闭 tool approval 的部署方式（只作为其安全告警的参考，不照搬默认值）。

## 4. 建议的落地顺序

1. **V11-O4-INDEP（下一项）**：独立 reviewer 设计先吸收 isolated context、
   只读工具限制、结构化报告、evidence receipts 和 fail-closed；
2. **T10（后置）**：把子 agent 净收益、上下文模式、委派台账、unknown outcome
   恢复语义写入设计，再实现；
3. **T22（后置）**：借类型化 blocker + 续跑预算 + 无进展熔断，仅 opt-in，
   不替代本仓完成判定；HITL 精确操作授权和未知结果保守恢复也先设计；
4. **V11-OBS-1 / T7 / V11-RUN-TOOL**：成本与上下文占用分离、run delivery
   receipt/变更摘要、archive 回查、旧用户消息不作为当前授权；
5. **T15/T20**：评估通用文件型验收判据和 `UNVERIFIED` 三值口径；
6. **更远**：项目级长期记忆、Skills/MCP 工具生态、scheduled tasks。

## 5. 关联 TODO

- `V11-O4-INDEP`：独立 O4 reviewer 的只读工具/上下文隔离/receipt 设计输入；
- `V11-T10`：并行子 agent 的委派与恢复语义；
- `V11-T22`：全自动续跑的类型化停止与无进展熔断；
- `V11-OBS-1`、T7/T9：上下文占用、历史回查与授权新鲜度。
- `V11-ACCEPT-FILE-CRITERIA`、`V11-OBS-RECEIPT`、`V11-T7-RECALL`、
  `V11-T10-DURABLE`、`V11-T22-HITL`：2027-01-01 追加的未排期参考功能候选。

以上均为调研结论和设计输入，不代表已实现或已验收。
