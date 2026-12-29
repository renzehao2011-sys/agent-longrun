# T24 真实阈值校准（agent-longrun 快照 4 任务，2026-12-30）

## 设置

- 目标仓库：agent-longrun 快照 `d70e62a`（与
  `acceptance/t15-agent-longrun-long/` 的 long4 同一任务集）。
- 任务：4 个真实修复任务（worker 方法/常量替换、llm 响应/密钥/传输、
  protocol 提示、executor 源码节选标记）；参考测试冻结在 `frozen-tests/`
  （来自 long4 时点，避免后续测试变化混入阈值比较）。
- 运行：真实 `deepseek-flash` executor + historian；`max_turns=12`；
  每个阈值 1 次（模型随机性仍在）。
- 对比配置：`8/2`（默认）、`4/2`、`2/1`、`16/4`。

## 结果

| 阈值 min/keep | 状态 | done | archive entries | compartments | compacted/live | historian calls | total calls | tokens in/out | weighted_tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 8/2 | completed | 4/4 | 8 | 1 | 6/2 | 2 | 16 | 233655 / 76421 | 4,054,705 |
| 4/2 | completed | 4/4 | 8 | 3 | 6/2 | 3 | 20 | 202685 / 99982 | 5,201,785 |
| 2/1 | failed (T2 `E_OUTPUT_TRUNCATED`) | 1/4 | 6 | 4 | 5/1 | 5 | 20 | 178111 / 142724 | 7,314,311 |
| 16/4 | completed | 4/4 | 8 | 0 | 0/8 | 0 | 15 | 236546 / 82292 | 4,351,146 |

## 判断

- 在这条真实 4 任务轨迹上，**默认 8/2 仍是完成率与输出加权成本综合最好的
  配置**：4/4 done、weighted 4,054,705；降低到 4/2 虽然也完成，但 historian
  3 次、总 calls 20、weighted 5,201,785；降到 2/1 时 T2 反复重观察/截断，
  最终 `E_OUTPUT_TRUNCATED`，weighted 7,314,311；提高到 16/4 不触发任何压缩，
  4/4 done 但 weighted 4,351,146、略高于 8/2。
- 决策：**默认 8/2 保持不动**。这是真实项目轨迹上的第一组阈值数据，和
  `acceptance/t24-threshold-pilot/` 的合成 12 任务结论一致。
- 附加真实项目观察：agent-pap pre-R2 6 任务长轨迹
  （`acceptance/t15-agent-pap-long/attempts/attempt12-6task-completed-final/`）
  在默认 8/2 下 1 次 historian、archive 13 条（8 compacted/5 live/1
  compartment）、6/6 done、54 tests passed。
- 边界：每个阈值只跑 1 次、4 任务、模型随机性导致单次数字不可当精确
  性能；4/2 与 8/2 均完成，不能断言 8/2 在所有任务上严格最优；未测更大
  真实项目与压力窗口组合。真实模型实验不进入离线门禁。

## 复算

```bash
cd /root/workspace/pap-longrun
python3 acceptance/t24-real-threshold/script.py 8-2 8 2
python3 acceptance/t24-real-threshold/script.py 4-2 4 2
python3 acceptance/t24-real-threshold/script.py 2-1 2 1
python3 acceptance/t24-real-threshold/script.py 16-4 16 4
```

脚本依赖本地 `/root/workspace/pap-longrun` 的 `d70e62a` 快照和
`frozen-tests/`；每次会重建 `/tmp/t24-real-<label>`。
