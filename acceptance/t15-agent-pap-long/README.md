# Agent-pap 真实项目扩展长轨迹尝试（2026-12-29）

## 目的

在已通过 14 tests 的 R2 2 任务基线（`acceptance/t15-r2-agent-pap/`）上，
尝试把 **agent-pap pre-R2 快照** 的 4 个真实任务连成更长轨迹，用于
T24/T15 真实项目观察：

1. `pap/select_tools.py`：CORE_TOOLS + `select_with_core`
2. `experiments/tool_prune.py`：三条件复核 helper/main
3. `pap/executor.py`：mandate allowlist
4. `pap/compiler.py`：compiler risk/intent bug fixes

## 结果：三次均失败

- 尝试 1：T1/T2 done；T3 重复 observe，`E_MAX_TURNS`；archive 7 entries；
  16 calls、182546/48923；4 个测试失败。
- 尝试 2：T1/T2 done；T3 `E_OBSERVE_LOOP`；archive 6 entries；
  18 calls、200824/19451；4 个测试失败。
- 尝试 3：T1 done；T2 `E_OBSERVE_LOOP`；archive 4 entries；
  11 calls、96501/25984；8 个测试失败。

目标工作区在 `/tmp`，不修改 agent-pap 原仓；每项实现/验证结果见 attempts/。

## 判断

- R2 2 任务基线可完成；一旦扩展到 T27/compiler 等真实任务，T15 会在
  observe/格式重试处卡住，不能稳定完成 4 任务真实轨迹；
- 这是当前真实项目长程能力的一个失败基线，不是 T24 阈值数据；
- 下一步不应继续用合成长轨迹外推 T24；先分析并修复 T15 的 observe-loop/
  长任务稳定性，或给每个真实任务更小、更明确的修改指令。

复算：`attempts/`（每次含 result/run.log/script）。
