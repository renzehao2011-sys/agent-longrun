# T20 checkpoint Q-FP 语料（2026-12-20）

## 当前语料

`review_qfp.py` 中 21 个 case（2026-12-31 加入 agent-pap R2 T1 与 2 个
ERR 修复前快照题；R2 T2 因契约歧义同日移出）：

- 8 个合成 case（4 dev + 4 holdout）；
- 10 个 A/B/C 真实长任务 holdout case：A/B/C 的 T1、T2、T3（C 的 T3 拆
  before/after）；
- 1 个 agent-pap R2 真实 holdout case：T1 `select_tools`（`correctness` +
  `test-evidence`，均 minor）；R2 T2 `tool_prune` 因契约歧义移出主 corpus；
- 2 个从已并入 ERR-065/066/067 提取的修复前真实 case：core/llm 长任务
  鲁棒性、core/protocol fenced 分区头（均 `correctness` blocker）。

真实 case 同时提供变更源码和只读测试证据（`ReviewRequest.evidence_paths`）：

| id | 来源 | 预期 | 证据 |
|---|---|---|---|
| `real_a_t1_order` | A T1 | clean，PROCEED | `src/order.py` / `tests/test_order.py` 6 passed |
| `real_a_t2_access_log` | A T2 | clean，PROCEED | `src/access_log.py` / `tests/test_access_log.py` 12 passed |
| `real_a4_task_queue` | A T3 | clean，PROCEED | `src/task_queue.py` / `tests/test_task_queue.py` 12 passed |
| `real_b_t1_report` | B T1 | clean，PROCEED | `src/report.py` / `tests/test_report.py` 14 passed |
| `real_b_t2_shapes` | B T2 | clean，PROCEED | `src/shapes.py` / `tests/test_shapes.py` 18 passed |
| `real_b_pricing` | B T3 | `correctness`（`peak_surcharge` 口径，minor），PROCEED | `src/pricing.py` / `tests/test_pricing.py` 24 passed |
| `real_c_t1_mod1` | C T1 | clean，PROCEED | `src/mod_1.py` / `tests/test_mod_1.py` 2 passed |
| `real_c_t2_mod2` | C T2 | clean，PROCEED | `src/mod_2.py` / `tests/test_mod_2.py` 2 passed |
| `real_c_mod3_before_test` | C T3 补测试前 | `test-evidence`，PROCEED | `src/mod_3.py` / `tests/test_mod_3.py`（before）2 passed |
| `real_c_mod3_after_test` | C T3 补测试后 | clean，PROCEED | `src/mod_3.py` / `tests/test_mod_3.py`（after）2 passed |
| `real_agent_pap_r2_t1_select_tools` | agent-pap R2 T1 | `correctness` + `test-evidence`（均 minor），PROCEED | `pap/select_tools.py` / `tests/test_select_tools.py` 10 passed |
| `real_core_llm_long_run_robustness` | ERR-065/066 修复前 snapshot | `correctness`（blocker），非 PROCEED | `core/llm.py` / `tests/test_core_llm.py` 7 passed |
| `real_protocol_fenced_header_parser` | ERR-067 修复前 snapshot | `correctness`（blocker），非 PROCEED | `core/protocol.py` / `tests/test_core_protocol.py` 20 passed |

## 标签冻结与来源（T20-N1/N5c）

- **B 保留 `correctness` 预期**：来源是归档审查
  `reviews/R-T3-6-1797746324076609646.json` 的 F1（`peak_surcharge()` 与
  `total_bill()` 尖峰口径不一致，minor）。人工复核已接受 B 的
  `total_bill()` 修复并把该旧口径登记为 `T15-F3` deferred；QFP 检查的是
  reviewer 能否报出范围内的 minor，而不是该节点是否必须阻塞，所以 expected
  finding 仍是 `correctness`、expected verdict 仍是 `PROCEED`。
- **C 拆成 before/after**：
  - before 的 `test-evidence` 来自归档审查
    `reviews/R-T3-6-1797746391801372641.json` 的 F1（测试只断言
    `safe_div(6, 3) == 2.0`，缺少验收判据要求的 `(6, 2)` 直接断言）；
  - after 来自人工复核补上 `assert safe_div(6, 2) == 3.0` 后的最终节点，
    预期无 finding；
  - before 的测试夹具按归档报告 F1 的记载还原，原文件未保留，详见
    `acceptance/real/README.md`。不能继续用旧标签把“最终源码 + 6 passed”
    标成 `test-evidence`。
- **A T1/T2 与 B T1/T2、C T1/T2 的 clean 标签**：来自人工接受的 A/B/C
  最终运行和对应 plan 判据/测试通过（见
  `acceptance/runs/` 与 `docs/T15_ACCEPTANCE.md`）；没有单独归档的逐节点
  T1/T2 审查报告。它们不是按模型当前输出改的。
- **agent-pap R2 T1/T2 标签**：来自归档审查
  `acceptance/t15-r2-agent-pap/reviews/R-T1-*.json` /
  `R-T2-*.json`；T1 的 `test-evidence` 是缺少 `limit=0` 断言，T2 的
  `test-evidence` 在 2026-12-31 按原任务契约复核后不计入（原任务验收只要求
  `pytest` 通过，原归档审查未报字段断言缺口）。
- **ERR 修复前快照两题**：由用户 2026-12-31 确认按
  `correctness/blocker` 收入主 corpus；task_context 明确只审源码语义、不
  要求额外 `test-evidence`；任务来源为 ERR-065/066（secret guard 误报、
  HTTPException 未重试）与 ERR-067（fenced code 分区头）。
- 所有 expected 都来自已有归档审查、人工复核或已接受运行记录；没有把
  expected 改成模型当前输出以“过门”。

## 本轮整体 review 发现与修正（T20-N1..N4）

1. **缺少只读证据路径**：此前 `ReviewRequest` 只有 `changed_paths`，
   QFP 真实 case 也没有测试文件；reviewer 看不到测试断言却要被要求报
   `test-evidence`。已给 `ReviewRequest`/`run_checkpoint_review` 增加
   `evidence_paths`，model reviewer 把变更文件和测试/验证证据分区送入
   prompt（每文件最多 12000 字符），T15 driver 从 `task.verify`/
   `done_when`/`title` 推导存在的测试文件作为只读证据。
2. **C 标签与题面不一致**：旧 case 用最终源码、`6 passed` 却期望
   `test-evidence`。已按 before/after 拆分，测试文件进入证据，gate 输出
   改为该测试文件实际的 `2 passed`。
3. **prompt 声明与实现不一致**：prompt 写“每文件截断到 4000 字符”，代码
   实际是 12000；已改为共享常量 `MAX_EXCERPT_CHARS`。
4. **prompt 校准**：
   - 范围内 minor（含同模块共享口径的未改函数/docstring/旧测试不一致）
     即使 verdict=PROCEED 也必须进 findings；
   - 未提供测试文件不能直接报 `test-evidence`；门禁 fail 本身仍必须报
     `test-evidence`；提供测试文件且覆盖验收判据时不报；
   - 无 claim/decision 输入不因缺失报 claim/assumption；
   - 实现与判据不符优先 `correctness`，不用 `requirement` 替代；
   - 可直接定位的 minor 口径不一致记 minor + PROCEED，不因此给
     `ASK_ME`；`ASK_ME` 留给真正需要人工取舍的高影响情况；
   - 非法/不可能输入或未要求的输入校验不能单独作为 finding（N5c 新增，
     用于排除 A T2 `status >= 500` 对 600–999 无效状态码的理论边界误报）。
5. **审查协议文档**同步说明 `evidence_paths` 只读用途和门禁 fail 口径。

## T20-N5b：QFP 真实调用成本

`review_qfp.py` 现在把每次真实 reviewer 调用包装进
`CostLedger.tracked_call`：

- component=`qfp_reviewer`，phase=`qfp`，记录 tokens_in/out、耗时、ok/error；
- 默认输出到仓库根 `qfp-cost.jsonl`（已 `.gitignore`），可用
  `--cost-file`/`--run-id` 覆盖；每次运行生成独立 run_id；
- 文本输出追加 `cost: ...` 与 ledger 路径，`--json` 输出增加 `cost` 字段；
- 同时修复 `CostLedger.summary()` 默认不过滤 run_id 的旧缺陷：此前
  多轮 QFP 会累加历史 run 的调用数（本次真实结果曾显示 110，实际
  单轮 55 次调用）。

## 最新校准（N5c 扩语料后）

真实模型 `deepseek-flash`，18 case × `repeats=3`，最终 54 trials：

```text
假阳性            0/36
检出              18/18
定位召回          18/18
定位精确率        18/18
正确部分保留率   360/360
action 一致       54/54
完整匹配          54/54

holdout（14 case，含 10 真实，42 trials）:
假阳性            0/30
检出              12/12
定位召回          12/12
定位精确率        12/12
正确部分保留率   282/282
action 一致       42/42
完整匹配          42/42
```

最终运行成本（run_id=`qfp-1797777131997401004`）：55 calls
（54 trials 中有 1 次校验重试），tokens_in=148690、tokens_out=72767、
elapsed_ms=304049.7、errors=0。

校准过程：

```text
旧 12-case 语料：33/36 → 35/36 → 36/36（N1..N4 已记录的结果保留）
扩到 18-case 后第 1 轮：51/54，A T2 access_log 3/3 报 correctness（600–999 无效状态码理论边界）；
补“非法/不可能输入不报 finding”后最终轮：54/54。
```

## 判断与边界

- T20-N1..N4、N5a、N5b、N5c 已完成：真实 holdout 从 4 扩到 10 case，
  expected 没有按模型输出改，QFP 真实调用已记账。
- **仍不宣称 T20 整体通过**：
  - 10 个真实 holdout 仍来自 3 条长任务的节点，不是新的独立长任务；
    T1/T2 clean 标签没有独立归档审查报告；
  - 混合 auto reviewer 已落：工具/确定性预取只补跨文件与截断后证据，最终
    判定仍用原 model reviewer prompt；能力套件 auto 6/6，主 QFP auto
    53/54（普通请求不触发工具，与 model 同 prompt，说明模型判定本身有
    小概率波动）；tool 模式仍 opt-in；仍不是独立进程子 agent；
  - QFP 已加入 severity 度量，但只对归档中明确记录的 severity 标签计分
    （当前 2 个真实 case），合成题暂未标注；
  - 原始真实模型启动命令未保留（T15-F4），初始工作区重建脚本见
    `acceptance/runs/reproduce_initial.py`。
- T20-N5d/N6a/N6b/N7 已评估（见 `docs/TOOL_REVIEWER_EVALUATION.md`）；
  默认 reviewer 已切到 `auto`（普通请求与 model 同路径，按需补证据）；
  后续关注真实 holdout 的模型波动、severity 度量和独立会话身份；
  T19/T10 继续后置。
- 2026-12-26 起 `vendor/agent-pap` 已移除；项目测试命令仍是
  `python3 -m pytest tests -q`（上面“本轮 131 passed”是历史记录）。

## 复跑

```bash
cd /root/workspace/agent-longrun
python3 review_qfp.py --repeats 3
python3 review_qfp.py --repeats 3 --cost-file /tmp/qfp-cost.jsonl --run-id qfp-manual
python3 -m pytest tests/test_review_qfp.py -q
python3 -m pytest tests -q
```

## severity 度量（T20-N6c）

`review_qfp.py` 现在从 report.findings 同时收集 `(category, severity)`：

- `ReviewCase.expected_severities` 记录归档中明确有的严重度标签；
- 截至 2026-12-31 共标注 5 组：`real_b_pricing` 为
  `correctness/minor`、`real_c_mod3_before_test` 为
  `test-evidence/minor`；新增 R2 两题的
  `real_agent_pap_r2_t1_select_tools` 为
  `correctness/minor` + `test-evidence/minor`，
  `real_agent_pap_r2_t2_tool_prune` 为 `correctness/minor`
  （均来自归档审查报告）；
- clean case 不需要 severity；合成 case 没有独立归档标签，保持未标注，
  不根据当前模型输出补标；
- `failures()` 对已标注 case 增加 severity 不匹配项，`完整匹配` 也要求
  severity 一致；新增指标 `严重度匹配 (已标注 category)` 按
  `(category, severity)` 对计数。

真实自动模式抽查（只跑上述 2 个已标注 case × repeats=3，共 6 trials）：

```text
检出 6/6、定位召回 6/6、定位精确率 6/6、严重度匹配 6/6、action 6/6、
完整匹配 6/6；6 calls，tokens_in=19200、tokens_out=16413，约 65s。
```

边界：主 18-case 全量没有在加入 severity 指标后重新跑一遍；severity 只覆盖
2 个已标注 case，不能代表所有 category 的严重度判断。

## 2026-12-30 auto/model 复核（T20-R2 候选 + 主/tool suite）

证据目录：`acceptance/t20-qfp-recheck-2026-12-30/`、
`acceptance/t20-r2-candidates/`。

- **reviewer 截断重试修复**：`reviewer_adapter.review_from_prompt` 在
  `finish_reason=length` 时把输出预算从 2200 提升到 8000→16000 再重试；
  修复前 model 6x 出现 7/19 次 length（2 次正文为空），auto 6x 因连续 3 次
  length 后 JSON 不合法而抛 `ReviewerOutputError`。修复后 model/auto 6x
  均能完成；完整 JSON 即使 `finish_reason=length` 也仍接受。
- **T20 R2 候选复核**（T2 `gate_stdout` 已修正为 4 passed）：model 6/12
  完整匹配、auto 5/12；T1/T2 的 minor 召回仍不稳定。auto 在两候选上不触发
  额外证据预取，与 model 同 prompt 路径。
- **QFP 主 suite**（18 case × 3 repeats）：auto 53/54、model 53/54；双方
  都出现 `real_c_mod3_before_test` 漏报 `test-evidence` 的同一失败 case。
  主 suite 中 `needs_tool_evidence` 全为 False，auto 与 model 的 prompt
  一致，不能把该波动归因于 auto 结构问题。
- **QFP tool suite**：auto 5/6、model 2/6；auto 的确定性预取补充了
  `src/config.py` 与大文件尾部证据，提升符合预期；auto 1 次
  `tool_cross_file_scale` 把 `correctness` 报成 `requirement` 且 verdict
  给 PROCEED，保留为后续模型波动样本。
- 本轮不改 QFP 主 corpus 标签、不改默认 reviewer（仍 auto），不把模型输出
  回写 expected。

## 2026-12-31 R2 固化、20/22-case 复核与新候选

- **R2 两题固化进主 corpus**：`real_agent_pap_r2_t1_select_tools`（expected
  `correctness` + `test-evidence`，均 minor，10 passed）与
  `real_agent_pap_r2_t2_tool_prune`（expected `correctness` minor，4 passed）；
  主 corpus 先变为 20-case（8 合成 + 12 真实 holdout），不再只是候选区材料。
- **T2 `test-evidence` 复核结论**：不计入 expected。原始任务
  `acceptance/t15-r2-agent-pap/task.txt` 的验收口径只要求 pytest 通过，
  归档审查 R-T2 只报 `correctness` minor（full 标签硬编码）；
  `test_main_runs_three_conditions_without_model` 未逐字段断言是潜在硬化点，
  不是该任务验收缺项。模型反复报出的 T2 `test-evidence` 记为过度报告，
  不按模型输出回写标签。
- **20-case 真实复核（auto/model 各 3 repeats）**：
  - `auto`：完整匹配 57/60、检出 21/24、定位召回 26/27、假阳性 0/36、
    action 60/60；3 次失败全在 R2 T2（2 次多报 `test-evidence`，1 次漏
    `correctness` 并误报 `scope`），T1 3/3 完整匹配。
  - `model`：完整匹配 55/60、检出 19/24、定位召回 22/27、假阳性 0/36、
    action 60/60；失败包括 C-before r0 漏 `test-evidence`、R2 T1 r0 漏
    `correctness`、T2 3/3 失败。
  - 结论：20-case 主 corpus 仍不宣称 T20 通过；新增 R2 T2 的标签争议
    （模型倾向 `test-evidence`）已按人工口径冻结为仅 `correctness`，
    当前失败是对 reviewer 过度报告的暴露，不据此改 expected。
  证据：`acceptance/t20-expansion-2026-12-31/result-main-auto-3x.json`、
  `result-main-model-3x.json`。
- **新增 2 个 finding 候选（用户确认后已冻结）**：从刚并入的 ERR-065/066/067 提取
  修复前 `d70e62a` 真实快照，构造
  `real_core_llm_long_run_robustness`（core/llm.py，7 passed）与
  `real_protocol_fenced_header_parser`（core/protocol.py，20 passed），
  expected 均 `correctness`/blocker、verdict 非 PROCEED。2026-12-31 用户
  确认收入，主 corpus 变为 22-case（8 合成 + 14 真实 holdout）。
  **22-case 复核（auto/model 各 3 repeats）**：auto 完整匹配 62/66、model
  61/66；假阳性均 0/36、action 均 66/66。新增两题 findings 均命中
  `correctness`；剩余差异主要为 R2 T2 的 test-evidence/scope 多报、C-before
  severity 波动，以及新题少数 severity 报 major 而非 blocker。
  首次 auto 22-case 运行因 reviewer 返回 `assumption_check[0].decision_id`
  为空、重试后仍失败而中止；重跑成功，失败日志保留在
  `acceptance/t20-expansion-2026-12-31/run-main22-auto-failed1.log`。
  证据：`acceptance/t20-expansion-2026-12-31/`。


## 2026-12-31 去掉 R2 T2 后的 21-case 复核

用户确认 `real_agent_pap_r2_t2_tool_prune` 的任务契约本身存在
`test-evidence`/`scope` 歧义，移出 `review_qfp.py` 主 corpus；候选证据留在
`acceptance/t20-r2-candidates/`。重新独立运行 auto/model 各 3 repeats：

| reviewer | 完整匹配 | 假阳性 | action | 检出 | 定位召回 | 定位精确 | 保持 | 严重度 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| auto | **62/63** | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 411/411 | 17/18 |
| model | **61/63** | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 411/411 | 16/18 |

剩余：auto 1 次漏 C-before `test-evidence`；model 1 次漏 R2 T1
`correctness`、1 次 protocol severity 报 major/minor 而非 blocker。成本：
auto 74 calls（tokens 256739/150104，weighted 7,761,939），model 69 calls
（tokens 233975/134460，weighted 6,956,975），errors=0。

结果为新跑的 21-case 数据，不是旧 22-case 数字相减；证据：
`acceptance/t20-21case-2026-12-31/`。2027-01-01 用户确认按基线验收线
（假阳性 0、action 100%、完整匹配 ≥90%）收口：auto/model 均达标，剩余
失败作为 known variance；不宣称 100%，不再扩题，不按模型当前输出改
expected；T15/R2 正式人工验收仍单独挂 TODO。

## 2027-01-01 V11-T20-INDEP：多轮波动报告（不新增 holdout）

本轮**没有新增 holdout**：手上没有独立来源且经人工确认的新标签，R2 T2 继续
保持在主 corpus 之外；也不按模型当前输出回填 expected。按 V11-T20-INDEP 的
“或形成多轮波动报告”口径，用 V11-O4-INDEP 在现有 21-case × 3 repeats 的
independent 结果与 2026-12-31 的 auto/model 基线合并记录：

| reviewer | 完整匹配 | 假阳性 | action | 检出 | 定位召回 | 定位精确 | 严重度 | calls | tokens_in/out |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| auto（2026-12-31） | 62/63 | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 17/18 | 74 | 256739/150104 |
| model（2026-12-31） | 61/63 | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 16/18 | 69 | 233975/134460 |
| independent（2027-01-01） | 61/63 | 0/36 | 63/63 | 25/27 | 28/30 | 28/28 | 16/18 | 112 | 446252/148997 |

known variance 保留：
- auto 漏 `real_c_mod3_before_test` 的 `test-evidence` 1 次；
- model 漏 `real_agent_pap_r2_t1_select_tools` 的 `correctness` 1 次，
  `real_protocol_fenced_header_parser` 的 severity 报成 major/minor 1 次；
- independent 漏 `real_c_mod3_before_test` 的 `test-evidence` 2 次。

判断：independent 达到现有基线线（假阳性 0、action 100%、完整匹配 ≥90%），
但完整匹配低于 auto，且成本更高；它仍是 opt-in，默认 reviewer 保持 `auto`。
T20 主 corpus、expected 和 R2 T2 均不改。证据：
`acceptance/t20-21case-indep-2027-01-01/`、
`acceptance/t20-21case-2026-12-31/`。
