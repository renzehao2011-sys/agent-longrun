# 审查 legacy/不可用产物分析（待做，2026-12-24）

> 用户决定：**必需、配合、额外产物都保留；legacy/现在不能用的产物单独分析，
> 不要求整个保留，可以只保留有用部分。先记待做，不改默认链路。**
> 初始设计文档全部保留作参考，不删除。

## 逐项分析清单（先记录，待做）

| 产物 | 为什么是 legacy/不能用 | 可保留的有用候选 | 待决定问题 |
|---|---|---|---|
| `workflow/reviews.py` | T13 旧归档；写 `R###.md`+`INDEX.md`，与 O4 `reviews/<id>.json` 重叠；未接线 | `_next_id`/归档格式/索引生成/只写原则 | 合并进 O4、保留独立归档、只借鉴格式还是删除？不要与 O4 同时默认写 `reviews/` |
| `workflow/reviews_query.py` | T13 旧读侧；未接线 | 按 id/时间查询历史审查的读接口 | 若没有旧 `.md` 数据，是否还需要读侧？可否删除？ |
| `workflow/inspect.py` | T14 旧独立取证 E1–E6；依赖旧 `tests` 表/claims；新最小 store 没有 tests 表，E2/E5 退化 | E1 diff、E3 claim hash、E4 范围等只读取证思路 | 作为 O4 的补充检查（读 gate/执行结果重写），还是只保留思路/删除实现？ |
| `tools/qfp.py` | T20 旧 audit QFP；仍 import 旧 `audit/ledger/store`，当前不能默认运行 | cases、变异算子、FP/检出/定位/保留/action 指标、evaluate(repeats) 口径 | 保留数据/指标并替换 judge，还是由现有 `review_qfp.py` 吸收/重写？ |
| `golden/run.py` | T21 旧金标运行器；依赖旧 `compiler/runner/llm/build_system`，当前不能直接运行 | 五步记录结构、测试篡改守卫接入、结果 schema | 等 T31-d 自有核心后重写，还是改成读取本仓 fixture 的新 runner？ |
| `golden/repeat.py` | T21 双指标重复测量；依赖旧核心 | p1/P3 双指标语义、重复采样/分组口径 | 重写为本仓统计工具，还是只保留文档/示例？ |
| 旧 QFP/golden runner 测试（留在 vendor） | 依赖旧核心；暂未迁入本仓 | 反向验证/坏样本注入/起始不得通过等测试思路 | T31-d 后逐条重写或丢弃，不能直接当本仓门禁 |
| agent-pap 19 道全量门禁 | 未搬；大量依赖旧核心 | 错误→门禁的防错方法、门禁清单/检查思路（错误集已有分类） | 后续按错误集/旧门禁方法去依赖重构，不原样复制 |

## 保留与重写原则

- **必需产物**：`checkpoint_review.py`、`reviewer_adapter.py`、`review_queue.py`、
  `t15_review.py`、`t15_human.py`、`gate_adapter.py`/门禁、协议与测试——全部保留。
- **配合/质量校准**：`review_qfp.py`、`tools/lint_golden.py`、`golden/cases`+
  `guard.py`+`build_cases.py`、金标 health 测试、T20/T21 文档——保留。
- **额外产物**：`tool_reviewer_adapter.py`、统一人工入口额外命令、QFP 评测工具——
  保留；不因为“额外”就删除。
- **legacy**：按上表逐项分析，**可部分保留**（数据/指标/守卫/测试思路），
  不要求整文件保留；任何合入默认链路前必须单独确认，且先解决旧核心依赖。
- **初始设计参考**：以下文档不删，仅作设计参考：
  - [`CHECKPOINT_REVIEW_PROTOCOL.md`](./CHECKPOINT_REVIEW_PROTOCOL.md)（O4 正本）
  - [`REVIEW_ARTIFACT_REVIEW.md`](./REVIEW_ARTIFACT_REVIEW.md)
  - [`REVIEW_MODULE_INVENTORY.md`](./REVIEW_MODULE_INVENTORY.md)
  - [`USER_DESIGN_IDEAS.md`](./USER_DESIGN_IDEAS.md)
  - [`T20_CHECKPOINT_QFP.md`](./T20_CHECKPOINT_QFP.md)
  - [`TOOL_REVIEWER_EVALUATION.md`](./TOOL_REVIEWER_EVALUATION.md)
  - [`QFP.md`](./QFP.md)、[`GOLDEN_NORM.md`](./GOLDEN_NORM.md)、[`GOLDEN_SOP.md`](./GOLDEN_SOP.md)

## T31-c 待做拆分

- [ ] T31-c5：逐项分析上表 legacy 产物，先出“保留部分/重写/删除”建议；不改默认。
- [ ] T31-c6：`tools/qfp.py` 与 `review_qfp.py` 的重复/互补分析（数据、judge、指标）。
- [ ] T31-c7：`workflow/reviews*` 与 O4 JSON 归档是否合并/迁移旧数据。
- [ ] T31-c8：`workflow/inspect.py` 的去留及依赖 tests 表问题。
- [ ] T31-c9：`golden/run.py`/`repeat.py` 等 T31-d 后再重写；旧测试归属。
- [ ] T31-c10：19 道全量门禁按错误集/旧门禁方法去依赖重构（不原样复制）。
