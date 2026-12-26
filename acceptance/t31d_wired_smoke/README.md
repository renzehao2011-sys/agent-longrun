# T31-a/b 接线后真实模型 smoke（2026-12-26）

验证对象：T31-a1..a3（执行期 clarify/need/gap）与 T31-b1/b4（T7
ContextArchive/pressure/historian/archive 持久化/成本）接线后的代码状态
`bbe1930`（在 `2513830` 接线提交上加 `requirement_refs` 过滤修复）。
模型 `deepseek-flash`、`v_lean`、`reviewer=auto`、`review_mode=milestone`；
在 `/tmp` 新目录重建初始工作区，不覆盖 `acceptance/runs/{a,b,c}`。

## A/B/C 结果

| 任务 | 最终测试 | 执行 calls | tokens in/out | O4 审查 | context archive |
|---|---|---:|---|---|---|
| A | 30 passed | 9 | 28331 / 6413 | PROCEED，0 findings | 1 条 observation（src/task_queue.py） |
| B | 56 passed | 7 | 19229 / 6205 | PROCEED，1 条已知 `peak_surcharge` minor | 无（本次无 observe） |
| C | 6 passed | 7 | 8737 / 4159 | PROCEED，0 findings | 无（本次无 observe） |

- 三条均 exit_code=0，测试文件与初始夹具逐字节一致；A 的 T3 走了
  bad_source_retry→observe→mutate→verify 后 PASS。
- `a/`、`b/`、`c/` 各含 `cli.log` 与 `ws/`（已排除缓存、`app.db`、`cost.run`）；
  `summary-ab.json` / `summary-c.json` 是两次 `rerun_real` 的汇总。

## 执行中发现并修复的问题

1. **planner requirement_refs 垃圾值误拦执行**：接线后第一次真实运行中，
   planner 在 `requirement_refs` 里写了 “问题1：改 src/report.py…”、“1” 等
   非锚点文本；执行前置检查把它们当成不存在的 A<n> 锚点，导致 B/C
   `needs_clarification`（未执行）。已修复：planner adapter 与 T15Driver
   只把 `A<n>` 视为 requirement_refs；非锚点忽略并加回归测试。失败运行的
   原始 plan/cli 证据在 `attempts/requirement-refs-misblock/`。
2. **C 的 planner budget 过小**：修复后第一次 A/B/C 运行中 C 的 planner 给出
   `budget.rounds=2`（却有 3 个任务），driver 在 T3 前正常返回
   `budget_exhausted`（这是预算机制按设计生效，不是接线失败）。证据在
   `attempts/ab-run-summary.json`（C exit_code=3）。随后全新重跑 C 得到
   `budget.rounds=3` 并 6 passed；`summary-c.json` 是成功那次汇总。

## 定向 smoke：执行期 clarify + historian（真实模型）

`targeted/` 是受控场景（假 planner 固定 plan，真正的模型调用只有 executor 与
historian）：

- 预置 `REQUIREMENTS.md` 一个未回答的 A1；“改 src/a.py 的 f 返回 2”任务带
  `requirement_refs=("A1",)`。
- 预置 `context.archive.json` 两个 observation 条目；executor 配
  `historian_min_entries=2` / `historian_keep_entries=1`。
- 运行结果：prepare ready；执行期 clarify 把 A1 回答写成 `2`/`source=user`；
  step ok（executor 1 call 741+134 tokens，verify PASS）；historian 1 call
  （398+723 tokens）生成 1 个 compartment；archive 保存后仍保留 2 条记录
  （含被压缩状态）与 1 个 compartment；成本账本分别记录 `executor`/`historian`。
  详见 `targeted/result.json` 与 `targeted/ws/`。

## 校验

```bash
cd /root/workspace/pap-longrun/acceptance/t31d_wired_smoke
sha256sum -c MANIFEST.sha256

cd a/ws && python3 -m pytest tests -q      # 30 passed
cd ../../b/ws && python3 -m pytest tests -q # 56 passed
cd ../../c/ws && python3 -m pytest tests -q # 6 passed
```

## 缺陷记录

真实运行显示的问题都已落到 run 侧候选（不直接改权威
`error-dataset`；合并仍需独立审查 + 人工审查）：

- `error-candidates/CAND-2026-12-26-requirement-refs.md`：planner
  `requirement_refs` 非 `A<n>` 文本被误当锚点拦截（已修，含回归测试）。
- `error-candidates/CAND-2026-12-26-planner-budget-rounds.md`：planner
  `budget.rounds=2` 对 3 个任务导致按设计 `budget_exhausted`（2026-12-26 已修，
  见 `acceptance/t31-f6-fix/`）。
- B 的 `peak_surcharge` minor 是已有 `T15-F3`（deferred），不是本次新发现。

## 边界

- 这是接线后 smoke 与单点受控验证，不是 T15 整体长程验收；不宣称
  T15 R2/T19/T20 通过。
- historian 默认阈值（8 条/压力 execute|force）尚未用真实长轨迹校准；
  本次定向验证人为降到 2/1。
- 失败/修复记录只用于验证与后续候选，不直接写错误集正本。
- 原始 `/tmp/t15-core-*` 不是权威证据；以本目录固定副本与 MANIFEST 为准。
