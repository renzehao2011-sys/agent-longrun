# v1.2 发布说明（2027-01-02）

## 本版主题

本版在 v1.1 基础上完成规划 P0/P1/P2 的主要实现与受控全自动/发布门禁：
关键节点规划、滑动窗口与中规划审查、ASK 结构化提问/缺口、DECISION
决策生产与 basis 重算、GATE-2 O4+HITL 审批与不可逆保护、T22 停点恢复、
REL-GATE-1 发布门禁。**不宣称通用一键 Agent**；默认执行栈不变。

## 主要更新

- **规划与关键节点**：`KeyNode`/`current_key_node`/`Task.key_node_id`
  持久化与校验；关键节点完成触发 milestone 全量门禁→O4；`ShortPlan`
  关键节点中规划、`big_step=K<n>: title`、未完成任务不可被静默替换。
- **窗口与中规划**：`window_task_ids`、窗口内 evidence 3 条/窗口外摘要 40
  个目录项、requirements 12000 字符上限（按用户要求保留）；replan
  reviewer（runtime callable + 模型 builder + CLI）、scope_diff 审计、
  `max_replans`/`max_replan_streak` 熔断与跨重启 streak 恢复。
- **ASK 与缺口**：`Question` 的 `category`/`key_node_ref`、field 约束、
  同轮/已有问题去重、总提问预算（按唯一问题计数）；`StructuredGap`、
  `gap_details`、`state_observation`/`state_recovery` 类别；T22 对
  boundary/state/goal/priority 缺口仅允许 stop。
- **决策与依据**：initial/short planner 与 executor（text `- decision:` /
  JSON `decisions`）产出 `DecisionRecord`；`Task.assumes`、basis
  requirement/test 语义、DecisionQueue 冲突 fail-closed/幂等处理；
  runtime/CLI decision reviewer 与批/进度配置。
- **GATE-2 与 T22**：开放不可逆决策的 irreversible 层门禁/O4/human；
  HITL 执行前 `Worker` authorize、`hitl_mode`（off/shadow/ask/auto/full）、
  content_sha256 绑定、resume/interactive 审批；共享 `irreversible.py`
  分类；T22 支持 8 个 stop（human_review_needed/review_blocked/review_failed
  仅 stop）并把 HITL pending/review_queue 写入 handoff。
- **发布门禁**：`release_gate.py` 7 项强制检查（done/not_run/blocked，
  not_run 不通过）、模板、checklist 与
  `.github/workflows/release-gate.yml`（`v*` tag / workflow_dispatch）。
- **真实模型验收**：`deepseek-flash` T15 CLI smoke（prepare→executor→pytest，
  `f` 返回 2）和 ASK/decision/replan/HITL risk reviewer 小样本校准；证据见
  `acceptance/real-smoke-2027-01-02/RESULT.md`（不进入离线门禁）。
- **review 修复**：两轮合并前只读 review 发现的重复 decision fail-closed、
  非法 rework、不可逆 O4 human_required、HITL 内容绑定、pending review
  去重、planner 冲突记录等均已修复。

## 兼容性与边界

- 默认 `executor_role`/text、reviewer `auto`、historian **8/2**、
  `max_turns=12` 不变；WINDOW-1 prompt 上限 **3/40/12000** 保留。
- 旧 tag（含 v1.1）不移动、不重建；真实模型/QFP/长任务不进入离线门禁。
- 真实模型验收仅为小样本 smoke/校准，不是新的长程全量验收；更多 O4/HITL
  自动动作、ASK 模型侧质量与通用歧义路由仍留作非阻塞增强项（见 TODO）。

## 验证

- 离线门禁：`./run.sh` → **534 passed**（含文档链接检查，无真实模型）。
- 发布门禁：`python3 release_gate.py --manifest release-gate.json` → 7 项
  全部 done、`overall=done`、`passed=true`。
