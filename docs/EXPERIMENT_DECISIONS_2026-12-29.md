# 实验决策索引（2026-12-29）

本页汇总 2026-12-27～29 的实验结论、默认行为与证据入口。**实验结果原则上全部
保留为审计证据；只有经过验证且不改变风险边界的改动才进入默认代码。**

## 默认行为（当前 main）

- Executor：`executor_role` 276B system + 文本三区信封；
  `v_lean` 686B 保留可显式对照；可选 `protocol_hint` 参数；
- 动作通道结构化输出：JSON 协议与 `response_format` 可选；executor 默认
  仍文本三区信封；
- Planner / Reviewer：T15 runtime 的 planner / short_planner / reviewer
  （model/auto）默认 `response_format={"type":"json_object"}`；tool reviewer
  保持文本 tool-call 语法；QFP 评测路径暂未改；
- Tool calling：单 `emit_response` 通道仅作实验；默认仍文本协议，不接生产；
- 报告层：A/B/C/C_epistemic 不接入生产；`C_fields + per-test tests[]`
  仅作为候选；
- 动态 system 槽：不启用；默认静态 `executor_role`；
- 代码约束：tests 只读/writable scope、deny list、verify/require_change、
  签名/大改限制继续保留；
- historian：默认 `historian_min_entries=8`、`keep_entries=2`，暂不降低；
- O4 reviewer：`auto`；报告层 schema、tool calling loop 仍未接。
- Executor 稳定性（2026-12-30）：`max_turns=12`；输出 `finish_reason=length`
  时按截断重试（预算 8000→16000→24000，`E_OUTPUT_TRUNCATED` 兜底），半截响应
  不执行；方法/类/模块级常量可替换；未知密钥按 token 边界匹配；真实长轨迹
  使用默认 `8/2` historian。

## 实验与决策

| 实验 | 问题 | 结果摘要 | 决策 | 证据 |
|---|---|---|---|---|
| executor role vs v_lean | 默认 system 用什么 | role 更省且 4/4 done；`v_lean` 保留 | 默认 `executor_role`；legacy 保留 | [executor-system-ab](../acceptance/executor-system-ab/README.md) |
| system 策略 | role / v_lean / 无 system | 6 金标×4 组×2 repeats=48/48；无 system 仅 HINT 最省但样本小 | 默认 role 不变；无 system 不做默认 | [system-strategy-ab](../acceptance/system-strategy-ab/README.md) |
| 结构化输出（动作通道） | text / JSON prompt/object/schema | 全 26 金标与自写 6 任务；text 总 token 最低，修复 g11/g17 金标 bug 后全通过 | 默认 text；JSON 支持保留可选 | [structured-output-ab-all](../acceptance/structured-output-ab-all/README.md)、[long](../acceptance/structured-output-ab-long/README.md) |
| planner/reviewer 结构化输出 | 是否默认 `json_object` | 初版 planner 8/8、reviewer 4/4；扩大 24 次仍全成功；输出减少、输入略增；输出/输入单价比 >0.1875 即更省 | T15 runtime planner/short_planner/reviewer（model/auto）默认切 `json_object`；tool reviewer 保持文本；正式 schema 未测 | [planner-reviewer-ab](../acceptance/planner-reviewer-ab/README.md) |
| tool calling | 原生工具调用是否优于文本/JSON | 单 `emit_response` 工具 48/48；tool 15/15 使用 tool_calls 但 token 最高；首轮发现提示词冲突 | 不接生产；单工具仅证据；多工具 loop 后置 | [tool-calling-ab](../acceptance/tool-calling-ab/README.md) |
| 报告层 A/B/C | 报告约束层级如何取舍 | C_fields/C_epistemic 完整但 C_epistemic 3–10x token；`tests[]` 列表是必要修正 | 不接生产；C_fields+per-test 为候选；C_epistemic 仅关键节点 | [report-format-ab](../acceptance/report-format-ab/README.md)、[ab2](../acceptance/report-format-ab2/README.md) |
| 报告交接 | 报告能否驱动下游决策/代码 | 决策 32/32、简单代码交接 20/20；四组/no_report 无差异 | 不接生产；复杂任务才可能体现报告价值 | [report-handoff-ab](../acceptance/report-handoff-ab/README.md)、[exec](../acceptance/report-handoff-exec/README.md) |
| 动态槽 | 按任务难度动态选 role/无 system | 26 金标×3 组；role/none 26/26，dynamic 25/26；none 最省 | 不做动态槽；默认 role | [dynamic-slot-ab](../acceptance/dynamic-slot-ab/README.md) |
| 代码执行约束 | 提示禁改测试 vs 代码只读 | no_guard 2/2 改测试变绿；prompt_only/code_enforced 均不改测试 | 保留 tests 只读/writable scope；不以样本宣称 code 优于 prompt | [code-enforce-ab](../acceptance/code-enforce-ab/README.md) |
| 真实项目 T15 基线 | T15 在真实项目任务上能否完成 | agent-pap pre-R2 快照 + R2 参考测试：2/2 done、14 tests passed、2 reviewer PROCEED、3 minor；首次 gate 合并配置失败后按文件拆 gate 完成 | 作为真实项目基线；3 minor 已应用到 agent-pap `c2ecdd2` | [t15-r2-agent-pap](../acceptance/t15-r2-agent-pap/README.md) |
| T24 阈值 pilot | historian 阈值怎么选 | 8/2 基线 46 calls/72770/19442；4/2 59/122811/25296；2/1 78/189440/39129；16/4 55/61680/30284；均 12/12 done | 暂不调默认 8/2；后补真实 4 任务采样（见下） | [t24-threshold-pilot](../acceptance/t24-threshold-pilot/README.md) |
| agent-pap 真实长轨迹 | 修复后真实项目能否跑更长 | 6/6 done、54 tests passed、21 calls、235310/70618；archive 13、historian 1；attempt1–3 失败保留 | 作为真实项目长轨迹基线；6 任务 54 tests | [t15-agent-pap-long](../acceptance/t15-agent-pap-long/README.md) |
| agent-longrun 快照长轨迹 | T15 能否完成自身仓库真实修复 | d70e62a 4 任务 4/4 done、39 tests passed、archive 8、historian 1 | 作为第二真实项目基线；4 个小任务 | [t15-agent-longrun-long](../acceptance/t15-agent-longrun-long/README.md) |
| T24 真实阈值采样 | 真实轨迹下 8/2 是否仍合适 | 4 任务：8/2 4/4/weighted 4,054,705，4/2 4/4/5,201,785，2/1 fail/7,314,311，16/4 4/4/4,351,146 | 默认 8/2 保持；单次样本，长期校准继续 | [t24-real-threshold](../acceptance/t24-real-threshold/README.md) |
| T20 候选真实 case | agent-pap R2 节点是否可作为新真实 holdout | 模型 review 完整匹配 1/4、定位 4/6；T1 1/2、T2 0/2；4/4 PROCEED | 未加入主 corpus；先人工确认 expected/上下文 | [t20-r2-candidates](../acceptance/t20-r2-candidates/README.md) |
| T20 auto/model 复核 | auto reviewer 是否有结构问题 | R2 候选 model 6/12、auto 5/12；QFP 主 suite 双方 53/54（同 prompt 路径）；tool suite auto 5/6、model 2/6；修复 reviewer 输出截断预算重试 | 默认 auto 保持；不改主 corpus 标签；T2 test-evidence 仍待确认 | [t20-qfp-recheck](../acceptance/t20-qfp-recheck-2026-12-30/README.md) |

## 实验结果处置

- **已进入代码/默认**：`executor_role` 默认、可选 `protocol_hint`、JSON 协议
  可选支持、g11/g17 golden 修复；T15 runtime planner/reviewer 默认
  `json_object`；agent-pap 3 minor 修复（`c2ecdd2`）。
- **只保留证据、不接生产**：tool calling、报告层 A/B/C、动态槽、代码约束
  对比、T24 阈值 pilot。
- **不修改默认**：文本三区协议、`executor_role`、历史 8/2、tests 只读。
- **待做**：T20 真实语料、更多真实项目/压力窗口上的 T24 校准、
  T19/T20 整体验收；v0.9.3 等真实验证后再考虑。

## 证据原则

1. 所有真实模型实验都不进入离线门禁；
2. 实验失败/单次随机失败必须保留；
3. 不把简单金标上的结论外推到复杂长程；
4. 代码约束只保证边界，语义正确性仍由 verify/gates/review 判定。

## 成本口径

当前设计固定输出/输入单价 `r=50`，比较看
`weighted_tokens = tokens_in + 50*tokens_out`；`cost_ledger.summary()` 和
`t15_costs.py` 已输出该字段。

`r=50` 的来源：默认缓存命中率 ≥95%，峰价×0.6 + 谷价×0.4 加权后算得
`r≈57.97`，取 50 留缓冲。

**对照权重 `r=4`**：仅作为未来换模型/通用工作流设计时的参考口径，**不是
当前实际权重**。`cost_ledger.py` 同时输出 `reference_weighted_tokens`
（`tokens_in + 4*tokens_out`），`weighted_tokens()` 支持显式传
`output_weight`。按 r=4 复算，当前关键决定不变：

- T24：8/2=150,538 vs 16/4=182,816 → 8/2；
- planner/reviewer：text=77,484 vs json_object=72,116 → json_object；
- 结构化动作通道（26 金标）：text=120,527 vs json_schema=134,979 → text。

- T24：8/2=1,044,870，16/4=1,575,880，4/2=1,387,611，
  2/1=2,145,890 → 8/2 最省，默认不变；
- planner/reviewer：text=772,912，json_object=702,776 → json_object 更省，
  T15 runtime planner/short_planner/reviewer（model/auto）默认已切换；
- 结构化动作通道（26 金标补齐 g11/g17 后）：text=1,164,727，
  json_prompt=1,576,798，json_object=1,432,209，json_schema=1,274,859
  → text 仍最省，默认文本信封；
- system 策略：role=415,540，v_lean=607,218，无 system 仅 HINT=350,786；
  无 system 更省，但样本/长程安全边界不足，默认仍 role；
- tool calling：text=404,940，json_object=631,874，json_schema=984,873，
  tool=711,267 → text 仍最省，不接生产。
