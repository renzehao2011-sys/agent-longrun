# T20 QFP auto/model 复核（2026-12-30）

## 目的

用户怀疑 `auto` reviewer 可能有问题。本轮在不改 T20 主 corpus、不按模型输出改
标签的前提下，做三组真实复核：

1. T20 R2 两个真实候选 case：`model` 与 `auto` 各 6 repeats；
2. QFP 主 suite（18 case）：`model` 与 `auto` 各 3 repeats；
3. QFP tool suite（含跨文件/大文件截断证据）：`model` 与 `auto` 各 3 repeats。

## 结果

| 套件 | reviewer | repeats | 完整匹配 | 检出 | 总 calls | tokens in/out |
|---|---|---:|---:|---:|---:|---:|
| QFP 主 suite | auto | 3 | 53/54 | 17/18 | 56 | 150863 / 79672 |
| QFP 主 suite | model | 3 | 53/54 | 17/18 | 57 | 156825 / 75007 |
| QFP tool suite | auto | 3 | 5/6 | 5/6 | 8 | 126806 / 12855 |
| QFP tool suite | model | 3 | 2/6 | 2/6 | 8 | 33789 / 18659 |

### 关键观察（有证据的部分）

- **主 suite**：auto 与 model 都是 53/54，失败 case 相同
  （`real_c_mod3_before_test`，auto r2 / model r0 漏报 `test-evidence`）。
- **主 suite 上 auto 没有触发额外证据预取**：本地检查 18 个主 case 的
  `needs_tool_evidence` 全为 False，因此 auto 与 model 的 prompt 路径相同；
  两者结果的差异按模型随机波动解释更合理，不能据此说 auto 有结构 bug。
- **tool suite**：auto 5/6、model 2/6；差异来自 auto 的确定性预取补充了
  `src/config.py` 和大文件后半段证据，这与 auto 的设计相符。auto 仍有一次
  `tool_cross_file_scale` 把应当的 `correctness` 报成 `requirement` 且
  verdict 给了 PROCEED，属于模型输出波动，保留为后续待观察，不据此改默认。
- **reviewer 截断问题（本轮发现并修复）**：修复前 model 6x 共 19 calls，
  其中 7 次 `finish_reason=length`（2 次正文为空）；auto 6x 在 T2 连续 3 次
  `finish_reason=length` 后抛出 `ReviewerOutputError: invalid reviewer JSON`
  并中断。原因：`review_from_prompt` 重试没有提高模型输出预算。
  现在 `reviewer_adapter.review_from_prompt` 在 `finish_reason=length` 时
  把预算从 2200 提升到 8000→16000 再试（仍接受完整的合法 JSON），并有
  单元测试覆盖。修复后 model/auto 6x 均完成，结果见
  `acceptance/t20-r2-candidates/result-model-6x.json`、
  `result-auto-6x.json`。

## T20 R2 候选 6x 结果（修复后）

| reviewer | 完整匹配 | 定位召回 | T1 分布 | T2 分布 |
|---|---:|---:|---|---|
| model | 6/12 | 14/18 | 4/6 完全匹配；其余多为仅 `test-evidence` | 2/6 完全匹配；常见 correctness+test-evidence |
| auto | 5/12 | 13/18 | 3/6 完全匹配 | 2/6 完全匹配 |

T1/T2 的候选源码与测试是冻结副本；T2 的 `gate_stdout` 已从错误的两文件合计
`14 passed` 修正为单文件真实的 `4 passed`。T1 仍保持原候选标签
`correctness` + `test-evidence`，T2 仍保持人工确认口径仅 `correctness`
（`test-evidence` 待人工再确认）；两题仍不冻结进主 corpus。

> 2026-12-31 后续：T2 的 `test-evidence` 经复核不计入 expected；R2 两题已
> 冻结加入主 corpus（20-case）。依据见 `acceptance/t20-r2-candidates/README.md`。

## 边界

- 每组都是单模型、单次运行，模型随机性仍在；主 suite 的 1 次失败双方都出现，
  tool suite 的 auto 1 次 miscategory 也保留为波动证据。
- QFP 主 corpus、既有标签、accepted A/B/C 夹具均未改。
- 真实模型实验不进入离线门禁。
