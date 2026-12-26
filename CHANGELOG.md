# 变更记录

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
