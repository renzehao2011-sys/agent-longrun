# agent-longrun

**PAP 长程编排层**：长程自规划、自执行、检查点自审查。

> **状态（2026-12-22，独立化）**：agent-longrun 已从 agent-pap 的 git submodule
> 挂接中拆出，`vendor/agent-pap` 作为普通源码快照保存（来源 `231932a`），
> 默认不再引用主项目目录；后续接回时另开同步流程。设计已定；O0 契约、O6 DecisionGate
> v1、O4 审查输出协议与 driver、O1 plan.md 状态模型、O2 DAG 调度、O3 门禁
> 适配与 O5 错误集注册已落；T15 初始规划、driver 切片、review hook、短程
> replan 与 DecisionGate critical/batch/progress 已落并用真实 T9 测试；
> 已加自然语言双语操作日志 `run.log.md` 和 `plan.history/` 回滚快照；
> 决策队列持久化 `decisions.json`、headless ASSUME/ASK_QUEUE、
> rounds/tokens/wall 预算基础、用户否决后的 plan 返工与 agent-pap executor
> 适配、模型 planner adapter 与 model reviewer adapter 已加；真实模型调用
> 已跑通：单任务 smoke + 3 条长任务（含 O4 审查），
> 3 条真实模型长任务已跑完且 O4 PROCEED，人工复核按建议条件通过。
> 运行记录见 `docs/T15_ACCEPTANCE.md`。
> 已加全链路 `cost.jsonl` 记账和 `t15_costs.py` 汇总。
> checkpoint T20 QFP 11-case（含 3 条真实长任务 holdout）真实 repeats=3 为 29/33，真实 B/C 有漏报，T20 仍未通过。
> 执行清单见 [docs/TODO.md](./docs/TODO.md)，设计见
> [docs/DESIGN.md](./docs/DESIGN.md)，决策批处理协议见
> [docs/DECISION_GATE_PROTOCOL.md](./docs/DECISION_GATE_PROTOCOL.md)，审查输出协议见
> [docs/CHECKPOINT_REVIEW_PROTOCOL.md](./docs/CHECKPOINT_REVIEW_PROTOCOL.md)。
> 跨仓契约见 [docs/CONTRACT.md](./docs/CONTRACT.md)。

## 边界

| 仓库 | 管什么 |
|---|---|
| [agent-pap](https://github.com/renzehao2011-sys/agent-pap) | 协议核心：system / envelope / runner / audit / claims / 金标 / 门禁 / 错误→测试映射 |
| **agent-longrun（本仓）** | 编排层：`plan.md`、滑动窗口递归规划、依赖 DAG 调度、检查点审查、门禁适配、错误集 pin/候选 |
| [error-dataset](https://github.com/renzehao2011-sys/error-dataset) | 错误档案原文；只允许经独立审查 + 人工审查后合并 |

**依赖方向：agent-longrun → agent-pap，不可反向。** 本仓不复制 `pap/` 源码，只通过 agent-pap 的公开入口与固定版本使用它。

`T15`（长任务自规划）、`T19`（长程目标偏离）、`T10`（并行子 agent）从 agent-pap 迁入本仓；agent-pap 保留 `T7`（上下文）和 `T9`（引导提问）。长程验收复用 agent-pap 的 `T20`（Q-FP 审查质量门禁）与 `T21`（金标设计规范）。

## 本地门禁

```bash
./run.sh
```

只跑本仓离线测试（`python3 -m pytest tests -q`），覆盖 T15/T19 分档决策回归；
不调用真实模型、不跑 QFP/真实长任务。当前门禁 156 passed。

## 已确认的决定（2026-12-19）

1. **只做编排层**，不复制协议核心；原仓库代码不删。
2. **只做规划递归**：滑动窗口式——小规划只规划相邻的几步；一个大步骤完成后，用最新状态规划下一个大步骤的整体。执行与审查本身不递归。
3. **错误集不自动写正本**：运行时只写 candidate，合并需独立审查 + 人工审查。
4. 仓库公开；`T15` / `T19` / `T10` 在 agent-pap 留指针。
