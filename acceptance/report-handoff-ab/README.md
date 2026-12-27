# 报告交接下游决策实验（2026-12-27）

## 设置

使用报告层第二轮生成的 32 份报告（4 状态 × A/B/C/C_epistemic × 2 repeats），
把报告单独交给下一轮 Agent 模型，判断：

```json
{"is_done": bool, "needs_continue": bool,
 "next_action_type": "none|fix_code|run_missing_test|request_unblock|unknown",
 "required_actor": "agent|user|none"}
```

用真实 `deepseek-flash` 作下一轮 Agent；不提供原始状态，只提供报告。

## 结果

- **32/32 下游决策正确**（4 个字段全对），四组之间没有差异；
- 短成功 -> `none/none`；短失败 -> `fix_code/agent`；
  长 not_run -> `run_missing_test/agent`；长 blocked -> `request_unblock/user`；
- `C_epistemic` 的报告确实带有 `kind` / `evidence_refs` 标记；
  `C_fields` 在 long_blocked 的一次报告缺少 inference 标签，但下游决策仍正确。

## 结论

- 在这 4 类简单状态上，A/B/C/C_epistemic 都能让下游正确判断“是否完成、下一步
  谁做什么”；
- 结构化 epistemic 字段的主要收益是**审计和可追溯性**，不是这轮的下游决策
  正确率；没必要每轮强制 C_epistemic；
- 本轮仍不是实际代码任务质量：下游只做了决策，没有继续修改代码/运行测试；
  真正端到端任务质量留待下一轮。

## 复算

`script.py`、`result.json`、`run.log`；报告原文来自
`acceptance/report-format-ab2/result.json`。
