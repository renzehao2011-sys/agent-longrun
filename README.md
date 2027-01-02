# agent-longrun

**让 Agent 围绕一个长目标，持续计划、执行、审查与返工。**

[English](./README.en.md) ｜ 简体中文

![Version](https://img.shields.io/badge/version-v1.2-2563eb)
![Offline gate](https://img.shields.io/badge/offline%20gate-534%20passed-16a34a)
![Python](https://img.shields.io/badge/python-3.12-3776ab)
![License](https://img.shields.io/badge/license-MIT-0f766e)
[![Notebook](https://img.shields.io/badge/notebook-v1.1%20overview-8b5cf6)](./notebooks/agent-longrun-v1-overview.ipynb)

> **agent-longrun** 是一个面向长程软件任务的 Agent 工程实验项目：先把需求和
> 验收判据问清楚，再生成可恢复的计划，在受限工作区里执行，经过门禁和检查点
> 审查，最后以证据决定继续、完成、返工还是交给人。
>
> 它不把“一次回答写得像代码”当作完成；**可追溯的计划状态、执行结果、审查
> 记录和成本** 与代码本身同等重要。

## v1.2 速览

| 项目 | 状态 |
|---|---|
| 发布 | **v1.2**，2027-01-02，tag `v1.2` |
| 离线门禁 | **534 passed**（`./run.sh`，不调用真实模型；含文档链接检查） |
| 本版范围 | 规划 P0/P1/P2 闭环：关键节点/窗口/ASK/决策生产、GATE-2 O4+HITL 审批与不可逆保护、T22 受控恢复、REL-GATE-1 发布门禁 |
| 真实模型验收 | `deepseek-flash` 小样本 T15 smoke 与 ASK/decision/replan/HITL risk reviewer 校准完成；证据见 [real-smoke-2027-01-02](./acceptance/real-smoke-2027-01-02/RESULT.md)；v1.1 的双项目真实项目基线保留 |
| 默认执行栈 | 不变：`core/` 自有核心、text、reviewer `auto`、historian `8/2`、`max_turns=12`、WINDOW-1 prompt 上限 3/40/12000 |
| 当前定位 | **不是通用的一键 Agent**；可选增强与未宣称边界见下文及 [TODO.md](./docs/TODO.md) |

> [!NOTE]
> v1.2 在 v1.1 基础上完成规划闭环与发布门禁；真实模型实验仍不进入离线门禁。
> 本版变更摘要见 [docs/RELEASE_NOTES_v1.2.md](./docs/RELEASE_NOTES_v1.2.md)。

## v1.1 速览

| 项目 | 状态 |
|---|---|
| 发布 | **v1.1**，2027-01-01，tag `v1.1` |
| 离线门禁 | **534 passed**（`./run.sh`，不调用真实模型；含文档链接检查） |
| 本版范围 | 核心优化：T15-R6/R7、独立 O4 reviewer（opt-in）、P2 真实证据补齐、运行工具/摘要/OBS-RECEIPT；后续候选实验不纳入本版 |
| 真实项目验收 | **T15/官方 R2 通过**：agent-longrun `d70e62a` 4/4 done、4/4 O4 PROCEED、41 tests；agent-pap `eb61947` 经审查驱动返工后 6/6 done、最新 O4 全 PROCEED、54 tests；用户 2027-01-01 确认 |
| 审查基线 | **T20 21-case** 基线收口：auto 62/63、model 61/63；假阳性 0/36、action 63/63 |
| 默认执行栈 | `core/` 自有核心，`executor_role` / text、reviewer `auto`、planner/reviewer `json_object`、historian `8/2`、`max_turns=12` |
| 当前定位 | **不是通用的一键 Agent**；已知边界见[边界与未宣称](#边界与未宣称) |

> [!NOTE]
> v1.1 的结论来自仓库中已固定、可复核的真实模型证据。真实模型实验不进入
> 离线门禁；离线门禁只跑本仓测试与文档链接检查（当前 534 passed）。

## 为什么做这个

长程任务往往不是单次“写错代码”而失败，而是：

- 需求还没问清就开始执行；
- 初始计划没有验收判据，或者执行过程中目标悄悄漂移；
- 模型改了计划但不留审批记录，或最后无法恢复；
- 测试绿了，但实现没有满足任务契约；
- 审查看起来通过，但补丁绕过了门禁或写路径；
- 成本、调用和失败原因不可追踪。

agent-longrun 用**结构化状态 + 明确门禁 + 可审计证据**处理这些风险：

- **先澄清再规划**：questioner → clarify → REQUIREMENTS.md，缺信息不执行；
- **目标偏离可见**：每一步对比 NOW 与已批准的 `done_when`，分 WARN / REVISE / HUMAN；
- **执行受限**：只允许写入声明的路径；测试默认只读；保存执行前/后的源码快照；
- **审查独立于执行**：检查点审查输出 findings、保留项、verdict，并能触发返工或回滚；
- **恢复可重启**：计划状态、事件、决策、评审队列、成本账本和上下文归档都能持久化；
- **结论带边界**：每项能力都区分“已验证”“有证据但仍有波动”和“尚未宣称”。

## 核心闭环

```mermaid
flowchart LR
  A[任务 / 目标] --> B[T9 需求澄清]
  B --> C[T15 初始规划 + 用户确认]
  C --> D[T15 滑动窗口执行]
  D --> E[core executor<br/>限域修改 / runner / verify]
  E --> F[O3 gates]
  F --> G[O4 检查点审查]
  G -->|PROCEED| H[继续 / 完成]
  G -->|ASK_ME / REVISE| I[人工处理 / 返工]
  I --> C
  D -.-> J[T7 ContextArchive<br/>pressure / historian]
```

一次 `run_step` 的主要决策链：

1. **目标偏离检查**：T19 检查当前任务是否仍映射到已批准的 `done_when`；
2. **需求检查**：任务引用的 `A<n>` 需求若缺回答，先进入 execution-phase clarify；
3. **受限执行**：executor 在限定路径内调用 runner/verify，记录轮次、工具动作和 pre/post 快照；
4. **O3 门禁**：按任务范围/文件 scope 运行门禁；
5. **O4 审查**：模型/auto reviewer 读取只读证据，给出 findings、verdict；
6. **状态推进**：通过则写 evidence 并继续；不通过则进入 review queue、返工或人工处理。

T7 上下文栈贯穿执行阶段：观察结果写入 ContextArchive，按 pressure 回收，旧条目由 historian 压缩，archive 跨 step 持久化。

## 系统分层

| 层 | 主要模块 | 职责 |
|---|---|---|
| 自有执行核心 | `core/` | 三区协议、system 构造、LLM/成本封装、workspace worker、多轮 runner/verify、executor、上下文桥 |
| 需求与上下文 | `workflow/` | T9 questioner/clarify/requirements；T7 ContextArchive、pressure、historian、context policy |
| 计划与编排 | `plan_state.py`、`planning_loop.py`、`planner_adapter.py`、`t15_driver.py`、`t15_runtime.py` | plan.md、DAG/readiness、初始多轮规划、滑动窗口 short replan、driver 与 runtime 装配 |
| 审查与质量 | `checkpoint_review.py`、`reviewer_adapter.py`、`review_queue.py`、`review_qfp.py`、`tool_reviewer_adapter.py` | 检查点审查正本、模型/auto reviewer、评审队列、QFP 语料与指标 |
| 目标与人工控制 | `goal_drift.py`、`decision_gate.py`、`decision_store.py`、`human_queue.py`、`ask_queue.py`、`t15_human.py` | T19 目标偏离、O6 决策、人工升级、人工审核/决策/ASK 入口 |
| 恢复与审计 | `t15_driver.py`、`cost_ledger.py`、`operation_log.py`、`error_registry.py` | pre/post 快照、rollback、review-only 恢复、成本、操作日志、错误候选 |
| 证据与工具 | `tests/`、`golden/`、`acceptance/`、`tools/` | 离线测试、金标、真实模型证据、复跑工具 |

## 关键能力

| 能力 | 目前做了什么 | 边界 |
|---|---|---|
| **T9 需求澄清** | questioner → clarify → `REQUIREMENTS.md` / `ASK_QUEUE.md`；requirement refs 在执行前检查；short planner gaps 可再次澄清 | 真实多轮验收使用自造小仓库，多轮 planner 为受控脚本；不等于真实项目自然触发 |
| **T15 滑动窗口规划 + driver** | 初始规划、用户确认、DAG、预算、验收判据、short replan、计划事件、崩溃恢复、人工入口 | T15-R6/R7 已处理（O4 触发收窄为 marked_done/milestone；O6 milestone/budget 已接线）；T22 最小受控全自动已 opt-in（wip 分支，默认关闭）；T10/T26 等仍后置 |
| **T7 上下文栈** | 观察归档、pressure/回收、historian 压缩、archive 跨 step 持久化、成本记账 | 真实阈值仍按 8/2 默认；更多真实项目/压力窗口待长期校准 |
| **O3/O4 审查** | 任务范围门禁、检查点审查正本、findings/verdict、review queue、自动/模型 reviewer、独立进程只读 reviewer、人工入口 | 独立进程 reviewer 为实验性 opt-in；T20 21-case 61/63 与两条真实项目复核已记录，默认切换未做 |
| **T19 目标偏离** | 精确映射 NOW/done_when；WARN / REVISE / HUMAN；审批和 reproject | 真实项目里自然触发频率仍需长期观察 |
| **O6 决策与人工队列** | DecisionGate、progress（step/artifact/milestone/budget）、review queue、ASK/Decision 人工处理、需求回填 | 不替代人工审批；高风险变更不自动放行 |
| **恢复与回滚** | pre/post 源码快照、review REVERT 回滚、kill -9 后从 plan + events 恢复 | 不是完整文件系统快照；复杂合并仍需人工 |
| **成本与证据** | `cost.jsonl` 按 component/stage 记账；真实模型证据和离线门禁分离 | 真实模型结果不进入离线门禁 |

## v1.1 重点结果

v1.1 在 v1.0 基础上补齐 T15-R6/R7、独立只读 O4 reviewer（opt-in）、
T24/T9/T19 真实证据和运行工具/摘要/回执；默认执行栈未变。

| 验证 | 结果 | 证据 |
|---|---|---|
| **T15 完整 runtime 双项目** | agent-longrun `d70e62a` 4/4 done、4/4 O4 PROCEED、41 tests；agent-pap `eb61947` 经 T4/T5/T3 审查驱动返工后 6/6 done、最新 O4 全 PROCEED、54 tests；用户 2027-01-01 确认 T15/R2 通过 | [t15-fullruntime](./acceptance/t15-fullruntime-2026-12-31/README.md) |
| **T20 21-case 基线** | auto 62/63（98.4%）、model 61/63（96.8%）完整匹配；假阳性 0/36、action 63/63；按确认线（假阳性 0、action 100%、完整匹配 ≥90%）收口，保留 known variance | [t20-21case](./acceptance/t20-21case-2026-12-31/README.md) |
| **T9 真实多轮** | 单轮 questioner→clarify→planner→executor 完成；T1 后 short planner gap 触发第二轮真实 questioner，A1/A2 均保留，T1/T2 分别引用并执行 | [t9-multiturn](./acceptance/t9-multiturn-2026-12-31/README.md) |
| **T19 三档** | WARN 继续、连续 3 步未映射 REVISE 阻断并恢复、REVISE 后两次审批变更 HUMAN 停机并 reproject；真实 full runtime 两条轨迹 0 drift 误报 | [t19-goal-drift](./acceptance/t19-goal-drift-2026-12-31/README.md) |
| **T24 阈值重复采样** | agent-longrun 4 任务四阈值各 3 次：8/2 3/3 且均值成本最低；4/2 3/3 更贵；16/4、2/1 各 2/3 有失败；agent-pap 6 任务 8/2 vs 4/2 均 6/6、8/2 成本更低 | [t24-real-repeats](./acceptance/t24-real-repeats-2026-12-31/README.md) / [agent-pap threshold](./acceptance/t24-agent-pap-threshold-2026-12-31/README.md) |
| **T15 恢复边界修复** | 唯一 active 任务缺 `now` 时自动接续；source history 只记录实际 changed paths，避免后续无关文件导致 rollback 假冲突 | 4 条回归测试；`core/executor.py`、`t15_driver.py`、`goal_drift.py` |
| **T15-R6/R7** | O4 触发收窄为 `marked_done` / `milestone`；DecisionGate 的 milestone/budget trigger 已接线；受控证据入仓 | [v11-t15-r6-r7](./acceptance/v11-t15-r6-r7-2027-01-01/README.md) |
| **独立只读 O4 reviewer（opt-in）** | 独立进程、快照隔离、无凭据、失败/超时/非法报告 fail-closed；T20 21-case 61/63、假阳性 0/36；两条真实项目复核 auto/independent 均 PROCEED，默认仍 `auto` | [v11-o4-indep](./acceptance/v11-o4-indep-2027-01-01/README.md) / [recheck](./acceptance/v11-o4-indep-recheck-2027-01-01/README.md) |
| **P2 真实证据补齐** | T24 新真实任务集与阈值压力轨迹；T9 真实项目自然两轮；T19 WARN→REVISE→HUMAN→reproject 触发链 | [T24](./acceptance/t24-real-newtasks-2027-01-01/README.md) / [T9](./acceptance/t9-natural-2027-01-01/README.md) / [T19](./acceptance/t19-natural-2027-01-01/README.md) |
| **运行工具与回执** | `run_real_project` 默认 dry-run、显式 `--real`；`run_summary` 汇总 plan/cost/review/tests；`run.receipt.json` 记录终态/变更/trace；真实复跑 agent-longrun 4/4 done、20 calls、weighted 4,359,509 | [v11-run-tool-real](./acceptance/v11-run-tool-real-2027-01-01/README.md) |

## v1.2 重点结果

- **规划 P0/P1/P2**：`KeyNode`/`current_key_node`/`Task.key_node_id`
  持久化；关键节点 milestone 全量门禁→O4；`ShortPlan.key_node_id` 与
  `big_step=K<n>: title`；ASK-1/2 问题元数据、结构化 gap、总提问预算；
  WINDOW-1/2 窗口投影、3/40/12000 prompt 上限、replan reviewer/scope
  audit/次数熔断；DECISION-1 planner+executor 决策生产、basis
  requirement/test 语义与冲突 fail-closed。
- **GATE-2 / T22 / HITL**：不可逆决策 O4 审查与共享 `irreversible.py`
  分类；HITL 执行前授权、off/shadow/ask/auto/full、content_sha256 绑定、
  resume/interactive 审批；T22 新增 human_review_needed/review_blocked/
  review_failed 仅 stop 路由与 HITL/review_queue handoff 展示。
- **发布门禁**：`release_gate.py` 7 项 done/not_run/blocked 检查、
  `release-gate.json`、发布清单与 `.github/workflows/release-gate.yml`。
- **真实模型小样本**：T15 smoke（prepare→executor→pytest，`f` 返回 2）与
  ASK/decision/replan/HITL risk reviewer 校准；两次合并前只读 review 的
  阻塞/非阻塞问题均已修复。

## 更多验证与证据

完整索引见 [docs/EVIDENCE_SUMMARY_2026-12-27.md](./docs/EVIDENCE_SUMMARY_2026-12-27.md) 和 [docs/EXPERIMENT_DECISIONS_2026-12-29.md](./docs/EXPERIMENT_DECISIONS_2026-12-29.md)。精选证据：

- **A/B/C 同题三轮**：每轮 A 30 / B 56 / C 6 tests passed；3 轮共 9/9 O4 PROCEED；
- **T15-LONG-AC1..AC5**：6 任务、8 任务多 big-step、人工审查/回滚/重启、10 任务真实 planner、真实 O4 every-step + gates + SIGKILL 恢复；
- **T24-T7**：base（8 步/16 observations/2 historian compress）、pressure probe、12 任务 long2；
- **T20/tool suite**：auto/model QFP 复核、tool reviewer 能力套件、真实 reviewer 截断预算重试；
- **结构化输出/系统/工具调用/报告层**：多组真实 A/B/C pilot，结果和边界均已记录；
- **golden**：g01×3 真实运行通过（p1/P3=1.00），证据在 [`acceptance/t31d_validation/golden-g01/`](./acceptance/t31d_validation/golden-g01/)；
- **error-dataset**：当前 68 条记录（2026-12-31 合并 ERR-062–068，经独立审查 + 人工审批）；错误集不自动写入，合并需人工审批。

> [!IMPORTANT]
> 真实模型验证使用 `deepseek-flash`，默认 `executor_role`。历史 `v_lean` 686B
> 仍保留作可复现对照；同题 smoke 不代表所有真实项目都稳定通过。

## 快速开始

```bash
python3 -m pip install -r requirements.txt
./run.sh                    # 离线测试，不调用真实模型；当前 534 passed
```

离线门禁只覆盖代码测试与文档链接检查，不会调用真实模型、QFP 或长任务。

### 真实模型复跑

```bash
# 只重建 A/B/C 初始工作区并打印命令，不调用模型
python3 tools/rerun_real.py --dry-run

# 真实调用；环境文件里提供 AGENT_LONGRUN_BASE_URL / AGENT_LONGRUN_API_KEY
# （兼容旧名 PAP_BASE_URL / PAP_API_KEY）
python3 tools/rerun_real.py --tasks a b c --env-file /root/.config/pap/.env
```

通用项目复跑（快照工作区重建 + 冻结测试覆盖）：

```bash
# 默认 dry-run：只重建工作区并打印命令，不调用模型
python3 tools/run_real_project.py \
  --workspace /tmp/run --source-repo /root/workspace/pap-longrun \
  --snapshot d70e62a \
  --task-file acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/task.txt \
  --gates acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/gates.yaml \
  --copy-file tests/test_core_worker.py=tests/test_core_worker.py \
  --path core/worker.py --max-steps 8

# 在上一命令末尾显式加 --real 才会真实调用模型

# 任一次运行/证据目录的一页摘要
python3 tools/run_summary.py acceptance/t15-fullruntime-2026-12-31/agent-longrun-four
python3 tools/run_summary.py /tmp/run --json

# 真实运行结束会写 run.receipt.json；也可幂等回填
python3 tools/run_receipt.py /tmp/run --json
```

`t15_runtime.load_env_file()` 默认读取 `/root/.config/pap/.env`，也可用
`AGENT_LONGRUN_ENV_FILE` / `PAP_ENV_FILE` 指定。单任务入口和参数：

```bash
python3 t15_cli.py --help
```

运行会在目标 workspace 生成 `plan.md`、`plan.events.jsonl`、
`REQUIREMENTS.md`、`ASK_QUEUE.md`、`drift.state.json`、`run.log.md`、
`cost.jsonl` 等持久化状态；审查报告、计划历史与上下文归档分别落在
`reviews/`、`plan.history/`、`context.archive.json`。这些产物可回放、可审计，
也会在失败时保留现场。

### 默认配置

| 配置 | 默认值 |
|---|---|
| Executor system | `executor_role`（legacy `v_lean` 686B 保留） |
| Executor 协议 | 文本三区信封；`json_object` 用于 planner/reviewer |
| Reviewer | `auto`（模型判定；普通请求与 model 同 prompt，按需确定性预取证据） |
| Planner / reviewer 输出 | `json_object` |
| Historian 阈值 | `8/2`（min entries / keep entries） |
| 单任务最大轮次 | `max_turns=12` |
| 离线门禁 | `./run.sh`，不调用真实模型 |
| 接受夹具 | accepted A/B/C 任务数据保持不变 |

## 仓库结构

```text
core/                自有执行核心：protocol/system/llm/worker/runner/executor/context_bridge
workflow/            T9 questioner/clarify/requirements + T7 context/pressure/historian
plan_state.py        plan.md 状态、DAG、预算、审批与事件
planning_loop.py     初始多轮规划与 gap check
planner_adapter.py   planner/short planner 的模型适配
t15_driver.py        T15 driver：执行、恢复、审查、回滚、人工入口
t15_runtime.py       真实 runtime 装配与成本/模型接线
checkpoint_review.py O4 检查点审查正本
reviewer_adapter.py  模型 reviewer 适配
review_qfp.py        T20 QFP 语料与指标
goal_drift.py        T19 目标偏离
decision_*.py        O6 决策队列与触发
t15_human.py         人工 review/decision/ASK 入口
tests/               离线测试
golden/              金标任务
acceptance/          真实模型证据与固定工作区
tools/               复跑、统计与辅助工具
docs/                设计、协议、证据索引、待办和历史审计
```

## 设计原则

1. **自有核心**：默认路径只依赖本仓 `core/`、`workflow/` 与本地数据；不 import `pap`/`agent_pap`。
2. **先澄清，再规划**：缺信息不执行；需求回答写入 `REQUIREMENTS.md` / `ASK_QUEUE.md`。
3. **结构化状态优先**：目标偏离、计划修订、人工审批都用显式状态和事件记录，不依赖“模型自称完成”。
4. **执行与审查分开**：O4 审查保留正本、review queue 和人工入口；审查不替换成自评。
5. **写路径受限**：executor 只在声明路径内修改；测试默认只读；回滚不覆盖后续无关改动。
6. **证据可复核**：真实模型结果固定到 `acceptance/`；同时明确尚未验证的边界。
7. **错误集不自动写正本**：运行时只写 candidate，合并需独立审查 + 人工审批。

## 边界与未宣称

- v1.2 已发布，但仍**不是通用的一键 Agent**。
- v1.1 核心优化范围和历史证据保留；v1.2 新增规划 P2、受控全自动、HITL 执行前/审批/交互与发布门禁。
- v1.2 T22 受控全自动默认关闭；接管 8 个 stop（5 个可恢复 + human_review_needed/review_blocked/review_failed 仅 stop），交接→独立无工具 reviewer→主进程校验→既有 PlanStore/approval/DecisionQueue 接口；HITL 执行前授权与 ask/auto/full/resume/interactive 已接，真实模型仅小样本 smoke/校准。
- v1.2 完成规划 P0/P1 与 P2 的 `PLAN-NODE-4`、`PLAN-AMBIG-1`、`PLAN-AMBIG-2`、`PLAN-WINDOW-1/2`、`PLAN-ASK-1/2`、`PLAN-DECISION-1`、`PLAN-GATE-2` 与 REL-GATE-1：关键节点/运行时日志、窗口与 replan reviewer、ASK 结构化 gap/预算、planner+executor 决策与 basis、O4/HITL 审批/不可逆保护、T22 停点路由；真实模型仅小样本 smoke/校准，更多 O4/HITL 自动动作与 ASK 模型侧质量仍为可选增强。
- **已确认**：T15/官方 R2 完整 runtime 两条真实项目（用户 2027-01-01 确认）、T20 21-case 基线（known variance）、T9 真实多轮、T19 三档、T24 默认 8/2 真实阈值证据。
- **仍未宣称**：T15 后置项（T22 完整范围/T10/T26 等）；O4 独立进程 reviewer 的默认切换（T20 61/63 与真实项目复核已记录，当前仍 opt-in、默认 `auto`）；T24 更多真实项目、压力窗口长期校准；T20 100% 无波动。
- T9 目前是自造小仓库的两轮真实验收，多轮 planner 使用受控脚本，不等于真实项目长轨迹自然触发；historian 默认 8/2 有真实重复样本但仍需长期监控。
- O4 的 auto reviewer 仍是模型/确定性预取组合，不是独立进程或完整工具型子 agent。
- T20 的 auto/model 结果存在模型随机性；21-case 基线已收口，但不保证每次重复 100% 一致。
- T24 已有多组真实样本但仍是有限项目、有限任务集；默认 8/2 保持，后续作为长期监控。
- T15 的旧 backend 3 条真实长任务只作历史证据；新核心验收以 2026-12-31 完整 runtime 为准。
- T15-F1/F2/F3 仍 deferred；不改 accepted A/B/C 夹具任务数据；legacy `v_lean` 686B 保留；executor 默认 system 为 `executor_role`。

## 版本与相关仓库

- 当前版本：**v1.2**（2027-01-02，tag `v1.2`），完整发行历史见 [CHANGELOG.md](./CHANGELOG.md)，本版说明见 [RELEASE_NOTES_v1.2.md](./docs/RELEASE_NOTES_v1.2.md)。
- 本仓：`core/`、`workflow/` 与长程工作流编排。
- [agent-pap](https://github.com/renzehao2011-sys/agent-pap)：历史协议核心/优化研究，已冻结为外部参考，不是本仓运行时依赖。
- [error-dataset](https://github.com/renzehao2011-sys/error-dataset)：错误档案原文；合并需独立审查 + 人工审批。

## 文档入口

| 文档 | 内容 |
|---|---|
| [CHANGELOG.md](./CHANGELOG.md) | v0.9–v1.2 发行说明 |
| [docs/RELEASE_NOTES_v1.2.md](./docs/RELEASE_NOTES_v1.2.md) | v1.2 发布说明 |
| [notebooks/agent-longrun-v1-overview.ipynb](./notebooks/agent-longrun-v1-overview.ipynb) | 项目介绍 Notebook（GitHub 直接渲染，只读） |
| [docs/DESIGN.md](./docs/DESIGN.md) | 工作流设计 |
| [docs/T31D_CORE.md](./docs/T31D_CORE.md) | 自有核心设计 |
| [docs/CONTRACT.md](./docs/CONTRACT.md) | 接口契约 |
| [docs/CHECKPOINT_REVIEW_PROTOCOL.md](./docs/CHECKPOINT_REVIEW_PROTOCOL.md) | O4 检查点审查协议 |
| [docs/GOAL_DRIFT_PROTOCOL.md](./docs/GOAL_DRIFT_PROTOCOL.md) | T19 目标偏离协议 |
| [docs/T15_ACCEPTANCE.md](./docs/T15_ACCEPTANCE.md) | T15 验收记录（含 2027-01-01 人工通过） |
| [docs/T20_CHECKPOINT_QFP.md](./docs/T20_CHECKPOINT_QFP.md) | T20 21-case 基线、标签来源与 known variance |
| [docs/EVIDENCE_SUMMARY_2026-12-27.md](./docs/EVIDENCE_SUMMARY_2026-12-27.md) | T15/T24 证据总索引 |
| [docs/EXPERIMENT_DECISIONS_2026-12-29.md](./docs/EXPERIMENT_DECISIONS_2026-12-29.md) | 实验结论与默认行为索引 |
| [docs/TODO.md](./docs/TODO.md) | 待办、决策记录与交接 |
| [docs/TTL_D13_DECISION.md](./docs/TTL_D13_DECISION.md) | D13/TTL 决策 |
| [docs/RELEASE_CHECKLIST.md](./docs/RELEASE_CHECKLIST.md) | 发布前离线门禁、版本、tag 与证据复核 |
| [docs/DEERFLOW_REFERENCE.md](./docs/DEERFLOW_REFERENCE.md) | DeerFlow 2.0 参考笔记（机制借鉴与边界） |
| [docs/INDEPENDENT_O4_REVIEWER.md](./docs/INDEPENDENT_O4_REVIEWER.md) | 独立进程只读 O4 reviewer 设计与边界 |
| [docs/T22_HITL.md](./docs/T22_HITL.md) | HITL 风险分级、精确授权与影子审计 |
| [docs/T22_FULLAUTO.md](./docs/T22_FULLAUTO.md) | T22 最小受控全自动：停点恢复、交接文档、独立无工具审查与安全熔断 |
| [docs/KEY_NODE_PLANNING.md](./docs/KEY_NODE_PLANNING.md) | 关键节点与中规划统一设计及 P0/P1 实现记录 |
| [docs/AMBIGUITY_DECISION_MAP.md](./docs/AMBIGUITY_DECISION_MAP.md) | 歧义、决策、停止状态与审批边界分类表 |
| [docs/AMBIGUITY_META_DEFINITION.md](./docs/AMBIGUITY_META_DEFINITION.md) | 歧义元定义、未知/授权/异常拆分与三视图派生 |

## License

MIT © 2026 renzehao2011-sys
