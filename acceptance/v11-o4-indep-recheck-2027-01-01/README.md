# 两条真实项目的 O4 受控复核（2027-01-01）

在 `acceptance/t15-fullruntime-2026-12-31/` 对应的两条真实项目最终工作区
（`/tmp/t15-full-agent-longrun-four`、`/tmp/t15-full-agent-pap-six-attempt2`）
上，选取最终任务节点 T4 / T6，用同一 ReviewRequest 跑真实 **auto** 和
**independent** reviewer；模型 deepseek-flash，不修改 expected 标签。

## 结果

| 项目 | 节点 | 归档 auto | 本次 auto | independent 尝试1 | independent 最终 |
|---|---|---|---|---|---|
| agent-longrun-four | T4 core/executor.py | PROCEED，1 correctness minor | PROCEED，0 findings | fail-closed：6 轮内未给出有效报告 | PROCEED，0 findings |
| agent-pap-six | T6 pap/run_task.py | PROCEED，0 findings | PROCEED，0 findings | fail-closed：6 轮内未通过校验 | PROCEED，0 findings |

两个项目的门禁都 `pass`、原工作区文件 hash 保持不变；最终两节点的
auto/independent 报告都通过 `checkpoint-review-v1` 校验。

最终运行成本：auto 2 calls、tokens_in/out 12380/5628；independent 12 calls、
126484/12343；合计 14 calls、138864/17971、80.1s、errors=0。

## 尝试 1：工具轮次用尽导致 fail-closed

首次运行中，independent 在两个节点上都在默认 `max_turns=6` 内未收敛：
一个一直调用工具未给出报告，一个最后一轮没有 JSON。修复方式是给工具型
循环增加一次**工具轮次用尽后的无工具最终报告机会**（`REVIEWER_SYSTEM` +
已收集的工具记录，最终仍走同一协议校验）；失败现场保留在
`attempt1-max-turns/`（成本 14 calls、174089/14279 tokens）。修复后重跑，
两个节点都成功。

## 结论与边界

- independent 两次真实项目复核最终都给出 PROCEED、0 findings；T20 21-case
  对照为 61/63、假阳性 0/36、action 63/63（见
  `acceptance/t20-21case-indep-2027-01-01/`）。
- independent 仍是 **opt-in**，默认 `auto` 不变；T20 的 61/63 低于 auto 基线
  62/63，不能据此切换默认。默认切换需另立证据和用户确认。
- 归档 auto 的 T4 minor 与本次 auto 0 findings 的差异保留为模型 known
  variance，不按当前模型输出改 expected。
- 这是受控复核，不是新的 T15/T20 整体验收。

## 复现

```bash
python3 acceptance/v11-o4-indep-recheck-2027-01-01/script.py
```

脚本依赖上述两个 `/tmp` 工作区（由 fullruntime 证据的运行脚本产生）；如果
工作区已清理，先按 `acceptance/t15-fullruntime-2026-12-31/README.md` 重建。
证据：`result.json`、`run.log`、`run.err`、`cost.jsonl`、`script.py`、
`attempt1-max-turns/`、`MANIFEST.sha256`。
