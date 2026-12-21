# T30 错误集开始前模块审计（2026-12-22）
> 范围：错误集体系建立前的早期 Sprint 模块（agent-pap Light 主线 + 早期实验/门禁）。
> 方法：静态清点生产 import、测试、实验/工具入口、门禁、文档及 R5 证据；
> 本轮不跑真实模型、不改默认 system/v_lean。

## 模块清单（pap/*.py）
| 模块 | pap 引用 | tests | experiments | tools | 备注 |
|---|---:|---:|---:|---:|---|
| `acceptance` | 0 | 0 | 0 | 0 | 无 import/测试引用；早期 A 类验收分析脚本，疑似孤立 |
| `audit` | 2 | 4 | 1 | 1 |  |
| `build_system` | 12 | 14 | 14 | 0 |  |
| `claims` | 10 | 6 | 6 | 2 |  |
| `clarify` | 1 | 2 | 0 | 0 |  |
| `code_anchors` | 3 | 2 | 2 | 0 |  |
| `compiler` | 6 | 5 | 8 | 0 |  |
| `config` | 9 | 4 | 1 | 1 |  |
| `context` | 5 | 6 | 0 | 0 |  |
| `context_policy` | 2 | 1 | 0 | 0 | 仅 step_run/run_task 引用；T15/agent_pap_executor 未传 retention/context_policy |
| `envelope` | 7 | 5 | 10 | 0 |  |
| `executor` | 4 | 7 | 3 | 1 |  |
| `gate_selfcheck` | 0 | 0 | 0 | 0 | run.sh 第 3 道门禁入口，非被 import |
| `handoff` | 1 | 1 | 0 | 0 |  |
| `historian` | 0 | 1 | 0 | 0 | T7 模块，仅 tests 一处；生产 pap 无 import（需确认是否应接线） |
| `inspect` | 1 | 1 | 0 | 0 |  |
| `ledger` | 7 | 4 | 3 | 2 |  |
| `llm` | 5 | 1 | 7 | 0 |  |
| `notify` | 2 | 1 | 0 | 0 |  |
| `pipeline` | 0 | 4 | 0 | 0 | run.sh 的 demo 入口，非被 import |
| `pressure` | 1 | 2 | 0 | 0 |  |
| `profile` | 0 | 1 | 0 | 1 | 仅 tools/profile_check.py + tests；生产无 profile.allow 调用 |
| `progress` | 4 | 5 | 2 | 1 |  |
| `questioner` | 0 | 1 | 0 | 0 | 仅 tests；T15 通过 vendored agent-pap 直接使用，agent-pap 内无生产 import |
| `reasoning_growth` | 0 | 1 | 0 | 1 |  |
| `regress` | 0 | 1 | 0 | 0 | L5 离线回归入口，非被 import |
| `requirements` | 2 | 3 | 0 | 0 |  |
| `reviews` | 2 | 1 | 0 | 0 |  |
| `reviews_query` | 0 | 1 | 0 | 0 |  |
| `router` | 2 | 3 | 0 | 0 |  |
| `run_task` | 0 | 1 | 0 | 0 | L5 CLI 入口，非被 import |
| `runner` | 4 | 12 | 17 | 1 |  |
| `runner_dual` | 1 | 1 | 0 | 0 |  |
| `select_tools` | 0 | 1 | 1 | 0 | 仅 experiments + tests；文档明确当前不在生产路径 |
| `session` | 0 | 2 | 1 | 1 |  |
| `skel_quality` | 0 | 1 | 0 | 0 | 仅 tests/gate_selfcheck 的故障注入清单，未来 compiler 验收器 |
| `step_run` | 0 | 1 | 6 | 1 | L5 入口/历史实验，非被 import |
| `store` | 10 | 16 | 8 | 1 |  |

## 早期实验/门禁脚本

| 对象 | 生产/入口 | 本轮发现 |
|---|---|---|
| `experiments/ab.py` | 早期实验 harness（被 R5 脚本和测试使用） | 无本轮新问题；测试覆盖其抽取/按测试判定 |
| `experiments/ablation.py` | 单轮消融实验 | 输出路径改为 `experiments/results/`；docstring 对齐 6/6 |
| `experiments/fix_probe.py` | R5 逐段切除 | 输出路径修正；标注 705B V3 与当前 686B v_lean 不同 |
| `experiments/crossdomain.py` | R5 跨域实验 | 输出路径修正；docstring 2/6 替代错误 3/3；明确不含 runner/HINT |
| `experiments/tool_prune.py` | R2 工具剪枝 | 已知旧结论混杂 observe/verify；R2 新复核见 T28 |
| `experiments/accept_probe.py` | ACCEPT 载体实验 | 仅 docs/实验级；未改 |
| `tools/*` + `run.sh` | 门禁/统计/审计 | gate_selfcheck 在 run.sh；profile_check 只做静态守卫 |

## 问题候选（先记录，不擅自改默认）

1. **R5 证据口径/可复现性**：见 [`V_LEAN_AUDIT.md`](./V_LEAN_AUDIT.md)。
   已修脚本输出路径/过时 docstring；v_lean 默认未改，仍待 runner 对照。
2. **historian 未接线**：`pap/historian.py` 在 pap 内无 import，只有 1 个测试；
   若 T7 上下文压缩应在生产 runner 生效，当前实际不会执行它。需要确认
   T7 是否只交付了模块能力还是漏了接线。
3. **profile 守卫仅在工具/测试层**：`pap/profile.py` 无 pap 生产 import，
   只有 `tools/profile_check.py` 与测试；当前危险动作清单本身没有生产调用点，
   因此“profile.allow 必须显式问”的约束没有运行时执行路径。需确认这是
   MVP 阶段有意留下，还是应补到真实动作入口。
4. **context_policy 未进入 T15 执行路径**：只有 `step_run.py`/`run_task.py`
   使用 `context_policy`；`agent_pap_executor` 调 `runner.drive` 时没有传
   `retention`/`context_policy`。T15 长程可能没有按 T7 策略回收上下文，
   需要与 `run_task`/`step_run` 对齐或明确不启用。
5. **questioner/acceptance 的孤立状态**：`pap/questioner.py` 在 agent-pap
   内只有测试引用，T15 通过 vendored submodule 调用；`pap/acceptance.py`
   无 import/测试引用。前者是跨仓调用，后者疑似孤立文件，先记录不改。
6. **select_tools/skel_quality 的实验态**：`select_tools` 明确不在生产路径，
   R2 结果 selected 常等于 core；`skel_quality` 是未来 compiler 验收器，
   目前只在测试/故障注入里被引用。二者不是本轮默认改动对象。
7. **README 测试数漂移**：README 写 475 测试，当前 agent-pap 全量 492；
   已把 README 三处测试数改为 492，并通过 `test_readme_numbers.py`。

## T30 结论

- 本轮已修：R5 三脚本输出路径 + stale 数字/docstring，README 测试数，T29/T30 审计文档。
- 需要后续确认/修复：historian 接线、profile 运行时守卫、T15 的
  context_policy 接线、acceptance/questioner 的孤立状态、README 数字。
- 不改 `v_lean`/默认 system，不改 accepted 夹具；记录后回到 T29/T30
  继续逐项处理，T15 R2 暂缓。
