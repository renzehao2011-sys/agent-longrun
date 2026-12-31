# T24 真实阈值重复采样（2026-12-31）

对 `acceptance/t24-real-threshold/` 的同一 agent-longrun `d70e62a` 4 任务
与同一冻结测试，在原 8/2、4/2 单次样本之外各补 2 次重复（r2/r3）。运行
脚本仍是 `t24-real-threshold/script.py`（真实 executor + historian；
max_turns=12；固定计划、reviewer/gates 关闭），非完整 runtime。

## 结果

| 阈值 | 样本 | 状态 | calls | tokens in/out | weighted | historian | archive(compacted/live) |
|---|---|---|---:|---:|---:|---:|---|
| 8/2 | r1 | completed | 16 | 233655/76421 | 4,054,705 | 2 | 8 (6/2) |
| 8/2 | r2 | completed | 15 | 218955/86889 | 4,563,405 | 1 | 8 (6/2) |
| 8/2 | r3 | completed | 13 | 185983/57264 | 3,049,183 | 1 | 8 (6/2) |
| 4/2 | r1 | completed | 20 | 202685/99982 | 5,201,785 | 3 | 8 (6/2) |
| 4/2 | r2 | completed | 19 | 185204/75766 | 3,973,504 | 3 | 8 (6/2) |
| 4/2 | r3 | completed | 17 | 164926/71239 | 3,726,876 | 3 | 8 (6/2) |

均值：

- 8/2：calls 14.67，weighted 3,889,098，输出 tokens 73,525；
- 4/2：calls 18.67，weighted 4,300,722，输出 tokens 82,329。

## 初步判断

- 3/3 重复都 4/4 done、最终 pytest exit 0；4/2 并没有因为更低阈值提升
  完成率，反而均值 calls/weighted 更高（historian 3 次 vs 1–2 次）。
- 单次差异仍很大：8/2 的 weighted 从 3,049,183 到 4,563,405，4/2 从
  3,726,876 到 5,201,785；不能把任意一次当精确性能。
- **默认 8/2 继续保持不变**；这只是同一 4 任务项目上的 3 次重复，不是
  T24 完整校准（仍缺更多真实项目、更长任务/压力窗口、2/1 与 16/4 重复）。
- 边界：固定计划、reviewer/gates 关闭、单模型；真实模型实验不入离线门禁。

结果与日志：`results/result-*.json`、`logs/run-*.log`、`run-repeats.sh`。
