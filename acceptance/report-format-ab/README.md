# 报告层 A/B/C/C-epistemic 对照实验（2026-12-27）

## 目的

测试用户提出的三档报告约束（A 自由 / B 只固定模块 / C 固定模块+字段），
并额外加入 `C_epistemic`：在 C 基础上区分 fact/inference/plan，要求
fact 有 evidence_refs、inference 有 basis/confidence、plan 不当作 done、
空状态有 reason。

两套状态：

- `short_success`：1/1 完成任务，1 个测试 passed，无遗留问题；
- `long_not_run`：5/6 部分完成，5 个测试 passed + 1 个测试 not_run（缺依赖），
  有推断与下一步计划。

每组每状态 2 repeats；真实 `deepseek-flash` 生成报告，再用同模型做固定 JSON
字段抽取作为“下游解析”模拟。

## Attempt 1：单 `test_status` 字段不够

第一版 C 用单个“测试状态”字段。长任务同时有 5 个 passed 和 1 个 not_run，
模型只能写 `passed` 或在原因里补 not_run；下游抽取把 `test_status=passed`，
C/C_epistemic 出现 2/1 次 wrong claim（其余字段完整）。

结论：**多测试场景下关键字段必须是列表**，不能让 schema 强迫聚合单个状态。
修订版把测试改为 `tests[]`（每项 command/status/reason）。第一版现场保存在
`attempts/attempt1-single-test-status/`。

## Attempt 2（修订版）结果

每组每状态 2 次，共 16 次：

- 15/16 次报告成功抽取；B_modules 短任务有 1 次抽取响应 JSON 解析异常；
- 所有成功抽取的报告，状态/完成度/文件/测试/遗留/推断/计划检查均完整
  （C_fields、C_epistemic 各 4/4 完整且 wrong_claims=0）；
- A_free 长任务有 1 次 wrong_claims（下游抽取把测试路径也列进 files，属于
  抽取器误读，报告正文并没有把它当修改文件）；
- 报告输出 token 明显分化（2 次合计）：
  - 短任务：A 346 / B 132 / C_fields 252 / C_epistemic 1666
  - 长任务：A 1025 / B 755 / C_fields 730 / C_epistemic 5024

## 初步判断

- 这套原则在报告层是有价值的：C_fields 提供稳定模块/字段且不比自由文本贵多少；
  C_epistemic 能明确区分事实/推断/计划，但在简单状态上非常啰嗦；
- **C_fields 是较平衡的默认候选**，关键/多值字段要允许列表（测试就是例子）；
- C_epistemic 更适合关键节点/跨轮次交接，不宜每轮报告都强制；
- 本轮还没测“任务完成质量受影响”（报告是固定状态后生成）、“下游抽取器
  本身的误差”，以及更复杂的审批/失败场景；下一步补 `OUTPUT-AB-C-REPORT2`
  再决定是否接入报告层。

复算：`script.py`、`result.json`、`run.log`、`attempts/`。
