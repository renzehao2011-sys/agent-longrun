# T15-LONG-AC1：新的 6 任务长验收（2026-12-27）

这是 A/B/C 之外新造的一条较长真实任务，目标是跑通
`clarify → planner → executor → gate → O4 → 结束`，并记录成本/人工/恢复状态。
它不是 T15 整体验收。

## 任务

临时仓库在同一题面下包含 6 个相互独立的小模块（inventory、orders、discounts、
shipping、reports、validators）和 6 个测试；初始 6 个测试全部失败。任务明确
给出每个函数的验收行为，并额外留一个真正歧义：

> `shipping_fee(weight_g)` 对负重量应返回什么，仓库和测试都没有约定，请在实现前确认。

运行命令为 `t15_cli.py --run --steps 16 --review-mode milestone --reviewer auto`，
使用 `deepseek-flash` / `v_lean`、真实 questioner/planner/executor/reviewer。

## 三次尝试与发现

1. **Attempt 1（prepare 失败，exit=2）**：clarify 已把 A1（负重量返回 0）写进
   REQUIREMENTS/ASK_QUEUE；真实 planner 为 6 个任务输出 `next` 列表，
   `validate_plan` 报错 `next 最多 2 个`，未执行。修复：planner prompt 明确
   next 上限，`parse_initial_plan`/`parse_short_plan` 超限抛
   `PlannerOutputError`，初始 planner 带错误反馈重试（commit `3ad26dd`）。
2. **Attempt 2（needs_clarification，exit=3）**：6 个任务全部 `ok`、6 个测试
   通过、O4 PROCEED，但 planner 把“tests/ 下所有测试文件未被修改”列成
   `done_when`；任务全完成后 short planner 把该纯验证项作为 gaps 返回，
   questioner 无问题可问，run 以 `needs_clarification` 结束。修复：planner
   prompt 要求“不改测试”这类约束只放 constraints、不另列 done_when；
   short planner 明确测试未修改由 executor 可写范围/门禁保证，不为纯验证项
   返回 tasks/gaps（commit `3ad26dd`）。
3. **Attempt 3（completed，exit=0）**：6 个任务全部 `ok`；T6 出现一次
   `fmt_error` 后重试成功；6 个测试通过；O4 审查 PROCEED、0 findings；
   short planner 返回 `tasks=[]`，run completed。

两次失败和对应修复已登记为 run 侧候选：
`error-candidates/CAND-2026-12-27-planner-next-limit.md`、
`error-candidates/CAND-2026-12-27-validation-only-done-when.md`。

## 最终结果（Attempt 3）

| 项目 | 值 |
|---|---|
| prepare | ready；plan `P1`；`budget.rounds=8` |
| 任务 | 6/6 done（T1–T6；T4 引用 `A1`） |
| 测试 | 6 passed；测试文件未修改 |
| O4 | 1 次 milestone 审查（节点 T6），PROCEED，0 findings |
| 人工 | review queue 未触发；A1 在 `ASK_QUEUE.md` 为 `source=ASSUME`，待人工确认 |
| 恢复 | 无 rollback；每步 pre/post 源码快照在 `ws/source.history/` |
| T7 archive | 未产生（本次 executor 直接 mutate，没有 observe） |
| 总成本 | 11 calls，tokens in/out 14456/5875，errors=0 |

分组件成本：questioner 1（859/171）、planner 1（1390/1956）、
executor 7（6411/2030）、reviewer 1（3049/1596）、short_planner 1
（2747/122）。

## 边界

- 单模型、单条自造小仓库任务；O4 只覆盖 milestone 节点 T6，不是逐任务审查。
- 人工审查队列未触发；A1 的默认回答需要人工确认。
- 这次没有触发 T7 observe/historian，不能当作 T7 长轨迹证据。
- 不据此宣称 T15 整体验收通过。

证据：`ws/`、`cli.log`、`result.json`、`attempts/`、`build_task.py`、
`error-candidates/`、`MANIFEST.sha256`。
