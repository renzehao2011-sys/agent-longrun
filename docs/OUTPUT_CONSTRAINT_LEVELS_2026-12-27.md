# 输出约束层级：A / B / C 与长程 Agent 信息协议（2026-12-27）

用户提出的三档输出约束：

- **A**：不要求固定格式，内容自由；
- **B**：只要求固定模块名，模块内表达自由；
- **C**：固定模块 + 具体内容字段。

核心判断是“固定信息接口，不固定信息表达”：短项目减少格式干预，长项目
稳定模块、只对关键语义局部使用 C；关键状态使用严格 schema，字段允许
`not_run/unknown` + reason，不能用编造内容填满字段。

## 对这套框架的两处修正

1. **不要把 A/B/C 直接用于动作通道。** T15 executor 的 DELTA/actions 是
   机器执行协议（改文件、观察、替换函数），必须精确可解析，不能退化为 A 或
   纯 B。A/B/C 的取舍主要适用于**报告/交接/审查摘要**；动作通道继续 C 级
   （文本信封或 JSON schema）。
2. **通过率/长度不是唯一指标。** 短/长项目要分开，报告层要测信息完整率、
   准确/虚构率、下游解析成功率、token、跨轮一致性，以及是否影响任务产物；
   “更短”不等于“更有效”。

## 当前实验能说明什么

- 已做的 text vs json_prompt / json_object / json_schema 对比的是 **C 级
  动作协议的序列化与 provider 约束**，不是 A/B/C 报告层实验。
- 26 个金标（修正 g11 签名变更、g17 测试路径两个 harness bug 后）四组均可
  通过；`text` 总 token 最低，结构化输出没有显示通过率优势。
- 自写 6 任务多步骤实验同样四组 6/6，`text` 总 token 最低。
- 因此目前**不能**把“结构化输出更差”外推为“报告层 B 约束也无用”；报告层
  A/B/C 需要单独实验。

## 待做的报告层实验（未实现）

- 状态 A：短任务成功；状态 B：长任务部分完成 + 一个 `not_run` 测试 +
  reason（防止 C 强制填满字段时编造测试结果）。
- 每种状态跑 A/B/C 三档，短/长分开；至少 2 repeats。
- 指标：信息完整率、准确率/虚构率、下游解析成功率、token、跨轮字段一致性、
  最终任务质量。
- 下游解析建议用固定抽取器把报告转成规范字段，再比字段正确性，而不是只
  看文本是否整齐。
- 先做 pilot，再决定是否将 B + 局部 C 接入 historian/reviewer/handoff 报告层。

该实验已拆入 TODO（`OUTPUT-AB-C-REPORT`），不阻塞当前默认协议。

## 2026-12-27 后续补充：固定结构、关键语义、允许缺省、区分可信度

用户进一步明确四条：

1. 固定模块：模块名、层级和基本结构稳定；
2. 关键字段严格：存在、类型、含义、取值规则明确；
3. 允许空状态：`not_run` / `not_applicable` / `unknown` / `blocked` 等，
   不为填字段而编造；
4. 非关键内容自由：解释、分析、补充说明不强制长度/表达。

并要求区分事实、推断和计划，避免把推测当事实、把计划当已完成。

### 需要再改的两点

1. **不要把生命周期状态和认知类型塞进同一个 `status` 枚举。**
   用户示例里 `test.status=not_run`、`architecture.status=inferred`、
   `next_action.status=planned` 混合了三种轴。建议拆开：

   ```yaml
   item:
     kind: fact | inference | plan
     state: done | partial | failed | planned | not_run | not_applicable | unknown | blocked
     evidence_refs: []        # fact 必须能指向证据
     basis: ""                # inference 必填，说明推断依据
     confidence: low|medium|high   # 仅 inference 可选；事实不靠自报置信度
     reason: ""               # 空状态/失败必填
     next_action: ""          # plan/blocked 必填
   ```

   - **fact**：必须有 `evidence_refs`（文件哈希、测试输出、gate 结果等），
     不允许编造；
   - **inference**：必须有 `basis`，`confidence` 只能作为辅助，**不能当
     验证门禁**；自报置信度未校准；
   - **plan**：必须明确 `state=planned` + `next_action`，不能计入已完成；
   - 对 `not_run` / `not_applicable` / `unknown` / `blocked` 都要求 `reason`；
     `blocked` 另需 blocker / 需要谁做什么。

2. **区分“schema 合法”和“语义为真”。** schema 只能保证字段有合法类型/
   枚举；事实是否有证据、测试是否真的通过，仍要由 parser/worker/gates/
   审查和证据链验证。关键字段建议直接复用现有
   `evidence_refs`、gate、review 的 `unverified/not_reviewed` 等数据，不新造
   一个自报信封。

### 更新后的报告层实验指标

除信息完整率、准确/虚构率、下游解析成功率、token、跨轮一致性、任务质量
外，再加：

- fact 的 evidence 可追溯率；
- inference 被误报为 fact 的比率；
- plan 被误报为 done 的比率；
- `not_run`/`unknown`/`blocked` 是否带 reason、是否被强行填成假内容。

该实验仍为 TODO `OUTPUT-AB-C-REPORT`；动作通道继续严格 C，不受此设计影响。

## 第一轮 pilot 结果（2026-12-27）

证据：[acceptance/report-format-ab/](../acceptance/report-format-ab/README.md)。

- 第一版 C 只用一个 `test_status` 字段；长状态同时有 5 个 passed + 1 个
  not_run，模型无法表达，导致 C/C_epistemic 出现 wrong claim。已改
  `tests[]` 列表（每项 command/status/reason），并在第二版重跑。
- 第二版：16 次报告（2 状态×4 组×2 repeats），15/16 成功抽取，C_fields /
  C_epistemic 各 4/4 完整且 wrong=0；A_free 长状态一次抽取器把测试路径误填
  files（报告正文没有当修改文件）；B 短状态一次抽取 JSON 解析异常。
- 报告输出 token 合计：短任务 A346/B132/C_fields252/C_epistemic1666；
  长任务 A1025/B755/C_fields730/C_epistemic5024。
- 初步结论：C_fields 是较平衡候选；C_epistemic 区分 fact/inference/plan 更
  适合关键节点，但每轮都强制过于啰嗦；下一轮修抽取器、补任务质量与更多状态
  后再决定接入。

## 第二轮 pilot（2026-12-27）

证据：[acceptance/report-format-ab2/](../acceptance/report-format-ab2/README.md)。

- 增加 `short_failed`、`long_blocked`；4 状态×4 组×2 repeats=32 份报告；
- 抽取器澄清 files 只列修改文件、tests 逐条列出；32/32 抽取成功、wrong=0；
  31/32 完整；
- 唯一不完整：C_fields 的 long_blocked 一次未抽出 inference（C_fields 没有
  强制 kind 字段）；
- 报告 token（每状态 2 次合计）：C_fields 242/454/775/893 vs C_epistemic
  2712/2316/5083/4764；A/B 介于两者但更不稳定；
- 结论不变：C_fields + per-test tests[] 是较平衡候选；C_epistemic 留给关键
  节点/跨轮交接；仍需端到端任务质量验证后才能接入。

## 下游交接决策实验（2026-12-27）

证据：[acceptance/report-handoff-ab/](../acceptance/report-handoff-ab/README.md)。

- 把第二轮 32 份报告单独交给下一轮模型，判断是否完成、是否继续、下一步动作
  类型和责任人；
- **32/32 决定正确**，A/B/C/C_epistemic 四组无差异；
- C_epistemic 确实带 kind/evidence_refs，但在这 4 类简单状态上没有提高决策
  正确率；C_fields 在 long_blocked 一次缺少 inference 标签，决策仍正确；
- 仍未测真实代码交接后的最终产物/测试，作为 `OUTPUT-AB-C-REPORT4` 后置。

## 真实代码交接实验（2026-12-27）

证据：[acceptance/report-handoff-exec/](../acceptance/report-handoff-exec/README.md)。

- 两场景（short_failed / long_not_run）×（A/B/C/C_epistemic + no_report）×
  2 repeats = 20 次；
- 20/20 executor 成功、最终 pytest 全过；short 只改 `src/calc.py`，long 只改
  `src/lib_6.py`，已完成文件保持不变；
- `no_report` 对照组也全过，说明在这两个简单任务上，workspace 自身信息足够，
  报告格式对最终修复结果没有区分度；
- C_fields 在 long 场景两次都用了 2 次 executor call（先 observe），其他多数
  1 次；C_epistemic 报告 token 重，但下游执行本身 1 次。

结论：报告层格式至少不会破坏真实代码交接；但没有证据支持每轮强制
C_epistemic；若要测报告内容的独立贡献，需要更复杂/缺少源码线索的任务
（`OUTPUT-AB-C-REPORT5`，可选）。报告层暂不接生产。
