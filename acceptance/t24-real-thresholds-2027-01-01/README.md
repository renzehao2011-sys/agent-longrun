# T24 agent-longrun 新阈值对照：8/4、32/4（含既有 16/4）vs 8/2（2027-01-01）

在 agent-longrun `d70e62a316be8ca0edcb8817403f7882d2d5ea48` 的 4 任务
冻结集上，复用 `acceptance/t24-real-threshold/script.py`（真实
deepseek-flash executor/historian、固定计划、冻结测试、reviewer/gates 关闭），
为 8/4、32/4 各补 1 次新阈值采样。8/2 与 16/4 对照使用同快照既有 3 次样本
（`acceptance/t24-real-threshold/` 与
`acceptance/t24-real-repeats-2026-12-31/`）。

## 结果

| 阈值 | 样本 | 完成 | done | calls 均值 | weighted 均值 | archive（comp/live） | historian calls |
|---|---|---|---:|---:|---:|---|---|
| 8/2 | 既有 3 次 | 3/3 | 4/4 | 14.67 | 3,889,098 | 8（1/2） | 2/1/1 |
| 16/4 | 既有 3 次 | 2/3 | 4/4（2 次） | 11.33 | 3,799,401 | 8（0/8） | 0/0/0 |
| 8/4 | 本次 1 次 | 1/1 | 4/4 | 12.00 | 2,467,111 | 8（1/4） | 1 |
| 32/4 | 本次 1 次 | 1/1 | 4/4 | 14.00 | 3,809,648 | 8（0/8） | 0 |

16/4 的 3 次样本中有 1 次 `E_OUTPUT_TRUNCATED` 失败（6 calls / weighted
4,451,232）；8/2 的 3 次都完成。8/4 本次 4/4、12 calls、tokens
169411/45954、weighted 2,467,111；32/4 本次 4/4、14 calls、tokens
219698/71799、weighted 3,809,648。

## 判断与边界

- 在这个 4 任务快照上，16/4 与 32/4 都没有触发 historian（archive 8 条未到
  16），实际上接近同一种“不压缩”策略；16/4 既有一次失败，32/4 本次完成，
  不能用一次样本判断阈值优劣。
- 8/4 这次成本低于 8/2 均值，但只有 1 次样本，且 agent-pap 6 任务的 8/4 是
  2 次 compaction、weighted 3,690,005；两边不一致说明模型/轨迹波动，不能
  据此改默认。
- 8/2 仍是 agent-longrun 上唯一 3/3 全完成且成本均值最低的配置；默认
  historian 8/2 保持不动。`V11-T24-REAL2` 仍缺新真实项目/压力窗口和更多
  新阈值重复。

证据：`results/result-8-4.json`、`results/result-32-4.json`、`logs/`、
`run-thresholds.sh`、`MANIFEST.sha256`；8/2、16/4 对照见上述既有证据目录。
