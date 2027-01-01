# T15 真实长任务运行记录（2026-12-20）

状态：**3 条真实模型长任务已执行，O4 审查 verdict 为 PROCEED；人工复核按建议条件通过（2026-12-20），T15 整体仍未完成。**

> **2026-12-26 新核心补充**：T31-d 自有 `core/` 已用同一 A/B/C 题目做过三轮
> 真实模型复跑，证据在 `acceptance/t31d_smoke/`（第 1 轮）与
> `acceptance/t31d_validation/`（第 2/3 轮 + golden g01×3）——不是本文件
> `acceptance/runs/` 的旧 backend accepted 夹具。三轮均为 A 30 passed/
> B 56 passed/C 6 passed、9/9 O4 PROCEED、测试未修改；g01 golden runner 3/3
> PASS。人工核验唯一 finding 是第 1 轮 B 的已知 `peak_surcharge` minor；
> 仍不宣称 T15 整体验收。

## 运行对象

三条都使用真实模型（`deepseek-flash`）通过 `t15_cli.py` 执行，任务级测试 +
作用域 O3 门禁，`review_mode=milestone`，任务全部完成后做 O4 全量审查。

| 任务 | 组成 | 结果 | 证据 |
|---|---|---|---|
| A | T21 `g21_bigfile_tax`、`g22_access_log`、`g23_task_queue` | 3 个任务 done；30 tests passed；O4 PROCEED | `acceptance/runs/a/`（原 `/tmp/t15-acceptance/a4/`） |
| B | T21 `g24_similar_vars`、`g25_base_override`、`g26_order_matter` | 3 个任务 done；56 tests passed；O4 PROCEED | `acceptance/runs/b/`（原 `/tmp/t15-acceptance/b/`） |
| C | agent-pap `step_run` 的 `mod_1/clamp`、`mod_2/is_even`、`mod_3/safe_div` | 3 个任务 done；6 tests passed；O4 PROCEED | `acceptance/runs/c/`（原 `/tmp/t15-acceptance/c/`） |

每个目录下都有 `plan.md`、`run.log.md`、`reviews/` 和修改后的源码/测试，
accepted 运行夹具已固定在 `acceptance/runs/`（含 MANIFEST 与初始工作区
重建脚本 `reproduce_initial.py`），供人工复核与后续 T20 语料扩展。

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
- 完整 accepted 运行夹具与初始工作区重建脚本已入库 `acceptance/runs/`；
  T15-F4 的 `tools/rerun_real.py` 已提供当前默认真实模型配置的
  一键复跑入口；accepted 运行的历史启动命令未单独保存，但不阻塞复跑。

## 一键复跑（2026-12-21）

```bash
cd /root/workspace/agent-longrun
python3 tools/rerun_real.py --dry-run --base-dir /tmp/t15-dry
python3 tools/rerun_real.py
```

脚本重建初始失败工作区、逐条调用 `t15_cli.py`（默认 auto reviewer /
milestone / 12 steps）、保留每任务日志和 `summary.json`。它使用真实模型，
会消耗 API，且不保证与 2026-12-20 的 accepted 产物逐字一致；运行结果不能
自动算作 T15 整体验收通过。

### 一键复跑实测（2026-12-21）

用 `tools/rerun_real.py` 实跑 A/B/C（base `/tmp/t15-rerun-real-gMtd5o`）：

- A：T1–T3 全部 done、30 passed，但 short planner 在全部任务完成后返回
  gaps（“当前窗口内已无待执行修改任务……”），`run: needs_clarification`；
- B：completed，56 passed；
- C：completed，6 passed；
- 三条 `plan.events` 均无 `drift.*`（0 WARN / 0 REVISE / 0 HUMAN），
  `drift.state.json` 均为 active；`run.log.md` 无预算预警；
  DecisionGate progress 触发 0 次；T19 不是 A 停止的原因。
- 离线指标汇总：`tools/collect_t24_metrics.py` 读出 22 calls、tokens
  in/out 52431/20832、9/9 tasks done、2 completed / 1 needs_clarification。

A 暴露的仍是 T15 short planner 完成判定的模型波动（非 T19），
脚本按真实退出码汇总为 `all_completed=false`、返回 1；本次结果不改变
accepted 夹具，也不构成 T15/T19/T20 整体验收通过。

## 人工复核结果（2026-12-20）

按用户授权，按建议执行：

- **A 通过**：接受 `next_delay` 修复；`task_queue` 的两个既有缺陷
  （`put()` 对 in-flight/已完成 id 会重复入队、文档说并发上限但代码未实现）
  作为后续任务 `T15-F1`、`T15-F2` 登记，不阻塞本次节点。
- **B 通过**：接受 `pricing` 修复；`peak_surcharge()` 仍按旧口径/docstring
  的不一致登记为后续 `T15-F3`。
- **C 通过**：补了 `assert safe_div(6, 2) == 3.0`，重新运行 C 的
  `tests` 为 6 passed。

因此，**3 条真实长任务 + 人工复核这一项条件通过**；当时 T15 整体仍未完成
（T20 校准、真实工具型子 agent 等）。2026-12-31 补齐完整 runtime 两条真实
项目，2027-01-01 用户确认 T15/官方 R2 通过；本段保留当时的条件通过记录。
人工复核的“范围外既有缺陷 deferred”决定需要在下一次续跑时保留。

## 2026-12-31 完整 runtime 首轮（新核心，经审查驱动返工）

用真实 questioner / 初始 planner / short planner / executor / auto reviewer +
按文件 scope 的 O3 gates + O4 every-step，在两条真实项目快照上跑：

- **agent-longrun `d70e62a` 4 任务**：prepare ready，4/4 done，run completed，
  4/4 O4 PROCEED（T2/T4 各 1 条 minor），最终验收测试 41 passed；
  28 calls，tokens 342476/113390，weighted 6,011,976，errors=0。
- **agent-pap pre-R2 `eb61947` 6 任务**：初轮 T1–T3 done，T4 被 O4 审查
  `ASK_ME` 阻断（2 correctness major：否定 verify 保护不完整、`_risk_safe`
  否定窗口漏判真实删除）；按 findings 修改任务/返工后，T4 PROCEED；随后
  T5 审查 `BLOCK`（emit 首次调用 monkey-patch 替换 parse/check，丢失 META/
  E_EMPTY_OK 校验），返工后 PROCEED；T3 另一条 security major（set_docstring
  绕过 `_allowed`）也返工并 PROCEED；最终 6/6 done、最新 O4 全 PROCEED、
  54 tests passed。attempt2 全程 57 calls、tokens 583690/305698、errors=0；
  证据：`acceptance/t15-fullruntime-2026-12-31/agent-pap-six-final/` 及
  attempt2/rework 子目录。
- 结论：完整 runtime 两条真实项目均已跑通；agent-pap 的返工证明 O4 审查能
  真实拦截“测试绿但语义不完整 / monkey-patch 绕过契约 / 安全写路径绕过”。
  T15/官方 R2 于 2027-01-01 由用户确认通过，见文末。


## 人工验收结论（2027-01-01）

用户确认 **T15/官方 R2 通过**。依据为 2026-12-31 两条完整 runtime 真实项目
验收：agent-longrun `d70e62a` 4/4 done、4/4 O4 PROCEED、41 tests passed；
agent-pap `eb61947` 经 T4/T5/T3 审查驱动返工后 6/6 done、最新 O4 全 PROCEED、
54 tests passed。证据保留在 `acceptance/t15-fullruntime-2026-12-31/`。

本次验收范围是 T15 完整 runtime/官方 R2；T15-R6/R7 已于 2027-01-01 单独
处理（R6 收窄 O4 触发范围、R7 接线 DecisionGate milestone/budget，证据
`acceptance/v11-t15-r6-r7-2027-01-01/`），T22/T10/T26、真实工具型子 agent/
独立进程等仍后置，不因本次通过自动完成。v1.0 发布记录见 `CHANGELOG.md`。
