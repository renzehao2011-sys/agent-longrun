# T24-T7-PRESSURE：显式小窗口 pressure / reclaim / omitted probe（2026-12-27）

为填补 T24-T7-BASE 中“默认 context_window=None 下 pressure 全 defer”的空白，
本轮用显式小窗口 `context_window=2000`、`context_budget=2000` 做两条受控
真实 executor probe。两者都使用大源文件（每条 observation 约 2932 tokens）
和固定 5/6 任务计划，任务要求先观察源/测试再修改；planner 固定，reviewer/gate
关闭，真实模型只用于 executor/historian。

## historian-on（默认 historian 8/2）

- 5 个任务全部 ok；20 executor calls。
- pressure bands 出现 `defer/execute/force`，后续多为 `force`。
- 默认 historian 在压力下自动压缩：共 **6 次 historian 调用**、
  **6 个 compartment**；当前 10 条 observation 中 8 条 compacted、2 条 live。
- 因为 historian 在每轮先压缩，live 数量没有超过 protection 窗口，未出现
  dropped/reclaim/omitted；`pending_reclaim=[]`。
- 成本：executor 20 calls（71827/6300），historian 6 calls（11144/3768），
  合计 26 calls、82971/10068 tokens，errors=0。

## no-historian（隔离回收路径）

- 6 个任务全部 ok；20 executor calls；`historian_call=None`。
- pressure 同样出现 `defer/execute/force`。
- archive 12 条 observation：**4 条 dropped**（ids 1–4，force 回收触发），
  8 条 live；`pending_reclaim=[5, 6, 7]`（选择窗口 omitted），compartments=0。
- 成本：executor 20 calls（105907/6694），errors=0。

## 结论

- pressure 阈值在显式小窗口下可触发 execute/force；默认 T7（historian 开启）在
  本轨迹下优先发生 historian 压缩，而不是 reclaim/omitted。
- 隔离 historian 后可观察到 force 回收（dropped）与窗口 omitted（pending_reclaim）；
  两条路径都已验证，但这是非默认组合，不能据此改默认。
- 源码文件被故意放大以跨越 protection window；计划固定、reviewer/gate 关闭；
  不是 T24 完成，也不是 T15 整体验收。

证据：`historian-on/`、`no-historian/` 各有 `ws/`、`result.json`、`script.py`、
`run.log`；总清单见 `MANIFEST.sha256`。
