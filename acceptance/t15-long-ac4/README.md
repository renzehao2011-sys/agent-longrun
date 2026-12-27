# T15-LONG-AC4：真实 planner 的 10 任务长轨迹（2026-12-27）

在 AC1/AC2/AC3 之外补的一条长轨迹：真实 questioner/initial planner/
short planner/executor/reviewer，10 个独立模块任务。

## 设置

- 临时仓库 10 个模块 + 10 个测试；任务文本列出 10 个函数修复要求，
  明确不要改测试；manifest 加载 10 条 pytest gate。
- runtime：`deepseek-flash` / `v_lean`、headless、`allow_assume=True`；
  `review_mode=milestone`、`reviewer_kind=auto`（真实模型审查入口）。

## 结果

- prepare ready；10/10 任务 `done`；run `completed`（“short planner returned
  no more tasks”）；plan revision 21、budget rounds=10。
- 真实 initial planner 生成全部 10 个任务（T1–T10），执行顺序按 planner 给定
  顺序；short planner 1 次调用后收敛。
- O4 milestone 1 次审查（节点 T9）：`PROCEED`，0 findings。
- 成本：14 calls、tokens in/out **16800/4403**、errors=0
  （questioner 1、planner 1、executor 10、reviewer 1、short_planner 1）。
- 未产生 REQUIREMENTS/ASK_QUEUE；无 T7 observe/archive（10 个任务均直接
  mutate）；无人工队列/恢复触发。

## 边界

- 单模型、自造小仓库、一个 big-step；O4 只有 1 次 milestone 审查（节点 T9），
  不是逐任务审查；不宣称 T15 整体验收通过。
- 这次主要补真实 planner + 10 任务执行 + O4 的成本/链路数据，不覆盖人工
  介入（AC3）或多 big-step（AC2）。

证据：`ws/`、`result.json`、`run.log`、`script.py`、`MANIFEST.sha256`。
