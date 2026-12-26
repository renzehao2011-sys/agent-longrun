# 审查模块产物复核（2026-12-23）

> 目标：按用户要求，在 T31-c 去留之前把 agent-longrun 现有审查链路和刚搬入的
> T13/T14 模块全部列出，确认哪些承载用户原有设计、不能替换/删除。

## 用户原有设计（必须保留）

来自 [`CHECKPOINT_REVIEW_PROTOCOL.md`](./CHECKPOINT_REVIEW_PROTOCOL.md)、
T14 独立审查定义和 O4/T20/T15 验收记录：

1. **先全量门禁，再独立审查**；没有门禁结果的审查无效；
2. 审查者与生产者不同上下文，只读，不修改文件、不递归审查；
3. 审查者读原始证据（diff/测试/hash/证据路径），不读生产者自陈；
4. 报告必须区分产物清单、finding 的
   `location/wrong/why/fix/reverify/evidence_refs`、`preserve`、
   `assumption_check`、`not_reviewed`、`unverified`、`verdict`；
5. verdict 规则：门禁 fail 或有 blocker 时不得 `PROCEED`；
   `preserve` 要明确指出正确部分不能被连带改坏；
6. 报告绑定输入快照（commit/hash/plan revision），旧报告不能冒充新结论；
7. 人工升级、review queue、accept/reject 和 QFP 质量校准都保留。

## 现有产物清单与关系

| 产物 | 职责 | 当前状态 | 与原有设计的关系 |
|---|---|---|---|
| `checkpoint_review.py` | O4 驱动：门禁 → 独立 reviewer → 校验 ReviewReport → 归档 `reviews/<review_id>.json` | **当前 T15/O4 默认链路** | **用户原有设计的正本**：协议字段、verdict、门禁证据、归档都在这里 |
| `reviewer_adapter.py` | 模型只读 reviewer；带 `evidence_paths`；JSON 校验 fail-closed | 当前链路 | 保留；不得被旧 T13/T14 替代 |
| `tool_reviewer_adapter.py` | 带受限只读工具 loop 的 reviewer；隔离副本跑 pytest；最终仍校验 | 当前可选链路 | 保留；是独立审查的扩展，不改变设计 |
| `review_queue.py` | review block 的人工队列，accept/reject | 当前链路 | 保留 |
| `t15_review.py` / `t15_human.py` | 人工 review/decision/ASK 入口 | 当前链路 | 保留 |
| `review_qfp.py` | O4 checkpoint QFP 语料/指标，校准审查器 | 当前 T20 工具 | 保留；用户“审查器本身也要可信”要求的落点 |
| `workflow/reviews.py` | T13 旧归档：`reviews/R###.md` + `INDEX.md` | 刚搬入，**未接线** | 与 O4 JSON 归档重叠；不能替换 O4 正本；暂不默认启用 |
| `workflow/reviews_query.py` | T13 旧读侧 | 刚搬入，未接线 | 同上；保持非默认/待决定 |
| `workflow/inspect.py` | T14 旧独立取证 E1–E6，依赖 `tests` 表/claims | 刚搬入，未接线 | 只能作为参考/辅助检查；没有 O4 的证据路径、preserve、assumption、verdict 完整协议，不能替代 O4 |

**T20/T21 的 `tools/qfp.py` 与 golden 工具**已于 2026-12-23 按用户要求搬入：
- 已搬：`tools/qfp.py`、`tools/lint_golden.py`、`golden/`（cases/guard/
  build_cases/run/repeat 等）、`docs/QFP.md`、`docs/GOLDEN_NORM.md`、
  `docs/GOLDEN_SOP.md`；`tests/test_lint_golden.py`、`tests/test_golden_health.py`
  通过；
- 仍依赖旧核心：`tools/qfp.py`（旧 audit/ledger/store）、`golden/run.py`/
  `golden/repeat.py`（旧 compiler/runner/llm/build_system），已标 legacy，
  不接默认链路；旧 QFP/golden runner 测试暂留 vendor 参考；
- 19 道全量门禁尚未搬，后续按错误集/旧门禁方法去依赖重构。

## 发现

1. **归档格式冲突风险**：`checkpoint_review.py` 写 `reviews/<review_id>.json`，
   `workflow/reviews.py` 写 `reviews/R###.md` 和 `INDEX.md`。目录相同、
   文件后缀不同，不会直接覆盖，但会产生两套审查语义/历史；不能默认同时启用。
2. **旧 `inspect` 不是 O4 的替代品**：它检查 E1–E6，依赖 `tests`/claims 表；
   新 workflow 当前没有 tests 表，且它不产出 O4 的
   `preserve/assumption_check/not_reviewed/unverified/verdict` 结构。
3. **原有 O4 设计已经在默认链路中**：本次复核确认不删除、不替换、不降级
   `checkpoint_review.py`、`reviewer_adapter.py`、`tool_reviewer_adapter.py`、
   `review_queue.py`、`t15_review.py`、`t15_human.py`、`review_qfp.py` 及其协议测试。
4. **T31-c 仍待决定**：`workflow.reviews`/`reviews_query`/`inspect` 是保留为
   非默认 legacy、合并进现有栈、重写还是删除，需要单独决定；在决定前不接线、
   不改默认审查器。

## 结论

- **用户原有审查设计以 O4 `checkpoint_review` 链路为正本，必须保留。**
- T13/T14 新搬模块只作 legacy/reference，不默认启用、不替代 O4。
- 本轮只 review 和记录，不删除任何审查产物、不接新归档、不改默认。

> 2026-12-26 后续：T31-c5 分析（`REVIEW_LEGACY_ANALYSIS.md`）已完成；
> T31-d5 删除了 `tools/qfp.py` 并移除 `vendor/agent-pap`；
> `workflow/reviews*`/`inspect.py` 也已按 T31-c5 结论删除。本文其余
> “仍留 vendor”“待决定”描述为 2026-12-23 当时状态；O4 正本未改。
