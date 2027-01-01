# T24 agent-pap 新阈值对照：8/4、16/4、32/4 vs 8/2（2027-01-01）

在 agent-pap pre-R2 6 任务快照
`eb61947e9e5f8f43e463c2df494f91ddb077eac0` 上，复用
`acceptance/t24-agent-pap-threshold-2026-12-31/script.py`（真实
deepseek-flash executor/historian、固定计划、冻结测试、reviewer/gates 关闭），
为 8/4、16/4、32/4 各补 1 次新阈值采样；8/2 对照使用同快照的既有 2 次样本。

## 结果

| 阈值 | 样本 | 状态 | done | calls | tokens in/out | weighted | archive entries | compartments | historian calls |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 8/2 | 既有 run1 | completed | 6/6 | 22 | 266196/72812 | 3,906,796 | 13 | 1 | 1 |
| 8/2 | 既有 run2 | completed | 6/6 | 18 | 214596/49796 | 2,704,396 | 13 | 1 | 1 |
| 8/4 | 本次 | completed | 6/6 | 23 | 271805/68364 | 3,690,005 | 12 | 2 | 2 |
| 16/4 | 本次 | completed | 6/6 | 15 | 196999/50247 | 2,709,349 | 12 | 0 | 0 |
| 32/4 | 本次 | completed | 6/6 | 22 | 306403/79049 | 4,258,853 | 12 | 0 | 0 |

全部样本最终 pytest exit 0、tokens errors=0。8/2 两次均值：20.0 calls、
240396/61304 tokens、weighted 3,305,596。

## 观察

- 四个阈值在这个 6 任务快照上都能完成；新阈值各只有 1 次样本，不能据此改
  默认。
- 8/4 触发 2 次 historian compaction（keep=4 的组合在这组轨迹上反而比 8/2
  多压了 1 次），成本高于 8/2 两次均值。
- 16/4 与 32/4 在本快照上都没有触发 historian（archive entries 未达到 16）；
  两者实际上接近同一种“不压缩”策略，但仍分别得到 2,709,349 与 4,258,853
  的 weighted，说明模型/执行波动不能忽略。16/4 是后续值得重复的候选，但
  n=1 不能证明它优于 8/2。
- 8/2 仍是唯一有 2 次样本且两次都低成本的基线；**默认 historian 8/2 不变**。

## 边界

- 同一 agent-pap 6 任务快照、固定计划、真实模型；不是新的真实项目/独立任务
  集，也不是长轨迹压力窗口。`V11-T24-REAL2` 仍未完成。
- 新阈值 n=1，不能用单次结果宣称 16/4 或 32/4 更优；需要更多重复和更大
  archive 的轨迹才能区分 16/4 与 32/4。

证据：`results/result-*.json`、`logs/`、`run-thresholds.sh`、
`MANIFEST.sha256`。
