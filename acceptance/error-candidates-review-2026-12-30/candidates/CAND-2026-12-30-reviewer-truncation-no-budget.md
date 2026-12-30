# CAND-2026-12-30-reviewer-truncation-no-budget：reviewer 输出被截断时不提高预算，T20 复核中断

- **状态**：candidate
- **级别**：S1
- **模块**：reviewer_adapter.py（O4/T20 model/auto reviewer）
- **作者**：agent
- **来源错误**：T15-F12
- **数据集版本**：6ccc66398adaf3516641bf69e4b2d80e88927227

## 现象
T20 R2 复核 pre-fix：model 6x 共 19 calls，其中 7 次 `finish_reason=length`（2 次正文为空）；auto 6x 在 T2 连续 3 次 length 后抛出：
```
reviewer_adapter.ReviewerOutputError: invalid reviewer JSON: Expecting ',' delimiter
```

## 复现
`acceptance/t20-r2-candidates/truncation-before-fix.json` 记录修复前 model/auto 的 length 调用与 auto 中断统计；原始 traceback 见 `acceptance/t15-stability-fixes-2026-12-30/evidence/reviewer-truncation-prefix-auto.log`（`ReviewerOutputError: invalid reviewer JSON: Expecting ',' delimiter`）。

## 根因
`review_from_prompt` 每次重试都传固定 `max_tokens=2200`（deepseek-flash 有效最低 5000），不检查 `finish_reason`，也不提高输出预算；推理模型可能连续把预算耗尽在 reasoning 上，正文为空或半截 JSON，2 次重试后仍失败并向上抛错。

## 解决
`review_from_prompt` 在 `finish_reason=length` 时把 budget 从 2200 提升到 8000→16000（cap 16000）再试，并在重试 prompt 写明截断原因；完整合法 JSON 即使 `finish_reason=length` 也直接接受；commit `40ed424`。

## 预防
- [x] reviewer 截断时预算升级重试并有单测
- [x] model/auto/tool reviewer 共用该路径

## 证据
- T15-F12 → 拟 ERR-063；修复 commit `40ed424`
- 证据路径：acceptance/t20-r2-candidates/truncation-before-fix.json；acceptance/t15-stability-fixes-2026-12-30/evidence/reviewer-truncation-prefix-auto.log；acceptance/t20-r2-candidates/README.md；tests/test_reviewer_adapter.py

拟新增条目见 `proposed/ERR-063-reviewer-truncation-no-budget.md`；需独立审查 + 人工审批。
