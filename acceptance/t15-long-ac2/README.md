# T15-LONG-AC2：多 big-step 滑动窗口验收（2026-12-27）

AC1 只走了一个 big-step；本验收专门覆盖“所有任务完成后由 short planner
继续规划下一批任务”的路径。

## 设置

- 临时仓库 8 个独立模块 + 8 个测试；任务分阶段 1（T1–T4）和阶段 2（T5–T8）。
- 为稳定覆盖多 big-step，初始计划由脚本固定为 T1–T4、`plan.done_when` 包含
  全部 8 条目标；真实模型负责 **short planner**、questioner/clarify、
  executor（reviewer 关闭，gates 使用 8 条 pytest manifest）。
- runtime：`deepseek-flash`、`v_lean`、`headless=True`、`allow_assume=True`。

## 结果

- prepare ready；8 个任务全部 `ok`，最终 run `completed`（“short planner
  returned no more tasks”）。
- 真实 short planner 共 3 次调用：
  1. 阶段 1 完成后生成 `阶段 1` 新任务 `['T5', 'T6']`（plan revision 10）；
  2. 这 2 个任务完成后再生成 `阶段 2` 新任务 `['T7', 'T8']`（revision 15）；
  3. 全部完成后返回 `tasks=[]`，收敛完成。
- 最终 8/8 任务 done；plan revision 19；全部测试通过。
- 成本：12 calls、tokens in/out 12854/1930、errors=0
  （questioner 1、executor 8、short_planner 3）。
- 无 requirement_refs、无 T7 observe/archive；reviewer 关闭；人工队列未触发。

## 边界

- 初始计划是脚本固定的，真实模型只验证短程规划与执行；AC1 已覆盖真实
  initial planner/完整 O4。
- 单模型、单条自造小仓库；目的为验证多 big-step 接续行为，不宣称 T15 整体
  验收通过；失败/恢复路径未触发。

证据：`ws/`、`result.json`、`run.log`、`script.py`、`MANIFEST.sha256`。
