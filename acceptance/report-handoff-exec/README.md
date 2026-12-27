# 报告交接到真实代码任务（2026-12-27）

## 设置

用报告层第二轮的报告驱动下一轮 executor：

- `short_failed`：`src/calc.py` 的 `add` 返回 `a+b-1`，报告说测试失败；
- `long_not_run`：`lib_1..lib_5` 已修好，`lib_6` 仍坏，报告说 T6 未完成；
- 5 组：A_free / B_modules / C_fields / C_epistemic / no_report（无报告对照）；
- 每场景每组 2 repeats；下游收到报告 + workspace，自己观察、修改、跑测试。

## 结果

- **20/20 executor 成功、最终 pytest 全过**；
- 每项都只改了剩余文件：short 改 `src/calc.py`，long 只改 `src/lib_6.py`，
  `lib_1..lib_5` 全部保持不变；
- 包括 `no_report` 对照组在内全部通过，说明在这两个简单任务上，报告格式
  对最终修复结果没有区分度；
- C_fields 的 long 两次都用了 2 次 executor call（report 说 T6 未完成、缺依赖，
  模型先 observe 再改）；其他组多数 1 次；C_epistemic 报告 token 较重但下游
  执行本身很快（1 次）。

## 结论

- 报告层四种格式在简单失败/未完成交接上都能支撑下游正确完成任务；
- 没有证据支持额外 C_epistemic 每轮强制；
- 由于 `no_report` 也能靠 workspace 自己完成，本轮仍没测出“报告内容的独立
  贡献”；需要更复杂任务/缺少源码线索/多文件依赖才能区分。
- 本轮说明报告格式至少不会破坏真实代码交接；不接生产。

复算：`script.py`、`result.json`、`run.log`；报告原文来自
`acceptance/report-format-ab2/result.json`。
