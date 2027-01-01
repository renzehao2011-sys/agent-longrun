# DeerFlow 2.0 参考笔记（2027-01-01）

> 来源：[bytedance/deer-flow](https://github.com/bytedance/deer-flow) 的 main 分支
> README、[架构概览](https://github.com/bytedance/deer-flow/blob/main/docs/ARCHITECTURE.md)、
> [Context / Goals](https://github.com/bytedance/deer-flow/blob/main/docs/guide/context.md)、
> [Sub-Agents](https://github.com/bytedance/deer-flow/blob/main/docs/guide/subagents.md)。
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

### 2.6 可观测性：累计消耗与当前占用分开

DeerFlow 的界面同时给出累计 token 使用、当前上下文的 composition/window
占用和缺失用量的 unknown 标记；检查结果和工具执行状态也保留 producer
元数据。

**对本仓的启发**：V11-OBS-1/T24 的成本视图应分开“累计 spend”和“当前上下文
占用/预算比例”；缺失用量要显式记 unknown，不要填 0。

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
   不替代本仓完成判定；
4. **V11-OBS-1 / T7**：成本与上下文占用分离、archive 回查、旧用户消息不作为
   当前授权。

## 5. 关联 TODO

- `V11-O4-INDEP`：独立 O4 reviewer 的只读工具/上下文隔离/receipt 设计输入；
- `V11-T10`：并行子 agent 的委派与恢复语义；
- `V11-T22`：全自动续跑的类型化停止与无进展熔断；
- `V11-OBS-1`、T7/T9：上下文占用、历史回查与授权新鲜度。

以上均为调研结论和设计输入，不代表已实现或已验收。
