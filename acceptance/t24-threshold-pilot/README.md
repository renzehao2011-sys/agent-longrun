# T24 historian 阈值校准 pilot（2026-12-29）

## 设置

在 12 任务长轨迹上比较 historian 计数阈值：

- 基线：`8/2`（来自 `acceptance/t24-t7-long2/`，默认设置）；
- 本次：`4/2`、`2/1`（同一 12 任务脚本、真实 `deepseek-flash`）。

每项任务仍要求先 observe 源/测试再修复，全部真实 executor。

## 结果

| 配置 | done | archive entries | compartments | compacted/live | historian calls | total calls | tokens in/out |
|---|---:|---:|---:|---:|---:|---:|---:|
| 8/2 基线 | 12/12 | 23 | 3 | 18/5 | 3 | 46 | 72770 / 19442 |
| 4/2 | 12/12 | 24 | 11 | 22/2 | 11 | 59 | 122811 / 25296 |
| 2/1 | 12/12 | 37 | 27 | 36/1 | 27 | 78 | 189440 / 39129 |
| 16/4 | 12/12 | 24 | 1 | 12/12 | 1 | 55 | 61680 / 30284 |

## 初步结论

- 在这条 12 任务轨迹上，降低 historian 阈值（更频繁压缩）没有提升完成率
  （三者均 12/12），但 historian calls、总 calls 和 token 都显著上升；
- 默认 `8/2` 与 `16/4` 总 tokens 接近（92212 vs 91964），但 `16/4`
  executor calls 更多（55 vs 46）、只做 1 次压缩并保留 live 12 条；暂不
  提高或降低默认阈值；
- 这只是**受控合成 12 任务轨迹**的初步阈值 pilot，不是真实项目阈值校准：
  还要在更长的真实项目轨迹/真实压力窗口下验证，并检查上下文省略/reclaim
  对任务质量的影响；更高阈值/小窗口压力参数尚未测。

复算：`script.py`、`result.json`、`run.log`；8/2 基线见
`acceptance/t24-t7-long2/result.json`。
