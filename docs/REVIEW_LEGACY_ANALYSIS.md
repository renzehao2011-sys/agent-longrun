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

## T31-c5 逐项分析结论（2026-12-26）

> 本轮只做分析、不改默认链路、不删任何产物。结论是“保留什么、重写什么、
> 删除什么”的建议；实际删除/迁移排在 T31-d 之后。
> 已核对：本仓没有 `reviews/*.md`（`R###`）历史数据；accepted 夹具里的
> 审查归档全部是 O4 的 `reviews/<id>.json`。

### 总原则

- **O4 是唯一审查正本**：继续写 `reviews/<review_id>.json`（含完整 report、
  gate_results、layer、requires_review），不引入第二套审查归档格式。
- **legacy 只保留可移植的思路和测试**，不照搬实现、不接默认运行路径：
  完整记录不截断、写侧不读回做判据、证据与自陈分离、反向验证 judge、
  双指标与测试防篡改守卫。
- **旧依赖不补、不恢复**：不为了旧 legacy 模块恢复 `tests` 表、claims TTL、
  旧 config 覆盖层或旧 audit/ledger/store。
- **删除要等 T31-d**：T31-d 完成自有 core 并完成 fixtures 迁移、确认无默认
  路径依赖后，再删 legacy 实现；vendor 按 T31-d5 的最后一步移除。

### 逐项建议

| 产物 | 建议 | 保留部分 | 不保留/删除部分 | 依据与下游 |
|---|---|---|---|---|
| `workflow/reviews.py` | **不并入 O4、不默认启用；建议 T31-d 后删除实现** | “只写不改判”的依赖隔离思路；完整结构不截断；编号不复用；索引可重建的测试思路 | `R###.md`/`INDEX.md` 归档实现与写侧 API | O4 JSON 已保存完整报告与门禁证据、以 `FileExistsError` 防覆盖；T13 只归档旧 `audit.Verdict`（C1–C7 摘要），无法表达 O4 的 findings/preserve/assumption/verdict。两套同时写 `reviews/` 会制造第二套审查语义。仓库无旧 `.md` 数据，无迁移需求。 |
| `workflow/reviews_query.py` | **建议随 `reviews.py` 一起删除** | 按时间/失败项统计历史审查的读侧思路（未来若要 O4 统计可另写只读工具） | `.md` front-matter 解析；`R###` 查询 API | 没有旧 `R###.md` 数据；O4 归档是 JSON，直接读归档 JSON 即可，不需要另一套读接口。不得把归档读回做判定输入。 |
| `workflow/inspect.py` | **不作为 O4 替代；建议 T31-d 后删除实现**，只保留 E1–E6 的取证思路 | E1“声称改了但无 diff 必须失败”、E4“改动必须在 allowlist 内”、零模型只读取证、签名不接受 `progress_text` | 依赖 `tests` 表的 E2/E5；依赖旧 claims 状态/TTL 的 E3/E6；旧 `Report`/`PROCEED|NARROW|REVERT` 结构 | 最小 store 没有 `tests` 表，E2/E5 只能 N/A；T31-a5/T31-b2 已明确不搬旧 TTL/老化，无法复现 E3/E6 旧语义；O4 已覆盖独立取证与 verdict 协议。E1/E4 应作为新 executor/verify 的约束（见 T31-d3：无实际改动不得 ok；写入受 paths/allowlist 约束），不另设 T14 运行模块。 |
| `tools/qfp.py` | **不接入默认链路；建议 T31-d 后删除实现**，保留文档参考 | 反向验证 judge 的测试思路（漏报/多报/报错位置都要被抓出；`repeats` 扩大分母）；FP/检出/定位/保留/action/精确匹配的口径 | 旧 `audit` judge、C1–C7 语料、旧 `store`/`ledger` 构造 | `review_qfp.py` 已实现 O4 专属语料（18 例 + 工具套件）、`ReviewCase`/`JudgeResult`/`Trial`、同口径指标并增加 severity；`tests/test_review_qfp.py` 已覆盖语料校验、完美 judge、假阳性、severity、真实 holdout、成本记账。旧 QFP 的语料是 C1–C7 七问，与 O4 findings 不对应，迁过来会混两套判据。 |
| `golden/run.py` | **T31-d 后重写**，用本仓自有 core + 本仓 `golden/cases/` | 五步记录“缺任一步不算通过”的完整性约束；中途异常也留记录；测试防篡改守卫接入；结果汇总与 `result.json` | 旧 `pap.compiler/llm/runner/build_system/claims/store` 调用、旧 `HINT` 与旧 IR 字段 | 当前 import 旧核心，不能直接运行；等 T31-d1..d3 自有协议/LLM/executor 落地后重写为薄 runner。五步字段应随自有协议调整，保留的是“完整性+守卫”原则而不是旧字段名。 |
| `golden/repeat.py` | **T31-d 后重写为可注入 run_once 的统计/采样工具** | p1（首次通过率）与 P3（3 次组内至少 1 次通过）双指标实测、带时间窗、断点续跑、失败不中断整批 | 旧 runner/compiler/llm 依赖、旧 HINT | 双指标是用户确定的口径（“两个质量指标都报”），不能因重写丢掉；但统计逻辑与执行器解耦后才能复用于新 core。 |
| 旧 QFP/golden runner 测试（留在 vendor） | **按测试思路逐条迁移，不直接当本仓门禁** | `test_qfp.py` 的漏报/多报/错位/分母扩大；`test_golden_guard.py` 的篡改/缺失检测（自包含部分可先迁移）；`test_golden_health.py`/`test_lint_golden.py` 已迁移 | `test_golden.py` 的真实模型回归（依赖旧 `regress` 与付费模型，不作为离线门禁）；依赖旧 `pap` 的 mock-drive 集成测试 | 旧测试 import 旧核心；迁移时改写为本仓接口。guard 的纯检测测试无旧核心依赖，可在 T31-d 前补进本仓测试。 |
| agent-pap 19 道全量门禁 | **不原样复制；T31-d 后按错误形状重建本仓小门禁清单** | 门禁清单与检查方法：金标起始不通过、金标规范、QFP 反向验证、记账诚实、无副作用、测试防篡改、最终全量 pytest | 旧核心专属：snapshot/pipeline demo/gate_selfcheck/profile/experiments/exp_logs 等 | 逐项映射见下。下一步等 T31-d 自有 core 后只保留能守本仓错误形状的门禁。 |

### 19 道旧门禁的映射建议

| 旧门禁（run.sh 顺序） | 处理建议 |
|---|---|
| 1 snapshot_tool --check、2 pipeline --demo、3 gate_selfcheck | **不搬**：都依赖旧 pipeline/demo workspace；由新 core 的离线端到端 smoke 替代。 |
| 4 audit_fp | **不搬实现**：audit 七问裁判不在新 core；价值由 `review_qfp` 的反向 judge 测试承担（漏报/多报/错位，已补入 `tests/test_review_qfp.py`）。 |
| 5 check_base_state | **已有等价**：`tests/test_golden_health.py`（已在 `run.sh`）。 |
| 6 lint_numbers、7 lint_todo | **只保留方法**：旧的数字口径脚本不搬；TODO 侧保留 handoff 注释必填字段检查（`tests/test_gate_handoff.py`），不复制旧脚本。 |
| 8 check_ledger_honesty、9 check_ledger_tokens | **已重建**：`tests/test_gate_ledger_honesty.py` 断言 provider usage 才是记账来源、模型自述 token 被忽略、缺 usage 记 0 不猜；`tests/test_core_llm.py` 覆盖请求/错误分类。 |
| 10 check_db_side_effect | **已重建**：`tests/test_gate_side_effects.py` 检查 T15 runtime 的 DB/cost 只在目标 root 下，仓库生产库不被改动；accepted 夹具另有 manifest 校验。 |
| 11 profile_check | **不搬**：旧 profile 系统不在 v1 默认路径；危险动作/路径由新 executor 的 allowlist/denylist 与 L2 语义决定（T31-d3 测试）。 |
| 12 exp_log、13 check_experiments | **不搬**：旧 experiments 资产；v1 不含实验日志体系。 |
| 14 concurrency_check | **按需重建**：只在本仓 `workflow.claims`/store 真正并发使用时补并发测试；不复制旧 claims 的整套语义。 |
| 15 chain_audit | **保留方法、后置**：用新协议/executor 的“字段传递/丢值”定向测试替代静态审计；不复制旧脚本。 |
| 16 mutation_check | **已保留**：独立 `tools/mutation_check.py`（无旧核心依赖）移植回本仓；`tests/test_gate_mutation.py` 对 g01/g02/g12 取 3 个变异确认断言能变红。 |
| 17 lint_golden | **已迁移**：`tools/lint_golden.py` + `tests/test_lint_golden.py`。 |
| 18 qfp | **替换为 O4 QFP 的离线测试**：默认门禁只跑 `tests/test_review_qfp.py`（不联网）；真实 QFP 继续作为独立质量评估，不默认跑。旧 `tools/qfp.py` 不启用。 |
| 19 pytest | **已存在**：本仓 `./run.sh`。 |

### T31-c5 结论

- 保留：O4 正本及配合/额外产物不动；上表“保留部分”的设计与测试思路。
- 重写：`golden/run.py`、`golden/repeat.py`（等 T31-d 自有 core）；
  金标/QFP 的旧测试思路按新接口迁移。
- 删除：`workflow/reviews.py`、`workflow/reviews_query.py`、
  `workflow/inspect.py`、`tools/qfp.py` 的实现（已于 2026-12-26 完成）。
- 本轮（T31-c5）不删文件、不改默认；T31-c6..c8 的分析结论已并入本节，实际清理等
  T31-d；T31-c9 的具体重写随 T31-d；T31-c10 的门禁重建随 T31-d 的验收。

> 2026-12-26 进展：T31-d5 已删除 `tools/qfp.py` 实现（`docs/QFP.md` 保留为
> 历史参考，O4 QFP 在 `review_qfp.py`）；`golden/run.py`/`repeat.py` 已按本仓
> `core/` 重写；`workflow/reviews.py`、`reviews_query.py`、`inspect.py` 也已按
> T31-c5 结论删除（O4 JSON 归档为唯一正本）。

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

- [x] T31-c5：逐项分析上表 legacy 产物，先出“保留部分/重写/删除”建议；不改默认（2026-12-26 完成，结论见上）。
- [x] T31-c6：`tools/qfp.py` 与 `review_qfp.py` 的重复/互补分析（数据、judge、指标）。
  → 2026-12-26：旧 C1–C7 语料不复用；保留 O4 `review_qfp.py`，旧
  `tools/qfp.py` 已删除；反向 judge（漏报/多报/错位/repeats 分母）测试已补入
  `tests/test_review_qfp.py`。
- [x] T31-c7：`workflow/reviews*` 与 O4 JSON 归档是否合并/迁移旧数据。
  → 2026-12-26 决定：不合并、无旧 `.md` 数据要迁移；O4 JSON 为正本。
  `workflow/reviews*.py` 已于 2026-12-26 删除。
- [x] T31-c8：`workflow/inspect.py` 的去留及依赖 tests 表问题。
  → 2026-12-26 决定：不用作 O4 替代；最小 store 不补 `tests` 表；E1/E4
  思路由新 executor 的“无净改动不得 ok / 写入范围受限”承担。
  `workflow/inspect.py` 已于 2026-12-26 删除。
- [x] T31-c9：`golden/run.py`/`repeat.py` 等 T31-d 后再重写；旧测试归属。
  → 2026-12-26：已按 `core/` 重写，旧 vendor runner 测试随 vendor 移除；
  `tests/test_golden_guard.py` 覆盖守卫与五步记录/双指标。
- [x] T31-c10：19 道全量门禁按错误集/旧门禁方法去依赖重构（不原样复制）。
  → 2026-12-26：按上表映射，由 `./run.sh` 内的测试承担仍适用的检查
  （金标起始态/规范/守卫、QFP 反向与指标、provider usage/ledger、
  协议/执行上限、fixtures manifest、vendor 独立性、handoff 字段完整性、
  mutation 抽样）；用户 2026-12-26 要求保留当前 `./run.sh`/O4 门禁，旧 pap
  门禁按需挑选（mutation、ledger honesty、side-effect、handoff 检查已保留），
  并从错误集新增 ERR-043/055/008 等回归（`tests/test_gate_error_shapes.py`）。
  依赖旧核心的 demo/pipeline/profile/experiments 等不搬；concurrency 等仅在
  对应新模块需要时再补。
