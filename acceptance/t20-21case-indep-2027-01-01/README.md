# T20 21-case independent reviewer 真实对比（2027-01-01）

本证据在已收口的 T20 21-case 主 corpus 上运行 opt-in 独立进程 reviewer；
使用真实 `deepseek-flash`，每个 case 3 repeats，共 63 trials。**没有修改
expected 标签，也没有切换默认 reviewer。**

## 命令

```bash
python3 review_qfp.py --repeats 3 --suite main --model deepseek-flash \
  --reviewer independent \
  --cost-file acceptance/t20-21case-indep-2027-01-01/cost.jsonl \
  --run-id t20-21case-indep-2027-01-01 --json
```

## 结果与基线对比

auto/model 基线来自
[`acceptance/t20-21case-2026-12-31/`](../t20-21case-2026-12-31/README.md)
（同为 21-case、3 repeats、deepseek-flash）。

| reviewer | 完整匹配 | 假阳性 | action | 检出 | 定位召回 | 定位精确 | 严重度 | calls | tokens_in/out | 耗时 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| auto（基线） | 62/63 | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 17/18 | 74 | 256739/150104 | 734.1s |
| model（基线） | 61/63 | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 16/18 | 69 | 233975/134460 | 547.0s |
| independent | **61/63** | **0/36** | **63/63** | 25/27 | 28/30 | 28/28 | 16/18 | 112 | 446252/148997 | 731.3s |

independent 的 2 个失败都是 `real_c_mod3_before_test` 漏报
`test-evidence`（r0、r1）；r2 命中。假阳性 0/36、action 63/63 保持；
cost 合计 112 calls、tokens_in=446252、tokens_out=148997、errors=0、
weighted=7,896,102。

`review_qfp.py` 在 metrics 有 failures 时返回 1，因此本包 `run.log` 记录
`exit=1` 是预期；完整指标与失败列表见 `result.json`。

## 尝试 1：截断导致的 fail-closed

首次完整运行在约 106 次调用后以
`IndependentReviewerError: ToolReviewerError: ... 6 轮内未通过校验：
no JSON object found in reviewer response` 中止；最后一条账本记录的
`tokens_out=5000` 正好是 deepseek-flash 的输出预算下限。根因是工具型
reviewer 循环没有在 `finish_reason=length` 时提升 token 预算，只把半截
输出当普通校验失败重试。已修 `tool_reviewer_adapter.py`：遇到
finish_reason=length 在轮次内按 2500→8000→…（上限 16000）提升预算并重试，
独立 reviewer 复用同一路径。首次失败现场保留在
`attempt1-truncation/`。

## 判断与边界

- 独立进程 reviewer 能跑到 63/63 action、0/36 假阳性；完整匹配 61/63 与
  model 基线相同，低于 auto 基线 62/63，不能据此切换默认。
- 失败与 auto/model 的 known variance 不同（C-before 两次漏 test-evidence），
  保留为 known variance，不按模型输出改 expected，不删 case。
- 成本比 auto 高（112 vs 74 calls，tokens_in 446252 vs 256739），耗时相近。
  独立进程模式继续 opt-in，默认仍为 `auto`。
- 本证据是 T20 语料对比；两条真实项目受控复核已见
  [`v11-o4-indep-recheck-2027-01-01`](../v11-o4-indep-recheck-2027-01-01/README.md)
  （修复强制最终报告后 auto/independent 均通过）。默认切换仍未做。
- 本 T20 运行在“工具轮次用尽后强制最终报告”的 fallback 之前完成；该 fallback
  只在工具轮次用尽后触发，本次 63 trials 未走到该路径，因此结果未重跑；
  真实项目复核则使用了含该修复的版本。
