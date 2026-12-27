# T24-T7-BASE：T7 historian/pressure 默认参数基线（2026-12-27）

这是 T24 长期校准的第一条**受控真实执行轨迹**，目标不是完成 T24，而是用
默认参数采样 T7 的行为和成本。

## 设置

- 临时仓库：8 个独立小模块 + 8 个测试；固定 8 任务计划（计划由脚本给定，
  questioner/clarify 为空，planner 不调用真实模型）。
- 每个任务的标题明确要求先 `need: observe src/mod_i.py` 与
  `need: observe tests/test_mod_i.py`，再修改源文件。
- 真实模型：`deepseek-flash`；executor 与 historian 的真实调用均记入
  `cost.jsonl`。
- 使用默认参数：`historian_min_entries=8`、`historian_keep_entries=2`、
  `context_budget=32000`、`context_window=None`（pressure 用默认假设窗口
  128k）；reviewer 关闭、gate manifest 为空（本采样只测 T7）。

## 结果

- 8/8 任务 `ok`，run `completed`；archive 共 16 条 observation。
- **historian 默认按条目数触发**：T4（8 条 live）第一次压缩 6 条为 1 个
  compartment；T7（再 8 条 live）第二次压缩 6 条为第 2 个 compartment。
  最终 12 条 `compacted`、4 条 `live`、2 个 compartment。
- **pressure 全部为 `defer`**：默认假定窗口 128k 下，本轮小任务没有达到
  execute/force 阈值；没有回收/omitted。要采样 pressure 阈值，需要另做
  大上下文或显式小窗口 probe，不能据此说压力机制“没接”。
- 成本：executor 32 calls（tokens in/out 45041/9792），historian 2 calls
  （1068/2356）；合计 34 calls（46109/12148），errors=0；总耗时约 76s。
- 模型在每步多次重复 observation，触发过 `observe_refused`；没有影响任务
  完成（同一目标最多 observe 2 次的保护生效）。

## 结论与边界

- 默认 historian（8/2）在这类 8 步真实轨迹上能按预期压缩，historian 成本
  单独记账且可复算；不需要立刻改默认阈值。
- 本轮 pressure/回收/omitted 没有真实触发（默认窗口太大），T24 仍需补一条
  pressure probe 的数据；本轮不据此改参数。
- 固定计划、关闭 reviewer/gate 是受控采样，不代表完整 T15 长任务验收。

证据：`ws/`（plan、events、context.archive.json、cost.jsonl、run.log）、
`result.json`、`script.py`、`run.log`、`MANIFEST.sha256`。
