# T15-LONG-AC3：人工审查 / 拒绝回滚 / 重启恢复验收（2026-12-27）

AC1/AC2 都是正常路径；本验收专门走人工审查介入与恢复路径。

## 设置

- 临时仓库 3 个独立模块 + 3 个测试；计划由脚本固定为 T1–T3（避免规划器
  生成数量变化影响路径）。
- 真实 executor（`deepseek-flash`）执行代码修改；reviewer 是**受控 stub**：
  T1 第一次、T2 第一次返回 `ASK_ME`，其余返回 `PROCEED`。
- 人工 accept/reject 由脚本调用 `T15Driver.accept_review` /
  `reject_review` 模拟；动作前后重建新的 `T15Driver` 实例以模拟重启。
- gates 关闭（空 manifest；executor 仍执行 pytest verify）；不是真实 O4 审查
  的替代；AC1 已覆盖真实 O4。

## 结果

- **T1**：executor 1 call → `review_blocked`（ASK_ME）；新 driver 实例
  `accept_review` 成功（`ok`），源码未变、executor 未重跑、pending/queue 清空。
- **T2**：executor 1 call → `review_blocked`（ASK_ME）；`reject_review` 成功，
  `src/calc_b.py` 回滚为初始 bug 版本，task 回到 `active`、pending 清空；
  重跑 executor 第 2 次 → reviewer `PROCEED` → done。
- **T3**：再次新建 driver 实例后继续，executor 1 call → `PROCEED` → 全部完成
  （run `completed`）。
- 最终 3/3 done；review queue 为空、`review.pending.json` 不存在；
  4 executor calls（2304/330 tokens），errors=0。
- 审核轨迹：T1 ASK_ME → 人工 accept（PROCEED）；T2 ASK_ME → reject 回滚 →
  重跑 PROCEED；T3 PROCEED。共 5 份 review 文件（含人工覆盖的 T1）。

## 暴露并修复的缺陷

第一次尝试在 T1 人工 accept 后，T2 没有进入 review_blocked 而被强制 PROCEED：
`accept_review` 替换 reviewer 后没有恢复原 reviewer，后续任务跳过独立审查。
已登记 T15-F9，修复 `t15_driver.accept_review` 在 `finally` 中恢复原 reviewer，
新增回归测试；修复 commit `a1b4d4d`。失败现场保留在
`attempts/attempt1-reviewer-leak/`。

## 边界

- reviewer 是受控 stub、计划固定、gates 关闭；人工动作是 driver API 模拟，
  不是人工 UI/真实人类会话；重启是新建 driver 实例，不是 kill -9。
- 单模型、单条自造小仓库；不宣称 T15 整体验收通过。

证据：`ws/`、`result.json`、`run.log`、`script.py`、
`attempts/attempt1-reviewer-leak/`、`error-candidates/`、`MANIFEST.sha256`。
