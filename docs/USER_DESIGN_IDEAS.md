# 用户原创设计清单（2026-12-23 整理）

> 目的：把“用户提出/要求保留”的设计和后来由 assistant/审计/实验产生的建议分开。
> 以后重写 T31-d、改 T15/T31 时，不能因为这些设计不在新的技术方案里就静默丢掉。
> 来源只列有文档依据的；没找到明确归属的单列“待确认”，不冒充用户设计。

## A. 当前待做中，有明确用户来源、必须保留的设计

| ID | 用户设计/要求 | 现状 | 文档依据 |
|---|---|---|---|
| T22 | **全自动长程模式**：显式开启后不再问人；遇到停止条件先写交接文档，让独立只读子 agent 审查决策，主 agent 校验后继续；保留审计/安全红线 | 未开始（T22-a..e） | TODO「用户要求新增全自动长程模式待办」 |
| T26 | **参考信息缺失时联网搜索**：只补充参考信息，记录 query/来源/时间；外部内容不当指令、不替代门禁/审批，默认关闭/需配置 | 未开始 | TODO「用户要求登记…联网搜索」 |
| T28 | **先自己完整做一遍 R2 形成答案，再让 T15 跑同一任务对照**；不拿 T15 的失败直接当能力结论 | 进行中 | TODO「按用户要求整理待办：新增 T28」 |
| T29 | **对 v_lean 的疑点先记录、先审计，不直接改默认**（保留默认槽，先查证据） | 审计完成，默认未改 | TODO T29「用户 2026-12-21 提出」 |
| T30 | **错误集开始前所有模块逐个过一遍**，先清单/证据/问题候选，不先改默认 | 审计完成 | TODO T30 + 用户 2026-12-22 指示 |
| T31 | **agent-longrun 先独立于 agent-pap 做**：解除 submodule；先搬 T9/T7，T31-c 谨慎决定保留/合并/重写，T31-d 核心本来就要重写；不把未验证的旧设计继续当基础 | T31-a/b/c 模块搬运与 T31-c5 分析完成；T31-d 自有核心离线完成并移除 vendor（2026-12-26）；T9/T7 未接线项、真实模型复跑后置 | TODO T31 + 2026-12-22/23 用户指示 |

## B. 已落地但属于用户设计/要求，重写时必须保留的原则

这些不是“待做项”，但如果 T31-d 重写时丢掉，就等于丢掉了用户当初的验收口径。

1. **独立审查定义（用户定义的“自审查”）**：审查者必须读原始证据
   （diff/测试结果/hash），不读被审者自陈的 `PROGRESS.md`；生成者与审核者不得同上下文。
   - 来源：agent-pap T14 说明「用户定义的自审查」+ 现存 `checkpoint_review`/`reviewer_adapter` 设计。
2. **检查点审查输出形状（O4）**：先跑全量门禁，再让独立只读子 agent 看原始证据；
   输出产物清单、哪里错/为什么错/怎么改/怎么复验、正确部分保留、假设 basis 检查、
   verdict；不递归审查者。
   - 来源：TODO handoff「按用户要求，先全量门禁再让子 agent 看原始证据并输出…」。
3. **错误集晋升双审**：运行中只写 candidate；合并前需独立审查 + 人工审查，
   不能把未经复核的发现直接写成权威错误。
   - 来源：`DESIGN.md`「2026-12-19 用户决定」+ TODO 用户既定要求。
4. **否决推荐方案后不要全量重来**：只返工受影响及下游任务，回滚/重排范围可控。
   - 来源：TODO「用户『否决推荐方案后不要全量重来』的要求」。
5. **实际运行要有双语操作日志**：中文/English 说明 + 回滚提示，便于事后审计/回滚。
   - 来源：TODO「用户要求实际跑时用自然语言双语记录」。
6. **ASSUME 回填只允许覆盖 ASSUME**：已经用户确认/非 ASSUME 的决策不能静默改写。
   - 来源：TODO 决策记录（安全约束，重写时保留）。
7. **用户要求错误→门禁不逐条加门禁**：按错误形状合并防御，避免门禁膨胀。
   - 来源：agent-pap T16「用户判断：逐条加门禁会让门禁繁杂」。
8. **两个质量指标都报，不二选一**；它们回答不同问题。
   - 来源：agent-pap archive PLAN「用户拍板：两个指标都要报」。

## C. 历史用户拍板（已完成或已冻结；重写前知道它们曾经是用户选择）

- **v_lean 默认槽**：2026-11-26 用户拍板保持。后来用户又提出 T29 疑点，
  当前默认未改，但不要把它当成“不可讨论的永久真理”。
- **MVP 先验逻辑、GPU 最后**：用户要求，先跑通手机/Light 线闭环。
- **Light / Heavy 两条线**：用户要求分线，Light 线零 GPU，Heavy 线离线产出配置/模型。
- **先 3b（跑通一条任务）再 3a（金标 20 条）**：用户定的顺序。
- **P0–P8 路线图条件齐了再走**：用户要求按前置条件推进。
- **用另一个对话整体重跑项目而不是只局部打补丁**：用户策略
  （见 agent-pap archive PLAN_LONGTERM）。
- **并行子 agent 永远最后**：agent-pap T10/分叉 D 的排序原则（是否个人设计见 D 项）。

## D. 2026-12-23 用户确认保留的来源待确认项（已升级为保留约束）

用户明确说“第四点都保留”，以下不再按待确认处理：

- **T10 并行子 agent**：保留“最后做、等 T15/成本核算”的设计，不删；
- **T15 初始规划流程**：保留“长程启动前多轮提问 → 规划框架/关键节点/验收判据/
  budget → 用户确认，确认前不执行”的既有设计；
- **T24 阈值/参数真实项目校准**：保留“不能用未经验证的默认值当真实验结论”的
  长期校准目标；
- **T31-c 的决策方式**：保留“先观察、再决定审查模块留/合并/重写”的要求；
  具体 O4 原有设计的正本见 `docs/REVIEW_ARTIFACT_REVIEW.md`。

## E. 2026-12-23 用户追加决定

- **T31-d 采用自有协议**；旧 `agent-pap` backend 只作参考/legacy，**默认关闭**；
- 保留 backend 是为了对照，不是默认依赖；后续独立协议通过离线门禁后再切换；
- **T9/T7 尚未实现的功能先记着、暂不做**；
- **审查模块必须保留用户原有设计**：O4 `checkpoint_review` 链路是正本，
  新搬入的 T13/T14 `workflow.reviews`/`inspect` 不默认启用、不替换。

## 维护规则

- 新写用户提出的设计时，在 TODO/设计文档里标「用户提出/用户要求/用户拍板」；
- T31-d 重写时把 A/B 作为不可静默删除的约束；如果新方案要改变其中一条，
  先单独提出来确认，不要在实现中顺手丢掉。

- **2026-12-23 追加**：用户要求把 T20/T21 的金标和全量门禁搬入审查模块；
  `tools/lint_golden.py`、`golden/`、`tools/qfp.py` 已搬；依赖旧核心的
  qfp/golden runner 标 legacy、不默认启用；19 道门禁按错误集/原门禁方法
  后续去依赖重构。


## F. 2026-12-24 架构决定（用户）

- 先把 **agent-longrun v1** 做完；原 `agent-pap` 暂作参考/冻结，不再作为工作流
  运行时默认依赖。
- v1 后再考虑整理原 `agent-pap`：把 longrun 的 workflow 产物在**改完依赖后**
  加回去，并整理架构。
- **工作流统一在 agent-longrun 开发**；agent-pap 的原优化/研究模块可以继续开发。
- T9/T7 未接线的部分仍按用户要求先记着，v1 不强行纳入。

## G. 2026-12-26 进展

- T31-c5 legacy 逐项分析完成（`REVIEW_LEGACY_ANALYSIS.md`）；按建议在
  T31-d5 删除了旧 `tools/qfp.py` 实现（`docs/QFP.md` 保留参考）。
- T31-d 自有 `core/` 完成并切换默认；`golden/run.py`、`golden/repeat.py`、
  `acceptance/runs/reproduce_initial.py` 改为本仓数据/核心；`vendor/agent-pap`
  与旧 backend 已移除。
- 未做/未宣称：T15 R2、T19/T20 验收；T9/T7 执行期接线已离线完成
  （T31-a1..a3、T31-b1/b4，2026-12-26；接线后真实模型 smoke 未重跑）；
  新核心 A/B/C 已做 3 轮真实模型复跑（`acceptance/t31d_smoke/` +
  `acceptance/t31d_validation/`），golden g01×3 通过，但这不等于 T15
  整体长程验收。
- T31-c5 legacy 实现已清理：`workflow/reviews.py`、`reviews_query.py`、
  `inspect.py` 与旧 `tools/qfp.py` 已删除；O4 审查正本保留。
- 用户 2026-12-26 明确：**T7 上下文栈要保留**
  （`workflow/context.py`、`context_policy.py`、`pressure.py`、`historian.py`、
  `progress.py`），不属于 legacy 删除建议；后续只做接线/增强，不删除。
- 用户 2026-12-26 明确：保留当前 `./run.sh` 与 O4 审查门禁；旧 pap 门禁
  挑需要的保留（mutation、ledger honesty、side-effect、handoff 检查已保留），
  并从错误集新增回归（ERR-043/055/008）。
- 2026-12-26 接线后真实 smoke：A/B/C 30/56/6 passed、O4 PROCEED；定向 smoke
  验证执行期 clarify（A1 回答写回）、T7 archive 持久化与 historian 自动压缩/
  成本；修复 planner `requirement_refs` 非 A<n> 文本误拦执行。证据在
  `acceptance/t31d_wired_smoke/`。
- D13/TTL 决策：不恢复旧 `claims_ttl_steps=8`/固定步数老化；answer claims
  用证据哈希 + 显式 invalidate/rework/人工回答；行为 claim 的 TTL 未来另立
  设计并经 T24 校准（`docs/TTL_D13_DECISION.md`）。

## H. 2026-12-26 用户确认的规划层级

用户提到原有设计包含：**自提问、滑动规划（短规划）、长规划、中规划**；
随后确认“中规划”指**每个大步骤列一个计划**。核对当前实现：

- **自提问**：`workflow/questioner.py`、`workflow/clarify.py`、
  `planning_loop.py` 的多轮 `questioner → clarify → planner → gap check`
  已保留；执行期 clarify/need/gap 状态机已接线（T31-a1..a3，离线测试）。
- **T7 上下文**：`context.py`、`context_policy.py`、`pressure.py`、
  `historian.py`、`progress.py` 保留，并已通过 `core/context_bridge.py`
  接入执行循环（T31-b1/b4，离线测试；接线后真实模型 smoke 未重跑）。
- **长规划**：`make_initial_planner` / `run_initial_planning` 保留
  “多轮提问 → 规划框架/关键节点/验收判据/budget → 用户确认前不执行”。
- **短规划 / 滑动规划**：`make_short_planner` + `T15Driver.replan/run` +
  CLI `--run`/`--max-steps` 保留；窗口耗尽时只规划下一大步骤，
  递归只发生在规划层。执行期返回 gaps 后自动再问 questioner 仍未接。
- **中规划（每个大步骤一个计划）**：当前由两层实现承担：
  initial planner 产出当前大步骤的 `tasks/now/next/big_step`；
  每个大步骤完成后 `T15Driver.replan` 调 short planner 产出下一大步骤的
  `big_step/tasks/now/next`。因此用户所说的中规划已保留在当前实现中，
  不另做独立模块；执行期 gaps 的再问闭环已由 T31-a3 接入（离线测试）。

结论：四项都有对应实现/设计记录；除执行期 T9/T7 接线外，属于已有功能，
不要因为名字不同而误删或重写。
