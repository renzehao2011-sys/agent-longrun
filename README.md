# agent-longrun

**长程自规划、自执行、检查点自审查的 Agent 工程实验项目。**

**v1.0（2027-01-01，tag `v1.0`）** ｜ 当前 main 离线门禁 **350 passed**

**v1.0 发布**：在 v0.9.6 基础上完成 T15/官方 R2 完整 runtime 真实项目验收
（2027-01-01 用户确认通过）、T9 真实多轮、T19 三档、T20 21-case 基线收口与
T24 真实阈值重复采样。默认仍为 executor_role/text、reviewer auto、historian
8/2；已知边界见“边界与未宣称”。

v0.9.6 修复 T20 reviewer 输出截断重试（`finish_reason=length` 时提高预算），
并完成 auto/model 的 T20 R2 候选与 QFP 主/tool suite 复核；记录 R2 候选
标签口径与后续待选候选，主 corpus 暂不动。

v0.9.6 之后 main 把 T15-F11–F17 并入 error-dataset ERR-062–068（61→68 条，
合并 commit `6b84ce2`，经独立审查 + 人工审批；lint 68 entries / index synced）。

T20 主 corpus 加入 R2 T1 与 2 个 ERR 修复前快照 finding 题；R2 T2 因任务
契约存在 `test-evidence`/`scope` 歧义，2026-12-31 按用户要求移出，当前为
21-case（8 合成 + 13 真实 holdout）。重新独立运行 auto/model 各 3 repeats：
完整匹配 auto 62/63、model 61/63，假阳性均 0/36、action 均 63/63；证据
`acceptance/t20-21case-2026-12-31/`（旧 22-case 记录保留在
`acceptance/t20-expansion-2026-12-31/`）。 T20 已按确认的基线线（假阳性 0、action 100%、完整匹配 ≥90%）
收口：auto 62/63、model 61/63；known variance 保留，不宣称 100%。

2026-12-31 完成 T15 完整 runtime 真实项目验收（经 O4 审查返工）：
agent-longrun `d70e62a` 4 任务 4/4 done、4/4 O4 PROCEED、41 tests passed；
agent-pap `eb61947` 6 任务经 T4/T5/T3 审查驱动返工后 6/6 done、最新 O4
全 PROCEED、54 tests passed；证据 `acceptance/t15-fullruntime-2026-12-31/`。
T15/官方 R2 已于 2027-01-01 由用户确认通过。T24 真实 4 任务阈值集
2026-12-31 补到 4 个阈值各 3 次：8/2 3/3 完成、均值 weighted 3.89M/calls
14.67；4/2 3/3、4.30M/18.67；16/4 2/3、3.80M/11.33（一次
`E_OUTPUT_TRUNCATED`）；2/1 2/3、6.85M/24.00；默认 8/2 保持。另在
agent-pap 6 任务集对照 8/2 与 4/2（均 6/6；8/2 3.91M/22 calls，4/2
6.26M/27 calls）。证据：`acceptance/t24-real-repeats-2026-12-31/`、
`acceptance/t24-agent-pap-threshold-2026-12-31/`。

2026-12-31 T19 目标偏离三档驱动验收：真实 `T15Driver`/`PlanStore`/
`GoalDriftMonitor` 下 WARN 继续、连续 3 步未映射 REVISE 阻断并恢复、
REVISE 后两次审批变更 HUMAN 停机并重新立项均已通过；真实 full runtime
两条轨迹 0 drift 误报。证据 `acceptance/t19-goal-drift-2026-12-31/`。 2026-12-31 另修复 T15 恢复边界：唯一 active 任务缺 `now` 时自动接续；
source history 只记录改动文件，避免 rollback 假冲突。 2026-12-31 T9 真实多轮验收通过：单轮 questioner→clarify→planner→
executor 达到 ready/completed；执行期 short planner 再次提出 gap 触发
第二轮真实 questioner，A1/A2 均保留且 T1/T2 分别引用，真实 executor 完成
reset 与 snapshot。证据 `acceptance/t9-multiturn-2026-12-31/`。

v0.9.5 修复 T15 真实长任务稳定性（截断重试、方法/常量编辑、协议解析容错、
观察提示、`max_turns=12` 等），并补齐 agent-pap 6 任务、agent-longrun 快照
4 任务两条真实长轨迹与 T24 真实阈值采样；v0.9 / v0.9.1 / v0.9.2 / v0.9.3
tag 保持不动。详见 [CHANGELOG](./CHANGELOG.md) 与
[实验决策索引](./docs/EXPERIMENT_DECISIONS_2026-12-29.md)。

v0.9.3 在 v0.9.2 基础上补充真实项目 T15 R2 基线（agent-pap pre-R2 R2 工具剪枝；
14 tests passed，3 条 minor 已应用到 agent-pap `c2ecdd2`）、T24 historian 阈值
pilot、T20 候选真实 case、成本加权设计（实际 r=50，对照 r=4）与实验决策索引；
按输出 token 权重把 T15 runtime 的 planner/short_planner/reviewer（model/auto）
默认切到 `json_object`。v0.9 / v0.9.1 / v0.9.2 tag 保持不动。详见
[CHANGELOG](./CHANGELOG.md)、[实验决策索引](./docs/EXPERIMENT_DECISIONS_2026-12-29.md) 与
[证据汇总](./docs/EVIDENCE_SUMMARY_2026-12-27.md)。

agent-longrun 关注的是一个比“单次问答写对代码”更难的问题：模型能否围绕一个较长目标，持续维护计划、执行修改、跑测试、接受独立审查，并在失败时继续或返工。

默认执行路径已经切到本仓自有 `core/`：三区协议、LLM/成本封装、workspace executor、多轮 runner/verify、pre/post 源码快照；planner/reviewer 默认使用 `core.llm`，不再依赖 `vendor/agent-pap` 或旧 backend。

这版还接入了需求澄清（T9）、上下文归档与压缩（T7）、滑动窗口规划（T15）和检查点审查（O4），并用真实模型跑了 A/B/C 三轮、接线后 smoke、T15-F6 与 T9 smoke；证据固定在 `acceptance/`。

v1.0 是当前发布版本，但仍不是通用的一键 Agent；已知边界见下文。

## 核心闭环

```text
目标 / 原始任务
  → 需求澄清（T9）：questioner → clarify → REQUIREMENTS.md
  → 初始规划 + 滑动窗口规划（T15）：计划、DAG、预算、验收判据
  → 执行（core/executor）：限域修改、pre/post 源码快照、多轮 runner/verify
  → 门禁（O3）/ pytest：任务 verify 与范围检查
  → 检查点审查（O4）：独立只读审查、返工 / 人工审核
  → 继续 / 完成 / 人工处理
```

T7 上下文栈（ContextArchive / pressure / historian）贯穿执行阶段：观察归档、按压力回收、旧条目压缩、archive 跨 step 持久化。

## v1.0 与历史版本包含

- **v1.0 验收与收口**：T15/官方 R2 完整 runtime 两条真实项目验收通过（用户 2027-01-01 确认）；T20 21-case 基线收口（auto 62/63、model 61/63，假阳性 0/36、action 63/63）；T9 真实多轮、T19 WARN/REVISE/HUMAN、T24 四阈值重复与 agent-pap 6 任务对照；T15 active/now 恢复与 source history 假冲突修复。
- **v0.9.6 T20 reviewer**：`review_from_prompt` 在 `finish_reason=length` 时按 2200→8000→16000 提高预算重试；auto 在主 QFP 18 case 与 model 同 prompt 路径，tool suite 预取提升；R2 候选复核结果保留为证据。
- **v0.9.5 长任务稳定性**：截断响应不执行并按预算重试、类内缩进方法/`Class.method`/模块常量替换、协议解析容错、观察提示与 `no_replace`、密钥按 token 边界匹配、`http.client.HTTPException` 传输重试、单任务 `max_turns=12`。
- **自有执行核心**：`core/` 三区协议、`executor_role` 角色 system（legacy `v_lean` 686B 保留）、LLM/成本封装、workspace executor、多轮 runner/verify、pre/post 快照；planner/reviewer 默认走 `core.llm`。
- **T9 执行期接线**：`requirement_refs` / `need:` 执行前置检查，缺回答先澄清；short planner gaps 走 `questioner → clarify → 重试`；缺锚点或无法回答时不执行。
- **T7 执行期接线**：观察写入 ContextArchive、压力预约/回收、`context_policy` retention、historian 自动压缩（失败 fail-closed）；historian 调用单独记入成本账本。
- **稳定计划约束**：planner 的 `budget.rounds` 必须覆盖待执行任务数，预算不足报错并带错误反馈重试；不静默放宽 driver 预算。
- **O4 审查正本保留**：`checkpoint_review.py`、`reviewer_adapter.py`、`review_queue.py`、`t15_review.py`、`t15_human.py`、`review_qfp.py` 仍在默认链路。
- **夹具与证据自持**：`golden/`、`acceptance/runs/reproduce_initial.py` 与真实模型验证证据都在本仓，不依赖外部快照。

## 验证与证据

真实模型验证使用 `deepseek-flash` / `executor_role`（legacy `v_lean` 对照保留），同题 smoke 不等同 T15 整体长程验收。

| 验证 | 结果 | 证据 |
|---|---|---|
| T15 完整 runtime 双项目 | agent-longrun 4/4 done、4/4 O4 PROCEED、41 tests passed；agent-pap 经 T4/T5/T3 返工后 6/6 done、最新 O4 全 PROCEED、54 tests passed；用户 2027-01-01 确认 T15/R2 通过 | [t15-fullruntime](./acceptance/t15-fullruntime-2026-12-31/README.md) |
| T20 21-case 基线 | auto 62/63、model 61/63 完整匹配；假阳性 0/36、action 63/63；已按 ≥90% 线收口（known variance） | [t20-21case](./acceptance/t20-21case-2026-12-31/README.md) |
| T9 多轮澄清 | 单轮真实 planner/executor 完成；执行期 short planner gap 触发第二轮真实 questioner，A1/A2 保留并分别引用 | [t9-multiturn](./acceptance/t9-multiturn-2026-12-31/README.md) |
| T19 三档 | WARN 继续、3 步 unmapped REVISE 阻断并恢复、两次审批变更 HUMAN 停机并 reproject；真实 full runtime 0 drift 误报 | [t19-goal-drift](./acceptance/t19-goal-drift-2026-12-31/README.md) |
| T24 阈值重复 | agent-longrun 4 任务四阈值各 3 次（8/2 3/3 最稳，4/2 3/3，16/4 与 2/1 各 2/3）；agent-pap 6 任务 8/2 vs 4/2 均 6/6、8/2 成本更低；默认 8/2 | [t24-real-repeats](./acceptance/t24-real-repeats-2026-12-31/README.md) |
| A/B/C 同题三轮 | 每轮 A 30 / B 56 / C 6 passed；3 轮共 9/9 O4 PROCEED；测试文件未修改 | [t31d_smoke](./acceptance/t31d_smoke/README.md) / [t31d_validation](./acceptance/t31d_validation/README.md) |
| T31-a/b 接线后 smoke | A/B/C 30/56/6 passed；定向验证执行期 clarify、T7 archive 持久化与 historian 成本 | [t31d_wired_smoke](./acceptance/t31d_wired_smoke/README.md) |
| T15-F6 修复 | 真实 C 6 passed、O4 PROCEED；强制预算不足重试链路 2 次真实调用通过 | [t31-f6-fix](./acceptance/t31-f6-fix/README.md) |
| T31-a4 真实 T9 smoke | questioner → clarify 写 A1 / ASK_QUEUE → planner prepare=ready | [t31-a4-t9-smoke](./acceptance/t31-a4-t9-smoke/README.md) |
| T24-T7 基线 | 8 步真实轨迹：16 条 observation；默认 historian 2 次压缩成 2 个 compartment；pressure 全 defer | [t24-t7-baseline](./acceptance/t24-t7-baseline/README.md) |
| T24-T7 pressure probe | 小窗口 2000：pressure defer/execute/force；historian-on 6 次压缩；no-historian 4 条 dropped、pending_reclaim | [t24-t7-pressure](./acceptance/t24-t7-pressure/README.md) |
| T15-LONG-AC1 | 新 6 任务跨文件长任务：6/6 done、6 tests passed、O4 PROCEED；11 calls、14456/5875 tokens | [t15-long-ac1](./acceptance/t15-long-ac1/README.md) |
| T15-LONG-AC2 | 8 任务多 big-step：short planner 生成 T5–T6、T7–T8 两批后收敛；8/8 done，12 calls、12854/1930 tokens | [t15-long-ac2](./acceptance/t15-long-ac2/README.md) |
| T15-LONG-AC3 | 人工审查/回滚/重启：T1 人工 accept 不重跑、T2 reject 回滚后重跑、T3 新 driver 续跑；发现并修复 T15-F9 reviewer 泄漏 | [t15-long-ac3](./acceptance/t15-long-ac3/README.md) |
| T15-LONG-AC4 | 真实 planner 的 10 任务长轨迹：10/10 done、O4 milestone 1 次 PROCEED；14 calls、16800/4403 tokens | [t15-long-ac4](./acceptance/t15-long-ac4/README.md) |
| T15-LONG-AC5 | 真实 O4 every-step + gates + SIGKILL 恢复：T1 不重跑、4/4 真实 O4 PROCEED；发现并修复 T15-F10 门禁层错误 | [t15-long-ac5](./acceptance/t15-long-ac5/README.md) |
| 结构化输出 A/B | text / json_prompt / json_object / json_schema ×4 金标×2 repeats：32/32 通过；text 总 token 最少 | [structured-output-ab](./acceptance/structured-output-ab/README.md) |
| 结构化输出扩展 | 全 26 金标×4 组 + 自写 6 任务×4 组；修复 g11/g17 两个 golden/harness bug 后全通过；text 总 token 最低 | [structured-output-ab-all](./acceptance/structured-output-ab-all/README.md) / [long](./acceptance/structured-output-ab-long/README.md) |
| system 策略对照 | role / v_lean / 无 system（role 放 user hint / 仅 HINT）×6 金标×2 repeats=48 次全通过；无 system 仅 HINT 成本最低，默认仍保留 executor_role | [system-strategy-ab](./acceptance/system-strategy-ab/README.md) |
| tool calling A/B | text/json_object/json_schema/tool（单 `emit_response`）×6 金标×2 repeats=48/48 通过；tool 15/15 使用 tool_calls，但 token 最高；默认仍文本协议 | [tool-calling-ab](./acceptance/tool-calling-ab/README.md) |
| 动态槽位 pilot | L1→空 system、L2/L3→executor_role：dynamic 25/26，role/none 均 26/26；none token 最低；动态规则无收益 | [dynamic-slot-ab](./acceptance/dynamic-slot-ab/README.md) |
| 代码约束 pilot | 冲突测试场景：code_enforced/prompt_only 均不改测试并报告 need/fail；no_guard 2/2 改测试变绿 | [code-enforce-ab](./acceptance/code-enforce-ab/README.md) |
| planner/reviewer 结构化输出 | 扩大 24 次全成功；输出减少/输入略增；输出单价高时 json_object 更省，T15 runtime planner/reviewer 默认已切 json_object | [planner-reviewer-ab](./acceptance/planner-reviewer-ab/README.md) |
| 真实项目 T15 R2 基线 | agent-pap pre-R2 快照上的 R2 工具剪枝任务：2/2 任务 done、14 参考测试通过、9 calls/36650/26372；reviewer 2 次 PROCEED（3 minor） | [t15-r2-agent-pap](./acceptance/t15-r2-agent-pap/README.md) |
| 真实项目扩展长轨迹（修复后） | agent-pap pre-R2 6 任务：6/6 done、54 参考测试通过、21 calls、235310/70618 tokens；archive 13（8 compacted/5 live/1 compartment）、historian 1 次；修复前 3 次失败尝试保留在同目录 | [t15-agent-pap-long](./acceptance/t15-agent-pap-long/README.md) |
| agent-longrun 快照长轨迹 | agent-longrun `d70e62a` 4 任务：4/4 done、39 tests passed；archive 8（6 compacted/2 live/1 compartment）、historian 1 次；真实阈值采样同任务集 | [t15-agent-longrun-long](./acceptance/t15-agent-longrun-long/README.md) / [T24 real threshold](./acceptance/t24-real-threshold/README.md) |
| T24 阈值 pilot | 12 任务长轨迹：8/2 46 calls/72770/19442，4/2 59 calls/122811/25296，2/1 78 calls/189440/39129，16/4 55 calls/61680/30284；均 12/12 done | [t24-threshold-pilot](./acceptance/t24-threshold-pilot/README.md) |
| T24 真实阈值采样 | 4 任务真实轨迹：8/2 4/4 done/weighted 4,054,705；4/2 4/4/5,201,785；2/1 fail E_OUTPUT_TRUNCATED/7,314,311；16/4 4/4/4,351,146；默认 8/2 保持不动 | [t24-real-threshold](./acceptance/t24-real-threshold/README.md) |
| T20 候选真实 case | agent-pap R2 两节点：pilot 完整匹配 1/4；2026-12-30 复核 model 6/12、auto 5/12；暂未加入主 corpus | [t20-r2-candidates](./acceptance/t20-r2-candidates/README.md) |
| T20 auto/model 复核 | QFP 主 suite 双方 53/54；tool suite auto 5/6、model 2/6；修复 reviewer 截断预算重试 | [t20-qfp-recheck](./acceptance/t20-qfp-recheck-2026-12-30/README.md) |
| 报告层 A/B/C | 短成功 + 长 partial/not_run ×A/B/C/C-epistemic ×2 repeats；单 test_status 改为 per-test tests[]；C_fields/C_epistemic 4/4 完整，C_epistemic 更啰嗦 | [report-format-ab](./acceptance/report-format-ab/README.md) |
| 报告层第二轮 | 新增 short_failed、long_blocked；32/32 抽取成功、wrong=0；31/32 完整；C_fields 平衡，C_epistemic 仍很啰嗦 | [report-format-ab2](./acceptance/report-format-ab2/README.md) |
| 报告交接决策 | 32 份报告单独驱动下一轮判断：32/32 正确；四组无差异，C_epistemic 的 kind/evidence 主要利审计 | [report-handoff-ab](./acceptance/report-handoff-ab/README.md) |
| 报告交接代码 | 20/20 真实代码任务成功、pytest 全过、已完成文件未误改；no_report 也全过，简单任务无区分度 | [report-handoff-exec](./acceptance/report-handoff-exec/README.md) |
| T24-T7-LONG2 | 12 任务默认窗口：archive 23 条（18 compacted/5 live/3 compartments），historian 3 次；46 calls、72770/19442 tokens | [t24-t7-long2](./acceptance/t24-t7-long2/README.md) |
| 离线门禁 | **350 passed** | `./run.sh` |

另外，`golden/run.py` 的 g01×3 真实模型运行通过（p1/P3=1.00），证据在 [`acceptance/t31d_validation/golden-g01/`](./acceptance/t31d_validation/golden-g01/)。配套 [`error-dataset`](https://github.com/renzehao2011-sys/error-dataset) 现有 61 条记录：2026-12-26 复核 55 条（23 条修正/加注，提交 `fa6a189`），2026-12-27 经独立审查 + 人工审批并入 T15-F5～F8 候选 ERR-056～059（提交 `c16481d`）、T15-F9 为 ERR-060（提交 `78f4387`）、T15-F10 为 ERR-061（提交 `6ccc663`）。

错误集候选合并材料（T15-F5～F8，已审查并合并）见 [`acceptance/error-candidates-review-2026-12-27/`](./acceptance/error-candidates-review-2026-12-27/README.md)。

T15-F9（human accept 后 reviewer 泄漏）的审阅/合并记录见 [`acceptance/error-candidates-review-2026-12-27-t15-f9/`](./acceptance/error-candidates-review-2026-12-27-t15-f9/README.md)，已并入 error-dataset ERR-060。

T15-F10（every-step 审查误用 milestone 门禁）的审阅/合并记录见 [`acceptance/error-candidates-review-2026-12-27-t15-f10/`](./acceptance/error-candidates-review-2026-12-27-t15-f10/README.md)，已并入 error-dataset ERR-061。

## 快速开始

```bash
python3 -m pip install -r requirements.txt
./run.sh                    # 离线测试；不调用真实模型
```

真实模型复跑（可选，需要 API 环境变量）：

```bash
# 只重建 A/B/C 初始工作区并打印命令，不调用模型
python3 tools/rerun_real.py --dry-run

# 真实调用；环境文件里提供 AGENT_LONGRUN_BASE_URL / AGENT_LONGRUN_API_KEY
# （兼容旧名 PAP_BASE_URL / PAP_API_KEY）等配置
python3 tools/rerun_real.py --tasks a b c --env-file /path/to/pap.env
```

单任务入口与参数见 `python3 t15_cli.py --help`。真实模型结果默认不进入离线门禁。

## 仓库结构

| 路径 | 作用 |
|---|---|
| `core/` | 自有执行核心：协议、系统、LLM/成本、worker、runner、executor、context_bridge |
| `workflow/` | T9 需求澄清（questioner/clarify/requirements）与 T7 上下文栈（context/pressure/historian 等） |
| `t15_driver.py` / `t15_runtime.py` / `t15_cli.py` | T15 编排、runtime 装配与真实 CLI |
| `planner_adapter.py` / `planning_loop.py` / `plan_state.py` | 规划、澄清循环与计划状态/DAG |
| `checkpoint_review.py` 等 | O4 检查点审查正本、队列与人工入口 |
| `gate_adapter.py` / `goal_drift.py` / `decision_*` | 门禁适配、目标偏离与决策管理 |
| `acceptance/` / `golden/` / `tests/` / `tools/` | 验证证据、金标、离线测试与工具 |
| `docs/` | 设计、契约、协议、待办与历史审计 |

## 设计原则

1. **自有核心**：默认运行时只依赖本仓 `core/`、`workflow/` 与本地数据；不 import `pap`/`agent_pap`。
2. **O4 审查不替换**：检查点审查正本、独立只读审查、review queue 与人工入口保留。
3. **错误集不自动写正本**：运行时只写 candidate，合并需独立审查 + 人工审查。
4. **只做规划递归**：滑动窗口式规划；执行与审查本身不递归。
5. **证据可复核**：真实模型结果固定到仓库；同时明确哪些结论尚未验证。

## 边界与未宣称

- v1.0 已发布，但仍**不是通用的一键 Agent**。
- **已确认**：T15/官方 R2 完整 runtime 两条真实项目（用户 2027-01-01 确认）、T20 21-case 基线（known variance）、T9 真实多轮、T19 三档、T24 默认 8/2 真实阈值证据。
- **仍未宣称**：T15 其他后置项（T15-R6/R7、T22/T10/T26 等）；O4 真实工具型子 agent/独立进程；T24 更多真实项目/压力窗口长期校准；T20 100% 无波动。
- T9 目前是自造小仓库的两轮真实验收，不等于真实项目长轨迹自然触发；historian 默认 8/2 有真实重复样本但仍需长期监控。
- D13/TTL 已决定不恢复旧固定步数 TTL；answer claim 按证据哈希/显式失效（见 [`docs/TTL_D13_DECISION.md`](./docs/TTL_D13_DECISION.md)）。
- T15-F1/F2/F3 仍 deferred；`docs/T15_ACCEPTANCE.md` 的旧 backend 3 条真实长任务只作历史证据，新核心验收以 2026-12-31 完整 runtime 为准。
- 不改 accepted A/B/C 夹具任务数据；legacy `v_lean` 686B 字节保留；executor 默认 system 于 2026-12-27 经用户批准改为 `executor_role`。

## 相关仓库

| 仓库 | 作用 |
|---|---|
| [agent-longrun](https://github.com/renzehao2011-sys/agent-longrun) | 本仓：自有执行核心 + 长程工作流编排 |
| [agent-pap](https://github.com/renzehao2011-sys/agent-pap) | 历史协议核心/优化研究；已冻结为外部参考，不是本仓运行时依赖 |
| [error-dataset](https://github.com/renzehao2011-sys/error-dataset) | 错误档案原文；合并需独立审查 + 人工审查 |

## 文档入口

- [CHANGELOG.md](./CHANGELOG.md) — v0.9 / v0.9.1 / v0.9.2 / v0.9.3 / v0.9.5 / v0.9.6 / v1.0 发行说明
- [docs/EXPERIMENT_DECISIONS_2026-12-29.md](./docs/EXPERIMENT_DECISIONS_2026-12-29.md) — 实验结论、默认行为与证据索引
- [docs/EVIDENCE_SUMMARY_2026-12-27.md](./docs/EVIDENCE_SUMMARY_2026-12-27.md) — T15/T24 证据汇总
- [docs/EXECUTOR_SYSTEM_2026-12-27.md](./docs/EXECUTOR_SYSTEM_2026-12-27.md) — executor_role / v_lean 方案与 A/B
- [docs/OUTPUT_CONSTRAINT_LEVELS_2026-12-27.md](./docs/OUTPUT_CONSTRAINT_LEVELS_2026-12-27.md) — 报告层 A/B/C/C-epistemic 设计与 pilot（暂不接生产）
- [docs/TODO.md](./docs/TODO.md) — 执行清单与交接记录
- [docs/DESIGN.md](./docs/DESIGN.md) — 工作流设计
- [docs/T31D_CORE.md](./docs/T31D_CORE.md) — 自有核心设计
- [docs/CONTRACT.md](./docs/CONTRACT.md) — 当前接口契约
- [docs/CHECKPOINT_REVIEW_PROTOCOL.md](./docs/CHECKPOINT_REVIEW_PROTOCOL.md) — O4 审查协议
- [docs/TTL_D13_DECISION.md](./docs/TTL_D13_DECISION.md) — D13/TTL 决策
