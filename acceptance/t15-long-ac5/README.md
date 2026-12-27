# T15-LONG-AC5：真实 O4 every-step + gates + SIGKILL 恢复（2026-12-27）

AC4 只有 milestone 审查、AC3 是可 stub reviewer + 新 driver 实例模拟重启；
AC5 补真实 every-step O4、真实 gates、真实进程被 SIGKILL 后恢复。

## 设置

- 4 个独立模块/测试（`lib_1`–`lib_4`），真实 questioner/initial planner；
  task 计划 4 任务；4 条 pytest gate 开启。
- 真实 O4 `reviewer_kind=auto`、`review_mode=every_step`；真实 executor。
- 两个独立子进程：kill 进程在 T1 executor 完成后、真实 O4 调用前通过
  `SIGKILL` 自杀；resume 进程重新构建 runtime，从 plan/review.pending 恢复。
- executor/reviewer 调用记录在 `executor.calls.jsonl`、`review.attempts.jsonl`
  中；`review.pending.json` 与 plan 状态在磁盘上。

## 结果（修复 T15-F10 后）

- kill 进程：`returncode=-9`；marker 写入；`review.pending.json` 存在；
  plan T1=`active`、T2–T4=`pending`；T1 executor 只调用 1 次。
- resume 进程：run `completed`；T1–T4 全 done；T1 未重新 exec；
  T1–T4 **4 次真实 O4 every-step 审查全部 PROCEED、0 findings**；
  每个 review 使用 `layer=step`，对应 gate 各自 pass。
- 最终 `review.pending.json` 不存在；review queue 无 open item；
  executor 调用共 4 次（T1 在 kill 进程 1 次，T2–T4 在 resume 进程各 1 次）。
- 成本：11 calls、tokens in/out **14546/6338**、errors=0
  （questioner 1、planner 1、executor 4、reviewer 4、short_planner 1）。

## 暴露并修复的缺陷

首次尝试在第 1 次 resume 时被真实 O4 判 `NARROW`：T1 自身通过，但 repo 里
`T2–T4` 的测试尚未修复，`milestone` 全量门禁把它们判 fail。根因是
`T15Driver` 在 `review_mode=every_step` 时仍传 `layer="milestone"`。
已登记 **T15-F10**：every_step 改用 `step` 层（按 changed paths 选门禁），
新增回归 `test_every_step_review_uses_step_gate_layer`；修复 commit `2937b53`。
首次失败现场在 `attempts/attempt1-milestone-gate/`。

## 边界

- SIGKILL 被安排在执行后、真实 O4 前（利用 reviewer wrapper 自杀），不是随机
  时刻杀进程；恢复覆盖 pending review，不保证任意写入中崩溃。
- 单模型、自造小仓库；真实 O4 和 gates 已开，但仍不是项目级验收，不宣称
  T15 整体通过。

证据：`ws/`、`result.json`、`run.log`、`script.py`、`runner.py`、
`attempts/attempt1-milestone-gate/`、`error-candidates/`、`MANIFEST.sha256`。
