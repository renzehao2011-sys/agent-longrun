# CAND-2026-12-30-t20-gate-stdout-wrong-count：T20 R2 候选 gate_stdout 把两文件合计 14 passed 写进单文件 case

- **状态**：candidate
- **级别**：S3
- **模块**：acceptance/t20-r2-candidates/script.py（T20 候选证据）
- **作者**：agent
- **来源错误**：T15-F17
- **数据集版本**：6ccc66398adaf3516641bf69e4b2d80e88927227

## 现象
T2 候选 case 只包含 `tests/test_tool_prune_recheck.py`（4 个测试），但候选脚本写了 `gate_stdout='14 passed'`（实际是 T1 10 + T2 4 的合计）；reviewer prompt 看到与 evidence 不一致的门禁结果。

## 复现
`acceptance/t20-r2-candidates/script.py` 旧值与 `pytest tests/test_tool_prune_recheck.py` 实际 4 passed 不一致。

## 根因
候选脚本从 R2 基线汇总数字误填，没有把候选 evidence 文件数与 `gate_stdout` 对齐检查。

## 解决
T2 `gate_stdout` 改为 `4 passed`；随后 model/auto 6x 复核结果见 `acceptance/t20-r2-candidates/result-model-6x.json`、`result-auto-6x.json`；commit `40ed424`。

## 预防
- [x] 候选 case 的 `gate_stdout` 与 evidence 文件实际测试数一致
- [ ] 可选：候选脚本增加门禁输出一致性校验

## 证据
- T15-F17 → 拟 ERR-068；修复 commit `40ed424`
- 证据路径：acceptance/t20-r2-candidates/README.md；acceptance/t20-r2-candidates/script.py；tests/test_t20_r2_candidates_evidence.py

拟新增条目见 `proposed/ERR-068-t20-gate-stdout-wrong-count.md`；需独立审查 + 人工审批。
