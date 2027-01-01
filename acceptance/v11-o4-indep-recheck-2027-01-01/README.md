# 两条真实项目的 O4 受控复核（2027-01-01）

在 `acceptance/t15-fullruntime-2026-12-31/` 对应的两条真实项目最终工作区
（`/tmp/t15-full-agent-longrun-four`、`/tmp/t15-full-agent-pap-six-attempt2`）
上，选取最终任务节点 T4 / T6，用同一 ReviewRequest 跑真实 **auto** 和
**independent** reviewer；模型 deepseek-flash，不修改 expected 标签。

## 结果

| 项目 | 节点 | 归档 auto | 本次 auto | 本次 independent |
|---|---|---|---|---|
| agent-longrun-four | T4 core/executor.py | PROCEED，1 correctness minor | PROCEED，0 findings | **fail-closed：6 轮内未给出有效报告** |
| agent-pap-six | T6 pap/run_task.py | PROCEED，0 findings | PROCEED，0 findings | **fail-closed：6 轮内未通过校验（no JSON object found）** |

两个项目的门禁都 `pass`、原工作区文件 hash 保持不变；independent 失败时没有
报告或结论被归档，也没有标记任务完成。

成本：auto 2 calls、tokens_in/out 12380/3623；independent 12 calls、
161709/10656；合计 14 calls、174089/14279、74.1s、errors=0。

## 结论与下一步

- independent reviewer 在 T20 21-case 上可以跑出 61/63 完整匹配与 0/36
  假阳性（见 `acceptance/t20-21case-indep-2027-01-01/`），但在两条真实项目
  的较大审查输入上，默认工具循环 6 轮内没有收敛出有效报告；这次是
  fail-closed 失败，不是误给 PROCEED。
- 因此 V11-O4-INDEP **仍不标记完成、不切换默认**：需要继续调 independent
  的轮次/工具预算或增加安全 fallback，并重新跑这两条真实项目；auto 仍是默认。
- 这是受控复核，不是新的 T15/T20 整体验收；归档 auto 的 T4 minor 与本次
  auto 0 findings 的差异保留为模型 known variance。

## 复现

```bash
python3 acceptance/v11-o4-indep-recheck-2027-01-01/script.py
```

脚本依赖上述两个 `/tmp` 工作区（由 fullruntime 证据的运行脚本产生）；如果
工作区已清理，先按 `acceptance/t15-fullruntime-2026-12-31/README.md` 重建。
证据：`result.json`、`run.log`、`run.err`、`cost.jsonl`、`script.py`、
`MANIFEST.sha256`。
