# 歧义元定义与视图派生（2027-01-02 确认）

> 本文是歧义/决策的统一元定义；具体场景、停止状态与审批边界见
> [AMBIGUITY_DECISION_MAP.md](./AMBIGUITY_DECISION_MAP.md)，DecisionGate
> 协议见 [DECISION_GATE_PROTOCOL.md](./DECISION_GATE_PROTOCOL.md)。

## 1. 元定义

> 在**一个明确的决策点**，基于当前**已批准的目标、约束、证据和授权**，
> 存在两个或以上**可辩护的候选**（目标解释、执行路径、状态处置、验收判定
> 或边界授权选择），现有规则/证据无法唯一、可审计地选出其中一个，并且
> 不同候选会实质改变结果、风险、成本或后续工作。

三个必要条件：

1. **候选可辩护**：每个候选都与硬约束不冲突，有非零星证据支持；不是
   “能想出来”就算候选。
2. **无法唯一选择**：没有优先规则、规则互相冲突，或证据/授权不足以
   套用规则。
3. **实质后果**：选错会改变结果/风险/成本/后续；不能无意识地默认一个。

如果候选里有一个安全、可回退、低影响的默认，可以走“假设 + 可追溯返工”；
否则停止或审批。

## 2. 必须区分的情况

| 情况 | 定义 | 路由 |
|---|---|---|
| **歧义** | 多个合理解释/处置，必须选一个 | 问、假设、审查或阻断 |
| **未知** | 只有一种解释，但缺事实/测量 | 澄清、观察、补证据，不是选路径 |
| **授权缺口** | 动作明确，但当前身份/权限不能执行 | 授权/边界门或 HITL，不是歧义 |
| **异常** | 实际状态偏离预设；可能只有一个已知修复 | 异常恢复；只有多个恢复策略且无法排序时才是“恢复歧义” |

用户确认的拆分规则：

- **跨边界操作**从歧义中拆出：涉及沙盒、权限、数据、外部副作用的操作
  先走授权/边界门；同时存在多个边界内/边界外选项时才记作“边界决策”，
  并且必须携带 `required_authority`、不可自动假设。
- **缺事实**按未知处理（澄清/观察），不叫歧义。
- **状态异常**拆成“观察缺口”和“恢复歧义”：前者先补证据；后者只有
  多个恢复策略且无法排序时才进入歧义。

## 3. 场景派生

| 场景 | 定义 | 典型例子 | 默认路由 |
|---|---|---|---|
| **目标模糊** | 目标/完成条件有多种都自洽的解释 | “优化一下”可能是性能/可读性/兼容性 | 澄清；可安全假设时记 `D<n>` |
| **路径分歧** | 两条以上都能满足硬约束的路径，代价/风险接近 | 两套重构方案、兼容策略 | DecisionRecord；高影响/不可逆 critical |
| **状态异常（观察缺口）** | 观测不在预期模板，但原因是缺数据 | 测试基线突变原因未知 | 观察/诊断，不选路径 |
| **状态异常（恢复歧义）** | 多个恢复动作都合理且无法排序 | 回滚、重试、人工修哪条 | 决策/审查；风险高则阻断 |
| **跨边界操作** | 涉及沙盒/权限/数据/外部副作用边界 | 改仓库外路径、外部写入、不可逆删除 | 独立授权/边界门；多选项时叠加边界决策 |
| **验收歧义** | 什么算 done/怎么验证不清楚 | 只写“测试通过”但无判据 | 澄清/验收对齐，不静默执行 |
| **优先级冲突** | 两个正确目标冲突且无偏好 | 速度 vs 安全、范围 vs 质量 | 偏好决策；高影响/不可逆 critical |

## 4. 三个视图

### 给人工看

- 用业务语言说明：现在要决定什么；A/B 各自结果、代价/风险；推荐项及
  理由；不选会怎样；能否回退；
- 给出 2–3 个具体冲突选项；保留 `decision_id`/证据引用/需要谁决定；
- 不把 `reason_type`、内部 trigger 名称当主信息，但保留可追溯链接。

### 给子 agent 看

- 给有界决策包：已批准目标、硬约束、候选及证据、允许动作/权限范围；
- 只能从已有选项选择、请求补证据或升级；不能新增选项、不能自动批准
  跨边界/不可逆操作、不能递归转交；
- 输出结构化：选择、理由/证据引用、未验证项、影响范围、不确定性。

### 给门禁看

转成结构化条件（如 `ambiguity/v1`）：

- `kind`：goal / path / state_observation / state_recovery / boundary /
  acceptance / priority；
- `blocking`、`impact`、`reversibility`、`required_authority`；
- `safe_default`、`evidence_refs`、`stop_status`、`reason_type`；
- 只能由真实事件/检查触发，不能只声明不可达 trigger；门禁消费统一结构，
  O4/T22/reviewer 不各自重新定义分歧。

## 5. 批次与不可逆（已确认口径）

- `decision_batch_size=3` 统计的是 **open DecisionRecord 数量**，不是
  plan 关键节点数；
  critical 优先级高于 batch；progress 不消费未到期决策（见 DecisionGate
  协议）。
- **不可逆决策立即进入 critical**，不等待 3 个 batch；可立即独立审查或
  交人工决策；任何自动 reviewer 不能替用户自动 resolve 不可逆决策。
  T22 全自动会对停点生成交接并交独立无工具 reviewer 审查，但最终只能
  `stop` 交人工，不能自动 `resolve_decisions`。
- T22 每次停点都立即独立审查；`max_cycles=3` 是循环上限，不是“3 个
  歧义才审”；交接“至少 3 个候选选项”也不是节点计数；O4 是每个关键节点
  完成即触发。

## 6. 当前实现对应

- A<n>/未知：T9 questioner/clarifier、`needs_clarification`；
- D<n>/路径/优先级/不可逆：`DecisionQueue`/DecisionGate、独立
  `decision_reviewer`（不可逆立即 critical + 自动解决保护）、T22 接管
  `decision_review_needed`；
- T19 目标偏离：`GoalDriftMonitor`；
- HITL/跨边界：`HitlGate` R0–R3（当前 T15 仅 opt-in shadow）；
- O4：`checkpoint_review`（key_node_done 等真实触发）。

已实现结构化对象（`PLAN-AMBIG-2` 部分，2027-01-02）：

- `ambiguity.py` 提供 `AmbiguityCandidate` / `AmbiguityRecord`，
  `condition_class`（unknown / authorization / ambiguity）、
  `route_ambiguity`（observe / authorization / human / review / assume）；
- `human_view` 生成业务语言视图，`subagent_view` 生成有界决策包，
  `gate_view` 生成结构化门禁条件；三者从同一个记录派生；
- 校验至少两个可辩护候选、`safe_default` 只能选已有候选、跨边界/不可逆
  不允许 `safe_default`；缺省 `reason_type` 由 `stop_status` 推导；
- 测试在 `tests/test_ambiguity_meta.py`。

已接入的真实消费方（2027-01-02）：

- `ambiguity_from_decision` 将 `DecisionRecord` 投影为统一
  `AmbiguityRecord`（不修改决策、不执行动作）；
- T22 交接的 open decisions 追加 `gate` 路由、`required_authority`、
  `safe_default` 与 `subagent_view`；`resolve_decisions` 对 route=human
  的决策拒绝自动解决；
- driver 在保存任务完成前发现开放 `reversibility=irreversible` 决策时运行
  `irreversible` 层全量门禁，失败 fail-closed 为 `gate_failed`；通过后仍走
  人工/T22，不自动 resolve（`PLAN-GATE-2` 第一切片）。

尚未完全实现的拆分：T22 交接/决策校验已接入结构化视图；driver 的通用
停点路由、HITL/O4 与边界/授权门、异常恢复独立结构化门禁仍是后续
`PLAN-GATE-2`/异常处理
工作；本文先固定分类与命名，避免把未知、授权和异常误记成歧义。
