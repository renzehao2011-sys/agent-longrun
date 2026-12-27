# T24-T7-LONG2：12 任务默认窗口长轨迹（2026-12-27）

在 T24-T7-BASE（8 任务/16 observations）之外补的第二条默认窗口轨迹，
用于观察默认 historian 8/2 在更长任务下的压缩次数与成本。

## 设置

- 12 个固定小任务；每个任务要求先 observe 源文件与测试再修改（真实 executor）。
- 默认 `context_window=None`、`context_budget` 默认值；真实 historian 8/2；
  reviewer/gate 关闭；计划由脚本固定，questioner 返回空。
- runtime 调用真实 `deepseek-flash` executor/historian。

## 结果

- prepare ready；12/12 任务 `ok`；run `completed`。
- archive **23 条** observation：**18 compacted / 5 live / 3 compartments**；
  historian **3 次调用**（1602/3125 tokens）。
- executor 43 calls（71168/16317 tokens）；合计 46 calls、
  tokens in/out **72770/19442**、errors=0。
- 默认窗口下未采集到 per-step pressure 明细；本轮用于 historian 压缩与成本
  采样，不改默认阈值。

## 边界

- 自造小任务、单模型、计划固定、reviewer/gate 关闭；不是项目级真实仓库；
  不宣称 T24 完成或 T15 整体验收。
- 本次 archive 23 条（不是 24 条）：模型对部分 observe 有重复/拒绝，最终以
  实际 archive 状态为准。

证据：`ws/`、`result.json`、`run.log`、`script.py`、`MANIFEST.sha256`。
