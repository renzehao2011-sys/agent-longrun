# T24 真实阈值对照：agent-pap pre-R2 6 任务（2026-12-31）

## 设置

- 仓库/快照：agent-pap `eb61947e9e5f8f43e463c2df494f91ddb077eac0`（pre-R2）。
- 任务：既有 6 个真实修复任务（select_tools、tool_prune、executor allowlist、
  compiler、envelope、run_task/HINT），固定计划；真实 `deepseek-flash`
  executor + historian；max_turns=12；reviewer/gates 关闭。
- 测试：7 个参考测试冻结在 `frozen-tests/`（来自 agent-pap 当前测试，
  该目录内副本不随原仓库变化）。
- 对照：默认 `8/2` 与 `4/2`，各 1 次（模型随机性仍在）。

## 结果

| 阈值 | 状态 | done | archive entries | compartments | compacted/live | historian calls | total calls | tokens in/out | weighted |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8/2 | completed | 6/6 | 13 | 1 | 8/5 | 1 | 22 | 266196 / 72812 | 3,906,796 |
| 4/2 | completed | 6/6 | 13 | 4 | 10/3 | 4 | 27 | 288136 / 119479 | 6,262,086 |

与既有 `acceptance/t15-agent-pap-long/attempts/attempt12-6task-completed-final/`
的 8/2 轨迹（21 calls、235310/70618、weighted 3,766,210、archive 13）
方向一致：8/2 明显比 4/2 少 historian 调用、总 calls 和 weighted 成本；
两者均 6/6 done。

## 判断与边界

- 在第二个真实项目任务集上仍没有证据支持降低 historian 阈值；**默认 8/2
  保持不动**。
- 这只是 agent-pap 6 任务、每阈值 1 次的新样本，不能单独作为 T24 完成；
  agent-pap 阈值仍缺重复，2/1、16/4 尚未在本项目上跑。
- 真实模型实验不进入离线门禁；证据：`results/result-8-2.json`、
  `result-4-2.json`、`logs/`、`script.py`、`frozen-tests/`。
