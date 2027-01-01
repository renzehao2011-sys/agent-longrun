# T24 agent-pap 阈值重复采样（2027-01-01）

在既有 `acceptance/t24-agent-pap-threshold-2026-12-31/` 的 agent-pap
pre-R2 6 任务快照（`eb61947e9e5f8f43e463c2df494f91ddb077eac0`）上，用同一
固定计划和冻结测试，追加每组阈值的第 2 次真实 `deepseek-flash` 采样。
本轮用 `run-repeats.sh` 复用既有 `script.py`，只新增：

- `8-2-repeat2`：historian min_entries=8 / keep_entries=2；
- `4-2-repeat2`：historian min_entries=4 / keep_entries=2。

## 结果

| 阈值 | 样本 | 状态 | done | calls | tokens in/out | weighted | archive entries | compartments | historian calls |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 8/2 | run1（2026-12-31） | completed | 6/6 | 22 | 266196/72812 | 3,906,796 | 13 | 1 | 1 |
| 8/2 | run2（本包） | completed | 6/6 | 18 | 214596/49796 | 2,704,396 | 13 | 1 | 1 |
| 4/2 | run1（2026-12-31） | completed | 6/6 | 27 | 288136/119479 | 6,262,086 | 13 | 4 | 4 |
| 4/2 | run2（本包） | completed | 6/6 | 22 | 228823/60919 | 3,274,773 | 13 | 4 | 4 |

两次采样均 6/6 done、最终 pytest 0、tokens errors=0。均值：

- 8/2：20.0 calls、240396/61304 tokens、weighted 3,305,596；
- 4/2：24.5 calls、258479.5/90199 tokens、weighted 4,768,429.5。

## 判断与边界

- 两个样本上都维持方向：8/2 比 4/2 少 historian 调用、总 calls 和 weighted
  成本，且两组都 6/6 done；没有证据支持降低阈值，**默认 8/2 保持不动**。
- 这是同一 agent-pap 6 任务快照的重复采样，n=2/阈值，仍不是大样本；本轮没有
  增加新的真实项目/独立任务集，也没有补 2/1、16/4 的 agent-pap 重复，因此
  `V11-T24-REAL2` 保持进行中，不宣称 T24 完成。
- 真实模型实验不进入离线门禁；脚本与冻结测试来自
  `acceptance/t24-agent-pap-threshold-2026-12-31/`，本包记录运行脚本、结果
  与日志。

证据：`results/result-8-2-repeat2.json`、`results/result-4-2-repeat2.json`、
`logs/`、`run-repeats.sh`、`MANIFEST.sha256`。
