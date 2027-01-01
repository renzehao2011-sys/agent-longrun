# T15 / T24 证据汇总（v1.0，2027-01-01）

这是把 v0.9 之后新增的真实模型证据做一页索引；**不是新的验收结论**。v0.9.1
当时离线门禁为 **288 passed**（`./run.sh`）；真实模型使用 `deepseek-flash` /
`v_lean`。

> 2026-12-27～2027-01-01 后续：executor 默认 system 已切换为
> `executor_role`（legacy `v_lean` 保留）；追加 T9/T19/T20/T24 与 T15 完整
> runtime 证据、恢复边界修复；用户 2027-01-01 确认 T15/官方 R2 通过，T20
> 21-case 基线收口。v1.0 tag 当前门禁 **350 passed**；`v0.9.6` tag 为 336；
> `v0.9.5` tag 为 333；`v0.9.3` tag 为 311；`v0.9.2` tag 为 304；`v0.9.1`
> tag 本身仍是 288。

## T15 / 规划 / 审查证据

| 证据 | 结果 | 边界 / 入口 |
|---|---|---|
| T31-d A/B/C 三轮 | 每轮 30/56/6 passed；9/9 O4 PROCEED；测试未修改 | [t31d_smoke](../acceptance/t31d_smoke/README.md) / [t31d_validation](../acceptance/t31d_validation/README.md) |
| T31-a/b 接线后 smoke | A/B/C 30/56/6 passed；定向 clarify / archive / historian | [t31d_wired_smoke](../acceptance/t31d_wired_smoke/README.md) |
| T15-F6 修复 | 真实 C 6 passed、O4 PROCEED；强制预算不足重试链路通过 | [t31-f6-fix](../acceptance/t31-f6-fix/README.md) |
| T31-a4 真实 T9 smoke | questioner → clarify 写 A1 / ASK_QUEUE → planner prepare=ready | [t31-a4-t9-smoke](../acceptance/t31-a4-t9-smoke/README.md) |
| T15-LONG-AC1 | 6 任务；真实 questioner/planner/executor + O4 milestone；6/6 done、6 tests passed；11 calls、14456/5875 tokens；暴露并修 T15-F7/F8 | [t15-long-ac1](../acceptance/t15-long-ac1/README.md) |
| T15-LONG-AC2 | 8 任务、3 批 multi-big-step；真实 short planner 3 次（T5–T6、T7–T8、收敛）；8/8 done；12 calls、12854/1930 tokens | [t15-long-ac2](../acceptance/t15-long-ac2/README.md) |
| T15-LONG-AC3 | 3 任务；受控 ASK_ME reviewer + 真实 executor；人工 accept 不重跑、reject 回滚后重跑、driver 实例重启恢复；4 calls、2304/330；暴露并修 T15-F9 | [t15-long-ac3](../acceptance/t15-long-ac3/README.md) |
| T15-LONG-AC4 | 10 任务；真实 initial planner/short planner/executor；O4 milestone 1 次（T9）PROCEED；14 calls、16800/4403 tokens | [t15-long-ac4](../acceptance/t15-long-ac4/README.md) |
| T15-LONG-AC5 | 4 任务；真实 O4 **every-step** + 4 gates；SIGKILL 后恢复，T1 不重跑；4/4 done、4 次 O4 PROCEED；11 calls、14546/6338 tokens；暴露并修 T15-F10 | [t15-long-ac5](../acceptance/t15-long-ac5/README.md) |

## T24 / T7 上下文证据

| 证据 | 结果 | 边界 / 入口 |
|---|---|---|
| T24-T7-BASE | 8 任务/16 observations；默认 historian 8/2 两次压缩成 2 compartments（12 compacted/4 live）；pressure 全 defer；executor 32 calls / historian 2 calls | [t24-t7-baseline](../acceptance/t24-t7-baseline/README.md) |
| T24-T7-PRESSURE | 显式小窗口 2000/2000；historian-on 压力触发 6 次压缩/6 compartments；no-historian 出现 4 dropped、pending_reclaim=[5,6,7] | [t24-t7-pressure](../acceptance/t24-t7-pressure/README.md) |
| T24-T7-LONG2 | 12 任务；默认 `context_window=None`；archive 23 条（18 compacted/5 live/3 compartments）、historian 3 次；46 calls、72770/19442 tokens | [t24-t7-long2](../acceptance/t24-t7-long2/README.md) |

## 错误集与文档

- error-dataset 当前 **61 条**（`6ccc663`）；ERR-056..061 对应
  T15-F5/F6/F7/F8/F9/F10。此前 55 条已复核并做 23 条修正/加注。
- agent-pap 文档残留清理：commit `2f6f4b1`（README/README.en/
  PARAM_SENSITIVITY/`pap/llm.py`；非本仓代码）。

## 2026-12-27 结构化输出 A/B

4 组（text / json_prompt / json_object / json_schema）× 4 金标（2 短 + 2 长文件）
× 2 repeats = 32 次，**32/32 通过**。`text` 总 tokens 最少；json_prompt /
json_object 输出 token 更大，json_schema 增加输入 token。证据：
[acceptance/structured-output-ab/](../acceptance/structured-output-ab/README.md)。
这只是一次 ceiling-effect pilot，默认仍保持文本信封；扩大样本的后续项已记
TODO。

扩大到全 26 金标×4 组（104 次）和自写 6 任务×4 组（24 次）后，修复 g11/g17
两个 golden/harness bug 后四组全部通过，`text` 总 token 仍最低；详见
[structured-output-ab-all](../acceptance/structured-output-ab-all/README.md) 与
[structured-output-ab-long](../acceptance/structured-output-ab-long/README.md)。
A/B/C 报告层约束的设计见
[OUTPUT_CONSTRAINT_LEVELS_2026-12-27.md](./OUTPUT_CONSTRAINT_LEVELS_2026-12-27.md)，
已完成 pilot，报告层暂不接生产。

System 策略对照（role / v_lean / 无 system 两种）6 金标×2 repeats=48 次，
四组全通过；无 system 仅 `PROTOCOL_HINT` 总 tokens 最低，但样本小，默认
仍保留 `executor_role`。证据：
[acceptance/system-strategy-ab/](../acceptance/system-strategy-ab/README.md)。

报告层 A/B/C/C-epistemic pilot：单 test_status 无法表达混合
passed/not_run，已改 per-test `tests[]`；C_fields/C_epistemic 完整但
C_epistemic 更啰嗦。证据：
[acceptance/report-format-ab/](../acceptance/report-format-ab/README.md)。
第二轮加入 short_failed/long_blocked：32/32 抽取成功、wrong=0、31/32 完整；
C_fields 平衡，C_epistemic 3–10x token。证据：
[acceptance/report-format-ab2/](../acceptance/report-format-ab2/README.md)。
报告交接决策：32 份报告单独驱动下一轮判断，32/32 正确，四组无差异；
证据 [acceptance/report-handoff-ab/](../acceptance/report-handoff-ab/README.md)。
真实代码交接：20/20 成功、pytest 全过、已完成文件未误改；no_report 也全过。
证据 [acceptance/report-handoff-exec/](../acceptance/report-handoff-exec/README.md)。

Tool calling A/B：text/json_object/json_schema/tool（单 `emit_response`）
×6 金标×2 repeats=48/48 通过；tool 组 15/15 使用 `tool_calls`，但输入/输出
token 最高；默认仍文本协议，不接生产。证据：
[acceptance/tool-calling-ab/](../acceptance/tool-calling-ab/README.md)。

动态槽位 pilot：L1→空 system、L2/L3→executor_role，26 金标×3 组×1 repeat；
role/none 均 26/26，dynamic 25/26（g11 随机失败），none token 最低；
动态规则无收益、不接生产。证据：
[acceptance/dynamic-slot-ab/](../acceptance/dynamic-slot-ab/README.md)。

代码约束 pilot：normal_fix 6/6 成功；冲突测试下 code_enforced/prompt_only
均报告 need/fail 且不改测试，no_guard 2/2 改测试变绿（guard_violated）。
证据：[acceptance/code-enforce-ab/](../acceptance/code-enforce-ab/README.md)。

planner/reviewer 结构化输出 pilot：初版 planner 8/8、reviewer 4/4；扩大 24 次
仍全部成功；输出减少、输入略增；按输出/输入单价比 >0.1875 即更省，T15
runtime planner/short_planner/reviewer（model/auto）默认切 json_object；tool
reviewer/QFP 未改。证据：
[acceptance/planner-reviewer-ab/](../acceptance/planner-reviewer-ab/README.md)。

真实项目 T15 基线：agent-pap pre-R2 快照 + R2 参考测试；2/2 任务 done、
14 tests passed、2 次 reviewer PROCEED（3 条 minor）；首次单 gate 配置错误
已修正为按文件 scope 拆 gate。证据：
[acceptance/t15-r2-agent-pap/](../acceptance/t15-r2-agent-pap/README.md)。
扩展真实轨迹：初次 4 任务尝试三次均失败（observe loop / max turns）；
修复后 4 任务完成，再扩为 6 任务完成（6/6 done、54 tests passed、21 calls、
235310/70618 tokens、archive 13、historian 1 次）。失败与修复过程证据：
[acceptance/t15-agent-pap-long/](../acceptance/t15-agent-pap-long/README.md)。
agent-longrun 快照 `d70e62a` 4 任务真实轨迹也完成（4/4 done、39 tests passed、
archive 8、historian 1 次），证据：
[acceptance/t15-agent-longrun-long/](../acceptance/t15-agent-longrun-long/README.md)。

T24 阈值 pilot：12 任务轨迹上 8/2 基线 46 calls/72770/19442，4/2
59 calls/122811/25296，2/1 78 calls/189440/39129，16/4
55 calls/61680/30284；均 12/12 done；默认 8/2 维持，暂不调阈值。证据：
[acceptance/t24-threshold-pilot/](../acceptance/t24-threshold-pilot/README.md)。

T24 真实阈值采样：在 agent-longrun 快照 4 任务真实轨迹上比较
8/2、4/2、2/1、16/4：8/2 4/4 done/weighted 4,054,705；4/2 4/4/5,201,785；
2/1 1/4 后失败（`E_OUTPUT_TRUNCATED`）/7,314,311；16/4 4/4/4,351,146 且
historian 未触发。默认 8/2 保持不动；每阈值仅 1 次、单任务集，仍不是完整
T24 校准。证据：
[acceptance/t24-real-threshold/](../acceptance/t24-real-threshold/README.md)。

T20 候选真实 case：agent-pap R2 两节点，未加入主 corpus；模型 review
完整匹配 1/4、定位 4/6；待人工确认 expected。证据：
[acceptance/t20-r2-candidates/](../acceptance/t20-r2-candidates/README.md)。
2026-12-30 复核：R2 候选 model 6x 完整匹配 6/12、auto 5/12；QFP 主 suite
model/auto 均 53/54（同一 case 波动）；tool suite auto 5/6、model 2/6；
修复 reviewer 截断预算重试（2200→8000→16000）。证据：
[acceptance/t20-qfp-recheck-2026-12-30/](../acceptance/t20-qfp-recheck-2026-12-30/README.md)。

2026-12-31：T20 主 corpus 曾扩到 22-case（R2 T1/T2 + ERR 修复前快照两题）；
随后用户确认 R2 T2 任务契约本身有 `test-evidence`/`scope` 歧义，移出主
corpus，现为 21-case（8 合成 + 13 真实 holdout）。重新独立运行 auto/model
各 3 repeats：完整匹配 auto 62/63、model 61/63，假阳性均 0/36、action 均
63/63。证据：
[acceptance/t20-21case-2026-12-31/](../acceptance/t20-21case-2026-12-31/README.md)。

2027-01-01：用户确认 T20 按基线验收线（假阳性 0、action 100%、完整匹配
≥90%）收口；auto 62/63、model 61/63，剩余失败作为 known variance，不宣称
100%；不再扩题，T15/R2 正式人工验收仍单独待办。

2026-12-31 完整 runtime 真实项目验收（经 O4 审查驱动返工）：agent-longrun
`d70e62a` 4 任务 4/4 done、4/4 O4 PROCEED、41 tests passed（28 calls，
342476/113390 tokens）；agent-pap `eb61947` 6 任务初轮 T4 `ASK_ME`、T5
`BLOCK`、T3 `security major`，返工后 6/6 done、最新 O4 全 PROCEED、54 tests
passed（attempt2 57 calls，583690/305698 tokens）；证据
[acceptance/t15-fullruntime-2026-12-31/](../acceptance/t15-fullruntime-2026-12-31/README.md)。
T15 整体/官方 R2 正式人工验收结论仍需确认。

T24 真实阈值重复：同一 agent-longrun 4 任务冻结集，4 个阈值各 3 次；8/2
3/3 completed（均值 weighted 3,889,098、calls 14.67）；4/2 3/3
（4,300,722/18.67）；16/4 2/3（一次 `E_OUTPUT_TRUNCATED`，3,799,401/11.33）；
2/1 2/3（6,852,560/24.00）；默认 8/2 保持。另 agent-pap 6 任务（eb61947）
8/2 vs 4/2 各 1 次均 6/6，8/2 weighted 3,906,796/22 calls，4/2
6,262,086/27 calls。证据：
[acceptance/t24-real-repeats-2026-12-31/](../acceptance/t24-real-repeats-2026-12-31/README.md)、
[acceptance/t24-agent-pap-threshold-2026-12-31/](../acceptance/t24-agent-pap-threshold-2026-12-31/README.md)。

2027-01-01 T24 agent-pap 6 任务补 8/2 vs 4/2 重复：各补第 2 次真实
deepseek-flash 采样，两组均 6/6 done、pytest 0、errors=0；8/2 两次 22/18
calls、weighted 3,906,796/2,704,396（均值 3,305,596），4/2 两次 27/22
calls、weighted 6,262,086/3,274,773（均值 4,768,429.5）；8/2 两次都更低
成本，默认 8/2 保持不变。证据：
[acceptance/t24-agent-pap-threshold-repeat-2027-01-01/](../acceptance/t24-agent-pap-threshold-repeat-2027-01-01/README.md)。

2027-01-01 T24 新阈值探索（8/4、16/4、32/4 vs 8/2）：
- agent-pap 6 任务：8/4 6/6、weighted 3,690,005；16/4 6/6、2,709,349；
  32/4 6/6、4,258,853；8/2 既有 2 次均值 3,305,596。16/4、32/4 在该快照
  未达到 min_entries=16，均 0 compaction/0 historian；8/4 触发 2 次 compaction。
- agent-longrun 4 任务：8/4 4/4、2,467,111（1 compaction）；32/4 4/4、
  3,809,648（0 compaction）；既有 8/2 3/3 均值 3,889,098，16/4 既有 2/3
  （一次截断失败）。16/4、32/4 在该快照也未触发压缩。
- 新阈值每项目 n=1，结果不足以改默认 historian 8/2；仍需新真实项目/压力窗口
  与更多重复。证据：
  [acceptance/t24-agent-pap-thresholds-2027-01-01/](../acceptance/t24-agent-pap-thresholds-2027-01-01/README.md)、
  [acceptance/t24-real-thresholds-2027-01-01/](../acceptance/t24-real-thresholds-2027-01-01/README.md)。

2027-01-01 T24 新独立任务集（agent-longrun `d70e62a`）：从快照后真实修复中抽
6 个新任务（runner+executor、goal_drift、reviewer_adapter、
tool_reviewer_adapter、checkpoint_review、t15_driver），冻结 118 个测试，真实
deepseek-flash、max_turns=16。8/2 基线 6/6、118 tests passed、archive 24
（3 compactions/3 historian）、weighted 9,940,512；8/4 4/6 后 T5
`E_EMPTY_DELTA`、16/4 4/6 后 T5 `E_EMPTY_DELTA`、32/4 5/6 后 T6
`E_OBSERVE_LOOP`。每阈值仅 n=1，失败点可能混入模型波动；默认 8/2 仍不改。
前置任务集构造和网络失败现场保留。证据：
[acceptance/t24-real-newtasks-2027-01-01/](../acceptance/t24-real-newtasks-2027-01-01/README.md)。
V11-T24-REAL2 按“新独立任务集 + 压力/长轨迹 + 阈值对照”标记完成。

2026-12-31 T19 目标偏离三档验收：真实 T15Driver/PlanStore/GoalDriftMonitor
下 WARN 继续、连续 3 步未映射 REVISE 阻断并恢复、两次审批 done_when 变更
HUMAN 停机并 reproject 均通过；指定的两条真实 full runtime 轨迹
`agent-longrun-four`、`agent-pap-six` 均为 0 drift 事件。
证据：
[acceptance/t19-goal-drift-2026-12-31/](../acceptance/t19-goal-drift-2026-12-31/README.md)。

2027-01-01 T19 真实 runtime 触发链：agent-longrun 4 任务，真实
questioner/planner/executor + 真实 O3 gates（reviewer 关闭）。人工 plan
写盘/审批构造 WARN→REVISE→HUMAN→reproject→恢复，4/4 done、41 tests passed、
19 calls、tokens 274406/111886、weighted 5,868,706、errors=0；构造事件为
3 `drift.warn`、1 `drift.revise_required`、1 `drift.revise`、1
`drift.human_required`、1 `drift.reproject`。自然 fullruntime 中
`agent-longrun-four` 与 `agent-pap-six` 各 0 个 drift 事件，
`agent-pap-six-final` 有 1 个真实 `drift.warn`（人工编辑 now 为空，人工设回
now=T3 后恢复，不是误报）；自然 REVISE/HUMAN 为 0，样本很小。完整链是构造
触发 + 真实模型执行，不是自然三档随机触发。证据：
[acceptance/t19-natural-2027-01-01/](../acceptance/t19-natural-2027-01-01/README.md)。

T15 恢复边界修复：唯一 active 任务但 `now` 为空时，T15Driver/T19 自动接续；
source history 只保留实际改动路径，避免后续无关改动造成的 rollback 假冲突。
回归测试 4 条。

2026-12-31 T9 真实多轮：单轮 questioner→clarify→planner→executor 完成；
执行期 short planner gap 触发第二轮真实 questioner，A1/A2 均保留、T1/T2 分别
引用，真实 executor 完成 reset 与 snapshot。证据：
[acceptance/t9-multiturn-2026-12-31/](../acceptance/t9-multiturn-2026-12-31/README.md)。

2027-01-01 T9 真实项目自然两轮：agent-longrun `d70e62a` 的 `goal_drift.py`
任务；真实 questioner/planner/executor（reviewer 关闭），不设
`max_questions`、不使用受控 short planner gap；任务文本要求每轮先问一个。
真实 planner 第 1 轮返回 gap（无 active 的 A2 待回答），第 2 轮 questioner
再次提问；A1 为 ASSUME、A2 为 user，均保留；T1 refs A1/A2，executor 完成，
`test_goal_drift.py` 19 passed；额外检查多 active 返回 T2、无 active 回退
T1。6 calls、tokens 20774/5364、weighted 288,974、errors=0。证据：
[acceptance/t9-natural-2027-01-01/](../acceptance/t9-natural-2027-01-01/README.md)。

2027-01-01 V11-RUN-TOOL 真实 `--real` 端到端验证：新工具从 agent-longrun
`d70e62a` 快照重建工作区并调用真实 T15 runtime（reviewer 关闭），4/4 done、
20 calls、tokens 275659/81677、weighted 4,359,509、errors=0；同时生成
`run.receipt.json`（completed、trace_id `run-1798815970459989634`、4 个变更
文件）和摘要 JSON。证据：
[acceptance/v11-run-tool-real-2027-01-01/](../acceptance/v11-run-tool-real-2027-01-01/README.md)。

2027-01-01 T15-R6/R7 受控接线（不调用模型）：O4 只触发 marked_done / milestone；
DecisionGate 在配置 progress 验收时传入 milestone_done / budget_exhausted，
不重复打包同一批 open decisions、不消费 pending_not_due。证据：
[acceptance/v11-t15-r6-r7-2027-01-01/](../acceptance/v11-t15-r6-r7-2027-01-01/README.md)。

2027-01-01 T20 21-case independent reviewer（opt-in，deepseek-flash，3 repeats）：
完整匹配 61/63、假阳性 0/36、action 63/63、112 calls、tokens 446252/148997、
errors=0；剩余失败为 real_c_mod3_before_test 漏 test-evidence 2/3。首次运行
因输出截断 fail-closed，修复 tool reviewer 的 finish_reason=length 预算重试后
重跑。证据：[acceptance/t20-21case-indep-2027-01-01/](../acceptance/t20-21case-indep-2027-01-01/README.md)。
真实项目复核（agent-longrun T4/agent-pap T6）：auto 均 PROCEED，independent
首次均在默认 6 轮内 fail-closed；修复工具轮次用尽后的无工具最终报告机会后
重跑，auto 与 independent 均 PROCEED、0 findings（工作区未改）；证据：
[acceptance/v11-o4-indep-recheck-2027-01-01/](../acceptance/v11-o4-indep-recheck-2027-01-01/README.md)。

2027-01-01 V11-T20-INDEP 收口：不新增 holdout（没有新的独立来源/人工确认
标签，R2 T2 保持移出），形成 auto/model/independent 的 21-case 多轮波动
报告；expected 与主 corpus 未改，默认 reviewer 仍 `auto`。详见
[docs/T20_CHECKPOINT_QFP.md](./T20_CHECKPOINT_QFP.md)。

## 仍未覆盖 / 不要误读

- **不宣称** T19/T20 超过既有验收口径的整体通过、T15 整体长程验收、T24 阈值校准完成；
  T24 现有真实 4 任务单次采样仅支持“默认 8/2 保持不动”；
  T15-F1/F2/F3、T31-b3、T31-c10 仍后置。
- AC2 的初始计划由脚本固定；AC3 reviewer 是受控 stub、gates 关闭、重启是
  driver 实例模拟；AC5 SIGKILL 点固定（T1 执行后、真实 O4 前），不是随机
  崩溃；T24-LONG2 计划固定、reviewer/gate 关闭且未采集 per-step pressure。
- 这些轨迹都是自造小仓库，不能替代真实项目上的阈值校准；后续若继续补长
  轨迹，应换真实项目快照。

## 复算入口

```bash
cd /root/workspace/pap-longrun
./run.sh                       # 399 passed
cd /root/workspace/error-dataset
./run.sh                       # 68 entries, index synced
```
