# Attempt 1：暴露 T15-F9（human accept 后 reviewer 泄漏）

脚本执行到 `driver2.accept_review(item1.id, ...)` 成功完成 T1 后，继续
`driver2.run_step()` 执行 T2；此时 `accept_review` 没有恢复原来的 reviewer，
driver 仍使用 human override（强制 PROCEED），因此 T2 被直接标记 done，没有
进入 review_blocked，脚本在取 `open_items()[0]` 时 IndexError 退出。

证据：`ws/run.log.md` 中 T1 ASK_ME → T1 PROCEED（human override）→ T2
PROCEED；`ws/review.queue.json` 只有 T1 的已解决项；`ws/plan.md` 中 T1/T2
均为 done；首次运行的 IndexError traceback 摘录见 `attempt1-error.log`。
修复见 T15-F9，代码 commit `a1b4d4d`。
