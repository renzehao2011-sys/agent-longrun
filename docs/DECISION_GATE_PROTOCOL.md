# DecisionGate v1 协议

> 状态：O6 协议（2026-12-19）。T15 driver 的实现协议；不是 T9 执行前 clarify。
> 机器结构见 [`../decision_gate.py`](../decision_gate.py)，用例见
> [`../tests/test_decision_gate.py`](../tests/test_decision_gate.py)。
> 默认阈值是配置，不是协议常量。

## 1. 目标

在长程推进中，不因每个歧义停下来问人，也不把棘手决定静默当默认：

- 有明确推荐且可回退的决策：先按推荐继续，进入待决策队列；
- 高影响、不可逆、假设依据失效或无安全默认：立即进入 critical 验收；
- 达到批量阈值或推进阈值：形成验收包，一次性让用户处理；
- 任何被用户否决的假设，都要能算出**改选后要改什么**，而不是全部推翻。

DecisionGate 在 T15 的 planner/driver 层执行。T9 的 `clarify` 仍是
进入执行前的需求澄清；两者不合并。

## 2. 数据模型

### 2.1 BasisRef

`confidence_basis` 只放可核验依据；纯自然语言理由放 `confidence_summary`。

| 字段 | 含义 |
|---|---|
| `kind` | `requirement` / `code` / `test` / `decision` / `artifact` / `user` |
| `ref` | 稳定地址，如 `REQUIREMENTS.md#A2`、`src/x.py#func`、`D3` |
| `snapshot` | 观察时的 hash/版本；当前状态用于重算 |
| `checkable` | 是否可机器复核；false 的一律 `unknown` |

### 2.2 DecisionRecord

| 字段 | 含义 |
|---|---|
| `id` | `D1`, `D2`… |
| `title` / `question` | 决策是什么 |
| `options` | 2–3 个选项，各有摘要与优缺点 |
| `recommendation` | 推荐选项 id；`assumption` 写“按推荐继续”的文本 |
| `confidence` | low/medium/high（AI 自评，不可单独作为门禁） |
| `confidence_basis` | `BasisRef[]`；为什么这样推荐 |
| `basis_status` | 由依赖重算：intact / weakened / invalidated / unknown |
| `impact` | low/medium/high；影响后续范围 |
| `reversibility` | local / module / irreversible |
| `affected` | 受影响的任务、文件、里程碑引用 |
| `status` | tentative / confirmed / overridden / stale |
| `mode` | batchable / blocking / assumption |
| `batch_id` / `review_by` | 所属批次、可选的复核点 |
| `rework` | 以 option id 为键的三层返工预估 |
| `resolution_source` | 空 / `user` / `assume`；headless ASSUME 必须显式标记 |

所有依赖某个假设的产物/任务都要写 `assumes: [D<n>]`。用户改选或基础变化时，
系统沿依赖图算返工，不能只靠 AI 口头判断。

### 2.3 ReworkEstimate（固定三层）

```text
unaffected: 明确可保留的产物/任务
affected:   需要调整的具体文件/任务（可带 reverify）
scope:      small / medium / large + 一句话 reason
```

返工预估应尽量在验收包里对**每个备选路径**给出；用户选择后再按最新证据
重算一次，不能拿旧预估执行。

## 3. confidence_basis 与“假设失效”

`basis_status` 不靠模糊的“失效”判断，也不按步数自动衰减。driver 在每次
重新规划/验收时，用下列规则重算：

- 引用 requirement 的段落 hash 变化、answer 变 STALE：`invalidated`；
- 引用代码/产物的 snapshot 变化：`weakened`；
- 引用测试的结果变化或失败：`invalidated`；T15 当前识别已完成任务 evidence
  的 `verify:PASS/FAIL` + `tests:`，以及 `test-result:PASS/FAIL <paths>`
  （`sha256:` snapshot 仍表示测试文件哈希）；
- 引用的前置 decision 被 overridden/stale：`invalidated`；
- `checkable=false` 或无法解析引用：`unknown`。

折叠优先级：`invalidated > weakened > intact`；只要存在 `unknown` 且没有
更高的状态，则结果为 `unknown`。

- `invalidated`：立即 critical；
- `weakened`：下一次规划时重评，高影响时按 critical；
- `unknown`：只能由 planner/人工复核，不能冒充已自动验证；
- `review_by` 只用于明确依赖时间的信息，年龄本身不是置信度衰减。

## 4. 触发优先级

严格按以下优先级，命中即停：

1. **critical**：任一 open 决策满足 high impact、irreversible、blocking、
   basis_status=invalidated 或 status=stale；把所有 open 决策一起打包；
2. **batch**：open 决策数 >= `decision_batch_size`（默认 3，可配置）；
3. **progress**：步数 >= `progress_step_limit`、产物数 >=
   `progress_artifact_limit`、预算耗尽、里程碑完成。

progress 触发时**不消费**未到 batch 阈值的决策，也不硬塞决策让用户选；
验收包类型为 `progress`，`pending_not_due` 只列“还没到期”的决策 id。

T15 接线（2027-01-01）：T15Driver 在配置了 `decision_reviewer` 或
step/artifact 进度阈值时，把当前任务窗口全部完成传为 `milestone_done`，
并在某一步完成后预算变为耗尽时传 `budget_exhausted`；下一步会返回
`budget_exhausted`，不重复触发。未配置 progress 验收时这两个事件不单独
打断默认运行。progress 包仍不消费 `pending_not_due`。

### 2.4 生产端与 runtime 配置（2027-01-02）

- initial / short planner 的 JSON 输出支持顶层 `decisions`
  （`DecisionRecord` 数组）；`T15Driver.prepare` / `replan` 会把它们加入
  `DecisionQueue`，写入 `decisions.json` 并记录 `decision.proposed`。
  任务支持 `assumes: ["D<n>"]`，保存在 plan front matter；`decision_rework`
  会把 `assumes` 指向该决策的任务及其下游纳入返工。
- driver 在 `run_step`/`replan` 前用 `compute_basis_status` 重算 basis：
  当前支持 `requirement`/`code`/`test`/`artifact` 的 `sha256:...` 文件
  snapshot（匹配 intact、变化 weakened、不能解析 unknown）、`decision`
  引用（overridden/stale → invalidated、confirmed → intact）；
  `checkable=false` 始终 unknown。重算变化记录
  `decision.basis_recomputed` 事件。
- `t15_runtime` / CLI 暴露：`decision_reviewer_model`（CLI
  `--decision-reviewer off|model`、`--decision-reviewer-model`）、
  `decision_batch_size`（`--decision-batch-size`，默认 3）、
  `decision_step_limit`、`decision_artifact_limit`。默认 reviewer off、
  阈值不配置，保持保守行为。
- 任何 `decision_reviewer`（包括 CLI model reviewer）遇到
  `reversibility=irreversible` 的决策包都会拒绝自动解决，返回
  `decision_review_needed`/`progress_review_needed` 交人工/T22 处置。
- `decision_batch_size=3` 只统计 open `DecisionRecord` 数量，不是 plan
  关键节点数；不可逆、高影响、blocking、basis invalidated/stale 等
  critical 条件不受 3 个门槛限制，立即触发审查/停点。T22 全自动会为
  `decision_review_needed` 生成交接并交独立 reviewer 审查，但不可逆项
  仍只能 stop 交人工，不能自动 resolve。
- `DecisionRecord` 可经 `ambiguity.ambiguity_from_decision` 纯投影为
  `AmbiguityRecord`：T22 交接展示 gate 路由与 subagent 视图，route=human
  的 open decision 被拒绝自动解决；driver 在保存任务完成前发现开放
  不可逆决策会先运行 `irreversible` 层全量门禁，失败返回 `gate_failed`；
  门禁通过也不等于自动解决，仍走人工/T22。边界授权门与 O4 对不可逆层的
  闭环仍未完成（`PLAN-GATE-2` 后续）。
- 仍未接线：`core.executor` 的 text 协议目前不产出 `DecisionRecord`；
  生产端当前以 initial/short planner 为准，executor 侧仍可由测试注入
  `StepOutcome.decisions`。`basis` observer 对 requirement 锚点/测试结果
  仅支持 snapshot hash，尚未解析语义锚点。

## 5. 验收包

一个验收包至少包含：

- `kind`: `critical` / `batch` / `progress`；
- `trigger`: 为什么现在触发；
- `achievements`: 这段周期的完成项；
- `verification`: 可复跑的证据（测试/提交/claim/hash），不是自陈；
- `decisions`: 本次需要用户选择的决策（`progress` 可不含）；
- `pending_not_due`: 未到期的待决策 id；
- `rework`: 每个决策备选路径的三层返工预估。

## 6. 无人值守

没有用户回答时，推荐路径可以按 ASSUME 继续，但必须：

- 写 `ASK_QUEUE.md`；
- 标 source=ASSUME；
- 保留用户以后改选时的返工计算入口。

不可逆、外部副作用、或没有安全推荐的 critical 不能静默 ASSUME；应 BLOCK。

## 7. 不变量

1. 不静默覆盖用户选择、已确认决策或不可逆操作。
2. 任何假设都有 decision id；任何依赖它的产物可追溯到 `assumes`。
3. 触发优先级不可因“想多推进”而跳过 critical。
4. progress 验收不把未到期的决策包装成必答决策。
5. 阈值可以配置；协议语义不随默认值调整而变。

## 8. 非目标

- 不规定模型 prompt 的每一句话；
- 不承诺 AI 的返工估算精确到代码行；
- 不把 `confidence` 当成校准后的概率；
- 不在本协议里实现 T15 driver、任务 DAG 或事件日志。

## 9. 例子

```text
D2: 负数是拒绝还是返回 0？
basis: REQUIREMENTS.md#A2, src/add.py#add, tests/test_add.py
recommendation: 拒绝（A）
impact: high
reversibility: local
rework[B]: unaffected=[README], affected=[src/add.py, tests/test_add.py],
           scope=small, reason=只改入口分支与测试
```

高影响 D2 立即 critical；若 D2 为普通影响，则等 3 个 batch 决策或 progress
阈值。progress 验收时若队列里只有 D2 一个普通决策，验收包类型仍是 progress，
D2 留在 `pending_not_due`。
