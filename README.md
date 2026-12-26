# agent-longrun

**长程自规划、自执行、检查点自审查；自有模型执行核心。**

> **v0.9 发行版（2026-12-26，T31-d 离线版基线）**：默认 T15 执行路径已切到本仓
> `core/`（三区自有协议、独立 LLM/成本封装、workspace executor、多轮
> runner/verify、pre/post 源码快照）；planner/reviewer 默认模型调用使用
> `core.llm`；`golden/run.py`/`repeat.py` 与 `acceptance/runs/reproduce_initial.py`
> 改为本仓自有数据/核心；`vendor/agent-pap` 快照、旧 backend 与旧
> `tools/qfp.py` 已移除，原 agent-pap 仓库冻结为外部参考。
>
> 2026-12-26 用新核心对 A/B/C 同题做了 3 轮真实模型复跑：每轮 A 30 passed、
> B 56 passed、C 6 passed，9/9 O4 PROCEED，证据固定在
> [`acceptance/t31d_smoke/`](./acceptance/t31d_smoke/README.md) 与
> [`acceptance/t31d_validation/`](./acceptance/t31d_validation/README.md)；
> golden runner g01×3 真实通过（p1/P3=1.00）。
> 2026-12-26 又做了一次 T31-a/b 接线后的真实模型 smoke：A/B/C 仍
> 30/56/6 passed、O4 PROCEED；定向 smoke 验证执行期 clarify、T7 archive
> 持久化和 historian 成本；证据在
> [`acceptance/t31d_wired_smoke/`](./acceptance/t31d_wired_smoke/README.md)。
> 随后修复 T15-F6（planner budget 校验/反馈重试）并完成真实 C smoke，
> 补了 T31-a4 的真实 questioner→clarify→planner smoke；证据分别在
> [`acceptance/t31-f6-fix/`](./acceptance/t31-f6-fix/README.md) 与
> [`acceptance/t31-a4-t9-smoke/`](./acceptance/t31-a4-t9-smoke/README.md)，
> 完整发行说明见 [CHANGELOG.md](./CHANGELOG.md)。
>
> 保留的用户设计：O4 检查点审查正本（`checkpoint_review.py` 等）、独立只读
> 审查、错误集双审、双语操作日志、否决不全量重来、初始多轮提问规划流程，
> 以及 T22/T26/T28/T29/T30/T31 的方向。
>
> **仍未完成/未宣称**：T15 R2、T19/T20 整体验收、T15 整体长程验收、真实
> 多轮长程 T9 行为一致性和 T24 参数/阈值校准。T9/T7 执行期接线（T31-a1..a4、
> T31-b1/b4）与接线后 smoke 已完成；D13/TTL 已决定不恢复固定步数 TTL。
> `docs/T15_ACCEPTANCE.md` 中的 3 条真实长任务是旧 backend 的历史记录，
> 不能直接当新核心的验收结论。
>
> 执行清单见 [docs/TODO.md](./docs/TODO.md)，设计见
> [docs/DESIGN.md](./docs/DESIGN.md)，自有核心设计见
> [docs/T31D_CORE.md](./docs/T31D_CORE.md)，审查输出协议见
> [docs/CHECKPOINT_REVIEW_PROTOCOL.md](./docs/CHECKPOINT_REVIEW_PROTOCOL.md)，
> 当前接口契约见 [docs/CONTRACT.md](./docs/CONTRACT.md)。

## 边界

| 仓库 | 管什么 |
|---|---|
| [agent-pap](https://github.com/renzehao2011-sys/agent-pap) | 历史协议核心/优化研究；已冻结为外部参考，不是本仓运行时依赖 |
| **agent-longrun（本仓）** | 自有工作流核心（协议/LLM/executor/runner/verify）+ 编排层（plan.md、滑动窗口递归规划、DAG 调度、检查点审查、门禁适配、错误集 pin/候选） |
| [error-dataset](https://github.com/renzehao2011-sys/error-dataset) | 错误档案原文；只允许经独立审查 + 人工审查后合并 |

本仓默认运行时只依赖本仓 `core/`、`workflow/` 与本地数据；不 import
`pap`/`agent_pap`（`tests/test_vendor_independence.py` 守卫）。

## 本地门禁

```bash
./run.sh
```

只跑本仓离线测试（`python3 -m pytest tests -q`）；不调用真实模型、不跑
真实 QFP/真实长任务。当前 **273 passed**。

## 已确认的决定

1. **先完成 agent-longrun v1**（2026-12-24）：原 agent-pap 冻结参考；工作流统一
   在 agent-longrun 开发，v1 后再评估接回/整理。
2. **T31-d 采用自有协议**（2026-12-23）：旧 backend 只作参考/legacy，默认关闭；
   离线门禁通过后切换默认并移除 vendor。
3. **保留用户原有 O4 审查正本**：`checkpoint_review.py`、`reviewer_adapter.py`、
   `review_queue.py`、`t15_review.py`、`t15_human.py`、`review_qfp.py` 等不替换。
4. **错误集不自动写正本**：运行时只写 candidate，合并需独立审查 + 人工审查。
5. **只做规划递归**：滑动窗口式；执行与审查本身不递归。
