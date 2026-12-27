# Attempt 1：暴露 T15-F10（every-step 审查仍跑 milestone 全量门禁）

首次运行：进程在 T1 的 O4 review 前被 SIGKILL，恢复后真实 O4 返回 `NARROW`；
review 报告显示 T1 自身 `src/lib_1.py`/`test_lib_1` 通过，但聚合 milestone 门禁
把尚未执行的 T2–T4 测试也纳入，3 条测试失败，gate.status=fail，所以不能
PROCEED，run 停在 T1。根因是 `T15Driver` 在 `review_mode=every_step` 时仍向
`run_checkpoint_review` 传 `layer="milestone"`；应改用 `step` 层（按 changed
paths 选择当前任务门禁）。

现场：`ws/reviews/R-T1-2-*.json`、`ws/plan.md`、`ws/review.pending.json`。
修复见 T15-F10，代码 commit `2937b53`；修复后重跑 completed。
