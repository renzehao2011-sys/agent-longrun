# ERR-060：human accept 后未恢复原 reviewer，后续任务跳过独立审查

- **日期**：2026-12-27 ｜ **级别**：S1 ｜ **状态**：Fixed
- **模块**：T15 driver（`t15_driver.py`）
- **分类**：pap-longrun / 执行与验收

## 现象

T15-LONG-AC3 第一次运行：T1 的 `ASK_ME` 经人工 `accept_review` 接受后，driver
继续执行 T2；T2 没有进入 `review_blocked`，而是直接以 `PROCEED` 标记 done，
脚本读取 open review item 时 IndexError。日志中 T1 的人工覆盖后，T2 直接出现
`step.review verdict=PROCEED`，review queue 只有 T1。

## 根因

`accept_review` 保存了 `original = self.reviewer`，把 `self.reviewer` 临时替换为
`_human_override_reviewer`（固定返回 `PROCEED`），但 `run_step()` 返回后没有恢复
原 reviewer；异常/非 ok 返回路径同样会泄漏。之后任务沿用 human override，
绕过独立审查。

## 解决

`accept_review` 在 `finally` 中恢复 `self.reviewer = original`；新增回归
`tests/test_t15_driver.py::test_human_accept_restores_reviewer_for_later_tasks`，
并补 `run_step` 抛异常/返回非 ok 的失败路径测试
`test_human_accept_restores_reviewer_on_failure_paths`；
修复 commit `a1b4d4d`。修复后 AC3 重跑：T1 accept 不重跑且正常完成；T2 重新
进入 `ASK_ME`、人工 reject 回滚后重跑 `PROCEED`；T3 正常审查完成。

## 预防

- `[x]` 人工 override 只覆盖当前 pending review，退出路径恢复原 reviewer
- `[x]` 回归测试：人工 accept 后下一任务仍走原 reviewer
- `[x]` 回归测试：`run_step` 抛异常/非 ok 后 reviewer 仍恢复
- `[x]` 失败现场保留：`acceptance/t15-long-ac3/attempts/attempt1-reviewer-leak/`

## 现场

`t15_driver.py` · commit `a1b4d4d` · `acceptance/t15-long-ac3/README.md`
