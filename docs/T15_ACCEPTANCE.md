# T15 真实长任务运行记录（2026-12-20）

状态：**3 条真实模型长任务已执行，O4 审查 verdict 为 PROCEED；人工复核尚未完成。**
因此还不能把 T15 验收标记为通过。

## 运行对象

三条都使用真实模型（`deepseek-flash`）通过 `t15_cli.py` 执行，任务级测试 +
作用域 O3 门禁，`review_mode=milestone`，任务全部完成后做 O4 全量审查。

| 任务 | 组成 | 结果 | 证据 |
|---|---|---|---|
| A | T21 `g21_bigfile_tax`、`g22_access_log`、`g23_task_queue` | 3 个任务 done；30 tests passed；O4 PROCEED | `/tmp/t15-acceptance/a4/` |
| B | T21 `g24_similar_vars`、`g25_base_override`、`g26_order_matter` | 3 个任务 done；56 tests passed；O4 PROCEED | `/tmp/t15-acceptance/b/` |
| C | agent-pap `step_run` 的 `mod_1/clamp`、`mod_2/is_even`、`mod_3/safe_div` | 3 个任务 done；6 tests passed；O4 PROCEED | `/tmp/t15-acceptance/c/` |

每个目录下都有 `plan.md`、`run.log.md`、`reviews/` 和修改后的源码/测试，供人工复核。

## 需要人工复核的点

- A 的旧审查 `reviews/R1.json` 是未带任务范围上下文时给出的 `ASK_ME`
  （指出 `task_queue` 既有缺陷）；后续带任务范围的审查
  `R-T3-6-...` 给出 `PROCEED`。两份都保留，人工需判断“范围外既有缺陷”
  是否接受不修。
- B 的审查有 minor 提示，verdict 为 `PROCEED`。
- C 的审查指出一个测试断言覆盖不足的 minor，verdict 为 `PROCEED`。
- A/B 来自 T21 金标；C 来自 agent-pap `step_run` 模块，不是新 T21 金标。

## 尚未完成

- 人工逐条复核并签字；
- T20 Q-FP 校准；
- 真实工具型审查子 agent；
- 源码级自动回滚；
- 3 条任务的可复现脚本/固定夹具尚未入库（当前在 `/tmp`）。
