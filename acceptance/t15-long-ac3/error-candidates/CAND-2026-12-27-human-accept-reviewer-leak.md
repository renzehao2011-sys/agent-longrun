# CAND-2026-12-27-human-accept-reviewer-leak：人工 accept 后 reviewer 未恢复，后续任务跳过审查

- **状态**：candidate
- **级别**：S1
- **模块**：pap-longrun / T15 driver
- **作者**：agent
- **来源错误**：
- **数据集版本**：7b444aa70c0e40785fd6ec16931f6c7b6ee607b9

## 现象
T15-LONG-AC3 第一次运行：T1 的 ASK_ME 经人工 `accept_review` 接受后，driver
继续执行 T2；T2 没有进入 review_blocked，而是被强制 PROCEED 并标记 done，
脚本读取 open review item 时 IndexError。日志中 T1 的 human override 之后，
T2 直接出现 `step.review verdict=PROCEED`，review queue 只有 T1。

## 复现
`acceptance/t15-long-ac3/attempts/attempt1-reviewer-leak/ws/run.log.md`：
T1 ASK_ME → T1 PROCEED（HUMAN ACCEPT）→ T2 PROCEED；
`review.queue.json` 只有 T1 已解决项；`plan.md` T1/T2 均 done。

## 根因
`T15Driver.accept_review` 保存了 `original = self.reviewer`，把 `self.reviewer`
临时替换为 `_human_override_reviewer`（固定返回 PROCEED），但 `run_step()` 后
没有恢复原 reviewer；异常/非 ok 返回路径同样会泄漏。之后每个任务沿用 human
override，绕过独立审查。

## 解决
`accept_review` 在 `finally` 中恢复 `self.reviewer = original`；新增回归
`tests/test_t15_driver.py::test_human_accept_restores_reviewer_for_later_tasks`；
修复 commit `a1b4d4d`。修复后 AC3 重跑：T1 accept 不再执行但正常完成；T2
重新进入 ASK_ME、人工 reject 回滚后重跑 PROCEED；T3 正常审查完成。

commit `a1b4d4d`

## 预防
保留回归测试；人工 override 只允许覆盖当前 pending review，后续任务必须恢复
原 reviewer；另补 `run_step` 抛异常/返回非 ok 的失败路径回归
`test_human_accept_restores_reviewer_on_failure_paths`；真实证据见
`acceptance/t15-long-ac3/`。
