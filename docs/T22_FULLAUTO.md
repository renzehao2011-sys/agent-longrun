# T22 最小受控全自动（opt-in）

本页说明 `wip/t22-fullauto-2027-01-02` 上的 T22 最小闭环。**默认关闭**，只有显式
传入配置/CLI 开关才会启用。它不是“无人监管一切皆可自动”，也不替代
`done_when`/gates/O4/人工验收。操作级 HITL 内核见
[T22_HITL.md](./T22_HITL.md)。

## 启用方式

- Python：`build_t15_runtime(..., full_auto=True,
  full_auto_config=FullAutoConfig(enabled=True))`；
  或直接构造 `T22FullAuto(...)` 并传给 `T15Driver(full_auto=...)`。
- CLI：`--full-auto` 必须与 `--run` 或 `--max-steps` 一起使用；恢复循环运行在
  `T15Driver.run` 内。可调上限：
  `--full-auto-max-cycles`、`--full-auto-max-review-rounds`、
  `--full-auto-max-stall`、`--full-auto-max-reviewer-tokens`、
  `--full-auto-reviewer-model`。
- 默认 `FullAutoConfig()` 是 `enabled=False`；未显式配置时 `driver.full_auto`
  为 `None`，默认行为不变。

```bash
python3 t15_cli.py "实现目标" --root /path/to/repo \
  --manifest gates.yaml --run --max-steps 20 --full-auto
```

## 接管的停止状态与允许动作

接管 8 个停止状态；`human_review_needed`、`review_blocked`、
`review_failed` 只能 `stop`；其他状态（`budget_exhausted`、`gate_failed`、
`failed` 等）仍按原逻辑停止：

| 停止状态 | 允许的 `action.kind` |
|---|---|
| `needs_clarification` | `assume_requirements` / `plan_update` / `stop` |
| `revise_required` | `revise` / `plan_update` / `stop` |
| `human_reproject_required` | `reproject` / `stop` |
| `decision_review_needed` | `resolve_decisions` / `stop` |
| `progress_review_needed` | `accept_progress` / `stop` |
| `human_review_needed` | `stop` |
| `review_blocked` | `stop` |
| `review_failed` | `stop` |

每种动作都只通过现有接口落盘：

- `assume_requirements`：把审查者给出的具体答案写入 `REQUIREMENTS.md`（来源
  `ASSUME`，可后续用 `t15_human.py ask-answer` 回填）、登记 claims、追加
  `ASK_QUEUE.md`；也可同时用 `new_questions` 定义缺失的 `A<n>` 锚点。
- `revise`：调用 `T15Driver.submit_revise`，记录 REVISE 说明，可选给出修订后的
  `goal` / `done_when`；protected 字段变化必须带自动审批来源。
- `plan_update`：通过 `PlanStore.save` 修改未完成任务节点（标题/verify/
  done_when/依赖/需求引用）或追加新任务，也可带受保护的 `goal`/`done_when`；
  不修改已完成任务、不允许改动 `constraints`、不能把任务标成 `done`。
- `reproject`：在 `human_reproject_required` 状态下调用 `T15Driver.reproject`，
  接受当前计划为新的基线。
- `resolve_decisions`：在 `decision_review_needed` 状态下为**所有** open
  decisions 给出合法 option id，经 `T15Driver.resolve_decision` 关闭决策；
  `source`/actor 记录为 `t22_fullauto`。非推荐选择仍按既有 rework/rollback
  语义返工受影响任务与源码。任何 open decision 的
  `reversibility=irreversible` 时禁止自动解决，必须 `stop`。
- `accept_progress`：在 `progress_review_needed` 状态下接受进度检查点并重置
  进度基线后继续；与 headless 语义一致，**不消费未到期 decisions**。
- `stop`：审查者认为证据不足或风险不明时诚实停止；不会应用任何改动。

## 最小闭环

1. driver 在 `run()` 中遇到受管停止状态；
2. 控制器生成交接文档 `<root>/handoff/AUTO-<cycle>.md`（脱敏后写入）；
3. 独立无工具 reviewer 收到交接文档与允许动作做一次只读审查；
4. 主进程严格校验 decision：协议/cycle/stop_state、动作白名单、
   安全红线、计划合法性、受保护字段审批来源；
5. 校验不通过时把具体错误反馈给 reviewer 重试（有轮次上限，默认 2）；
6. 校验通过后执行动作、写事件/操作日志/审查证据，driver 继续循环。

交接文档（由 `MarkdownHandoffBuilder` 生成）固定包含 7 节：现状；原 `plan.md`
绝对地址与历史快照；当前修改产物与证据；问题与原因；决策点与候选选项；约束
与验收标准；审查者输出要求。候选选项至少 3 个，并明确“候选不是强制菜单，
可提新方案”。交接文档会把当前 open decisions 的 id/title/question/options/
recommendation/basis/impact/reversibility/mode/affected/rework 列入决策点，
并为 decision/progress 停点列出候选；每条 open decision 还派生
`ambiguity` 路由（condition/route/required_authority/safe_default）和
`subagent_view` 有界决策包（视野内 JSON，超长截断）。写入前对密钥/凭据模式做替换，并记录
脱敏次数；不复制完整原始提示词。

## 独立审查接口

默认 reviewer 由 `t22_reviewer.make_independent_auto_reviewer` 构造：

- 子进程运行，环境变量只保留非凭据项；模型调用由父进程代理并计入
  `cost.jsonl`（component=`t22_reviewer`）；
- 子进程没有工具通道，不能读写工作区、不能执行命令、不能联网；
- 父进程在结果中自证 reviewer 身份：`session=independent-process:<pid>`、
  `readonly=true`、`tools=false`、`independent=true`；
- 输出必须是单个 JSON 对象（协议 `t22-auto-decision-v1`）；非法 JSON、异常、
  超时、缺字段、越权动作均 fail-closed。

`make_no_tool_auto_reviewer` 仅作本地/测试用的进程内适配器，会自报
`independent=false`。控制器默认 `require_independent=True`，因此不会接受它；
在自定义宿主中如确需替换 reviewer，必须同时显式关闭该要求，并自行保证
只读、无工具和身份来源。

## 审计、事件与成本

- 交接文档：`<root>/handoff/AUTO-*.md`
- 状态与循环计数：`<root>/t22_auto/state.json`（按 run_id 保留 cycles、
  review_tokens、stall_count 与最近 50 条历史）
- 事件流水：`<root>/t22_auto/journal.jsonl`（cycle.start / handoff /
  review.request / review.decision / review.rejected / decision.applied /
  auto.stop 等）
- 每轮审查证据：`<root>/t22_auto/reviews/<cycle>-r<round>.json`（decision、
  reviewer、usage、校验错误、是否应用）
- plan 事件：`fullauto.handoff`、`fullauto.auto_decision`、
  `fullauto.auto_stop`、`fullauto.review_rejected`、
  `fullauto.requirement_assumed`、`fullauto.apply_failed`；实际计划修改写入
  `plan.updated`（actor=`t22_fullauto`），自动审批来源写入 `approval` 字段，
  格式为 `t22-fullauto:<reviewer-session>:<cycle-id>:<action>`；不会伪装成
  human 审批。
- 操作日志：`run.log.md` 中的 `fullauto.*` 记录（双语）。
- 成本：reviewer 调用属于 `cost.jsonl` 的 `t22_reviewer` 组件；交接文档附带
  执行阶段成本摘要，缺失记录标记为未知，不记为 0。

## 硬熔断与红线

- **循环上限**：`max_cycles`（默认 3）；超过即停止并记录 `max_cycles`。
- **审查预算**：`max_reviewer_tokens`（默认 20000，累计
  tokens_in+tokens_out）；超限后不应用该轮 decision。
- **无进展熔断**：同一停止状态在相同 plan revision 反复出现达到
  `max_stall`（默认 2）即停止；成功执行一步或 short replan 就绪会清零。
- **反馈上限**：`max_review_rounds`（默认 2）；一直不合法则停止。
- **安全/保密/不可逆**：交接文档脱敏；decision 中出现疑似密钥直接拒绝；
  禁止外部/不可逆命令模式；`verify` 只允许 `pytest` / `python -m pytest`
  形态；不允许修改 `constraints`、已完成任务、测试文件或把任务标成 `done`；
  `DecisionRecord.reversibility=irreversible` 或
  `ambiguity` 路由为 `human` 的开放决策不允许自动 resolve；
  `verification.commands` 只记录证据，本轮不会由 T22 自动执行。
- **失败闭合**：reviewer 异常/超时/身份不符合、apply 异常、交接生成失败都
  不推进计划；driver 保持原停止状态并写 `fullauto.*` 错误记录。

## 本轮明确不做

- T22 不自动批准 HITL；执行前 `require()` 由 runtime/executor 的
  authorize 负责，待审批停点 `human_review_needed` 在 T22 中仅 stop；
- 不做真实并行子 agent / T10 持久台账；
- 不自动修改测试文件、不调用外部工具、不联网搜索；
- 不做跨 run 长期授权；自动审批只在单次 cycle 中记录来源；
- 不宣称真实模型长程验收通过；当前验证来自离线 stub reviewer/决策测试。

## 后续扩展点

`FullAutoConfig.stop_states` 控制接管范围；`MarkdownHandoffBuilder`、
reviewer 适配器与 `DecisionExecutor` 均可通过构造函数替换。后续接入更多
停止状态、执行前审批或真实并行委派时，应保持“独立审查 + 主进程校验 +
现有 PlanStore/审批接口 + 安全硬熔断”的边界，并补对应离线测试与受控证据。
