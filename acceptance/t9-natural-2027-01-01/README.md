# T9 真实项目自然两轮澄清（2027-01-01）

在 agent-longrun `d70e62a` 快照上选择真实的 `goal_drift.py` 查询任务：
修复 `GoalDriftMonitor._effective_task` 在 `plan.now` 为空时的有效任务选择。
真实 `deepseek-flash` questioner / planner / executor；reviewer 关闭。
没有使用受控 short planner gap，也没有设置 `max_questions` 上限。

任务文本要求“每轮只先确认一个最关键的未定语义”。初始 planning 第 1 轮：

- 真实 questioner 提出 1 个问题（多个 active 任务时选哪个），clarify 写
  `A1`（source=ASSUME，默认按 plan 顺序第一个 active）。
- 真实 planner 明确返回 gap：`plan.now 为空且没有 active 任务时，是否应使用
  readiness 的第一个 ready 任务尚未确认（A2 待回答）`。这是第二轮的真实
  planner gap，不是脚本注入的 gap。
- 第 2 轮真实 questioner 收到该 gap，提出 1 个问题（无 active 时如何选），
  真实用户 answerer 选择“使用 readiness 结果中的第一个 ready 任务”，clarify
  写 `A2`（source=user）。A1 保留，未被覆盖。
- 真实 planner 生成 T1，`requirement_refs=["A1","A2"]`；真实 executor 完成
  T1。

## 结果

- `prepare=ready`，planning rounds = 2；A1/A2 同时保留在
  `REQUIREMENTS.md`，`ASK_QUEUE.md` 记录 A1 的 ASSUME。
- 最终 T1 done，`python -m pytest tests/test_goal_drift.py -q` 为
  **19 passed**；仅 `goal_drift.py` 变更。
- 额外行为检查：多个 active 任务时取 `T2`（plan 中第一个 active），无 active
  时回退到 readiness 的 `T1`，与 A1/A2 一致。
- 成本：6 calls、tokens 20774/5364、weighted 288,974、errors=0；questioner 2、
  planner 2、executor 2 calls。

## 边界

- 这是真实项目快照上的构造任务；任务文本中的“每轮只先确认一个”促使
  questioner 分轮提问，第二轮由真实 planner gap 自然触发，不是受控 gap。
- A1 为 ASSUME、A2 为真实用户回答；reviewer 关闭；该证据证明自然 planner
  gap → 第二轮 questioner → clarify → planner refs → executor 的链，不宣称
  所有真实任务都会自然多轮。
- 证据：`result.json`、`REQUIREMENTS.md`、`ASK_QUEUE.md`、`plan.md`、
  `goal_drift.final.py`、`frozen-tests/`、`script.py`、`logs/`、`MANIFEST.sha256`。
