# 审查模块清单（2026-12-24）

> 目的：直观看出哪些产物是**实现用户原有审查设计/工作流所必需**，哪些是
> **配合实现**，哪些是**额外增强**，以及哪些是**搬入但 legacy/现在不能用**的。

## 1. 初始设计需求（用户原有设计）

来源：[`CHECKPOINT_REVIEW_PROTOCOL.md`](./CHECKPOINT_REVIEW_PROTOCOL.md)、
T14 独立审查定义、T20 Q-FP、T21 金标规范、用户 2026-12-23 确认。

1. 关键节点/里程碑：**先全量门禁，再独立审查**；没有门禁结果的审查无效。
2. 审查者与生产者不同上下文，**只读**，不改文件、不提交、不递归审查。
3. 审查者读**原始证据**（diff/文件 hash/测试/证据路径），不读生产者自陈。
4. 输出固定 `ReviewReport`：artifacts、findings（where/what/why/fix/reverify）、
   preserve、assumption_check、not_reviewed、unverified、verdict、human_required。
5. `PROCEED` 需门禁通过且无 blocker；有 blocker/门禁 fail 不得 `PROCEED`。
6. 明确的 `preserve`（正确部分不能连带改坏）、假设 basis 检查、未审查/未验证项。
7. 报告绑定输入快照；审查归档；block 后人工升级/accept/reject。
8. 审查器本身要用 Q-FP 校准（T20）；金标遵循 T21 规范并防止测试被改。

## 2. 实际工作流

```text
T15Driver.run_step
  ├─ 任务经 step gate 通过
  ├─ 需要 review（every_step / milestone）
  ├─ 写 review.pending.json
  └─ checkpoint_review.run_checkpoint_review
       ├─ gate_adapter.run_layer：先跑全量/里程碑门禁
       ├─ 构造 ReviewRequest（changed/evidence/context/task）
       ├─ reviewer（model / tool / auto）输出 JSON
       ├─ validate_review_report（协议校验）
       └─ 归档 reviews/<review_id>.json
            ├─ PROCEED → 任务 done
            ├─ REVERT → 回滚/返工
            └─ ASK_ME/BLOCK/NARROW → review_queue.add_blocked
                 └─ t15_review / t15_human：人工 accept / reject
  （审查失败/异常：review_queue.add_failed，fail-closed，不标 done）
```

离线质量评估：`review_qfp.py` 使用 ReviewRequest/GateResult 案例校准 reviewer；
它不修改运行路径。`run.sh` 跑离线测试门禁。

## 3. 产物清单

### A. 实现原有设计/实际工作流所需（核心）

| 产物 | 当前作用 | 判断 |
|---|---|---|
| `checkpoint_review.py` | O4 driver：全量门禁、ReviewRequest/Report、校验、归档 `reviews/<id>.json` | **核心必需**；用户设计正本 |
| `reviewer_adapter.py` | 模型只读 reviewer；证据路径、JSON 校验、独立上下文 | **核心必需** |
| `review_queue.py` | BLOCK/ASK_ME/NARROW 的人工队列，accept/reject/failed | **配合必需**（人工升级） |
| `t15_review.py` | 人工 review list/accept/reject 入口 | **配合必需** |
| `t15_human.py` | 统一人工入口（review/decision/ASK） | **配合/便利**（覆盖 t15_review） |
| `gate_adapter.py` + gate manifest/`run.sh` | O3 全量/步骤门禁；审查前必须先跑 | **前置必需** |
| `docs/CHECKPOINT_REVIEW_PROTOCOL.md` | 用户协议/不变量 | **设计正本** |
| 对应测试（`test_checkpoint_review.py`、`test_reviewer_adapter.py`、`test_human_queue.py`） | 核心协议回归 | **必需** |

### B. 配合质量校准/验收所需

| 产物 | 状态/作用 | 判断 |
|---|---|---|
| `review_qfp.py` | 当前 O4 checkpoint QFP 语料/指标，校准审查器 | **配合质量校准**（不是运行必需） |
| `tests/test_review_qfp.py` | 校准器测试 | **配合** |
| `tools/lint_golden.py` | T21 金标静态规范检查；已搬入可运行 | **配合金标验收** |
| `golden/cases/`、`golden/guard.py`、`golden/build_cases.py` | T21 金标数据/防篡改守卫/构造 | **数据与验收支撑**，非审查运行必需 |
| `tests/test_lint_golden.py`、`tests/test_golden_health.py` | 金标静态/起始状态门禁 | **配合验收** |
| `docs/QFP.md`、`docs/GOLDEN_NORM.md`、`docs/GOLDEN_SOP.md`、`docs/T20_CHECKPOINT_QFP.md` | 质量/规范说明 | **参考文档** |

### C. 额外增强（有功能，但不是初始设计运行必需）

| 产物 | 额外实现的功能 | 状态/说明 |
|---|---|---|
| `tool_reviewer_adapter.py` | 在只读 reviewer 中加受限工具 loop：列目录/读文件/搜索/在隔离副本跑 pytest；有 max_turns/max_tool_calls；最终 JSON 仍 fail-closed 校验 | **额外增强**；当前 `auto` 模式在某些请求上使用；不改变 O4 协议 |
| `t15_human.py` 的 decision/ask/drift 子命令 | 统一人工队列入口，不只 review | **额外便利**；核心 review 由 t15_review/checkpoint_review 完成 |
| `review_qfp.py` | 评测审查器质量，产出 FP/检出/定位/保留/action/精确匹配指标 | **质量工具**，不是默认运行链路 |
| `tests/test_tool_reviewer_adapter.py` | 工具型 reviewer 回归 | 额外增强测试 |

### D. 搬入但 legacy / 现在不能用（括号标注）

| 产物 | 状态 | 具体原因/处理 |
|---|---|---|
| `workflow/reviews.py` | **（legacy，未接线）** | T13 旧归档，写 `reviews/R###.md` + `INDEX.md`；与 O4 JSON 归档重复；不默认启用 |
| `workflow/reviews_query.py` | **（legacy，未接线）** | T13 旧读侧；当前 T15 读 `reviews/<id>.json`；不默认启用 |
| `workflow/inspect.py` | **（legacy，未接线/部分不可用）** | T14 旧 E1–E6 检查；依赖旧 `tests` 表/claims；最小 store 没有 `tests` 表，E2/E5 退化为 N/A；不能替代 O4 |
| `tools/qfp.py` | **（legacy；当前不能直接运行）** | T20 旧 audit QFP，仍 import 旧 `pap.audit`/`ledger`/`store`；未接入默认门禁 |
| `golden/run.py` | **（legacy；当前不能直接运行）** | 仍 import 旧 `compiler/runner/llm/build_system`；只作参考，等 T31-d |
| `golden/repeat.py` | **（legacy；当前不能直接运行）** | 同上；依赖旧 runner/compiler/llm |
| 旧 `test_qfp.py` / `test_golden*.py`（QFP/golden runner 测试） | **（留在 vendor 参考）** | 依赖旧核心；待 T31-d 后重写 |
| agent-pap 的 19 道全量门禁 | **（未搬/待重构）** | 按用户决定：后续参考错误集/旧门禁方法去旧依赖后重构，不原样复制 |

## 4. 结论

- **正本/必需**：O4 `checkpoint_review.py`、`reviewer_adapter.py`、`review_queue.py`、
  `t15_review.py`、`t15_human.py`、`gate_adapter.py`、协议文档和测试。
- **配合**：`review_qfp.py`、T20/T21 工具与金标（lint/cases/health），用于质量校准/验收。
- **额外增强**：`tool_reviewer_adapter.py`、统一人工入口的额外命令、QFP 评测工具。
- **legacy/未接线/不能用**：`workflow/reviews*`、`workflow/inspect.py`、
  `tools/qfp.py`、`golden/run.py`、`golden/repeat.py`；都在表中标出。
- 本轮没有改默认审查链路；O4 用户原有设计继续作为默认正本。


## 5. 保留策略（2026-12-24 用户决定）

- 必需产物、配合实现/质量校准产物、额外产物：**全部保留**。
- legacy/现在不能用产物：**单独分析（先记待做）**，详见
  [`REVIEW_LEGACY_ANALYSIS.md`](./REVIEW_LEGACY_ANALYSIS.md)；不要求整文件保留，
  可只保留数据、指标、守卫、测试思路等有用部分。
- 所有初始设计文档继续保留作参考；不在分析前删除任何产物。

## 6. 2026-12-26 后续状态（T31-d5）

- `vendor/agent-pap` 快照已移除；表中“留在 vendor 参考”的旧 QFP/golden
  runner 测试随 vendor 一起移除（测试思路已按 T31-c5 迁移）。
- `tools/qfp.py` 已删除；O4 QFP 仍由 `review_qfp.py` 负责，`docs/QFP.md`
  保留为历史参考。
- `golden/run.py`/`golden/repeat.py` 已按本仓 `core/` 重写。
- `workflow/reviews.py`、`reviews_query.py`、`inspect.py` 已按 T31-c5
  结论删除（未接线、未进默认链路；O4 JSON 归档仍为正本）。
- O4 正本与必需/配合/额外产物未改。
