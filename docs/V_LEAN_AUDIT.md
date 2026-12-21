# T29 v_lean 槽审计（2026-12-22）

> 范围：只读审计 + 修正证据/脚本的明显错误。**不改 v_lean 默认槽、不改
> system 字节、不把怀疑当结论。** 真实模型对照尚未做，留给后续预注册实验。

## 当前快照

`python3 -c "from pap import build_system as B; ..."` 在 agent-pap
`95832d7` 上实测：

| slot | bytes | 含 `# ENVELOPE` / `# TOOLS` 段 |
|---|---:|---|
| v_lean | 686 | 否 / 否 |
| v_simple | 2100 | 是 / 是 |
| v_project | 1943 | 是 / 是 |
| v_rich | 3761 | 是 / 是 |
| v_agent | 2134 | 是 / 是 |
| v_rescue | 1996 | 是 / 是 |

`build_system()` 默认仍为 `v_lean`；`tests/test_lean_slot.py` 守护默认、无
ENVELOPE/TOOLS 段、控制律仍在、<1000B；`tests/test_system_sections.py` 锁
686B。

## R5 旧证据的真实口径

| 文件 | 样本 | 真实汇总 | 能说明什么 / 不能说明什么 |
|---|---|---|---|
| `ablation.json` | 3 任务 ×2 次 ×4 格，deepseek-flash，预算 5000，单轮裸调用 | S0U0 6/6、S0U1 6/6、S1U0 0/6、S1U1 1/6 | 说明 v_simple system 单轮“出码/PASS”被压下；不能测 runner 多轮信封合规 |
| `fix_probe.json` | 3 任务 ×1 次 ×4 变体 | V0 0/3、V1 1/3、V2 2/3、V3 3/3（V3 是 705B 的 v_simple 切段） | 说明单轮出码随段切除回升；不是当前 686B v_lean 的实际 runner 对照 |
| `crossdomain.json` | 6 任务 ×1 次，coupon 域 | v_lean 2/6、v_simple 0/6 | 跨域只证明有限任务上的方向；**不是 3/3** |

`fix_probe.py` 使用 `ab._call(system, task, ...)` 直接单轮调用：没有当前
runner、没有 `build_user`、没有 T15 适配器追加的 `HINT`；它测的是“单轮能否
写出可应用代码”，不是“多轮协议/ENVELOPE 能否跑通”。

## 发现

1. **测量前提不一致（主要问题）**：R5 的“v_lean 最优”建立在单轮、裸
   user（或单独 build_user）的代码产出上；当前 T15/T9 使用 runner 多轮循环，
   且 v_lean 不携带 ENVELOPE 模板，需要调用方在 user 末尾追加 HINT。
   R5 没有测过这个真实路径，因此不能把 T15 的 `E_UNPARSABLE` 归因给 v_lean，
   也不能用 R5 证明当前 v_lean 默认在 T15 上是最优。
2. **旧数字漂移**：`fix_probe` 的 V3 是 705B，而当前 v_lean 是 686B；
   `crossdomain.py` 的 docstring 曾写 `v_lean 686B 3/3`，但归档结果实际是
   2/6。`v_lean` 槽文本自身仍写“705B，3/3”，与 686B 快照不一致。
3. **证据可复现路径错误**：`fix_probe.py`/`ablation.py`/`crossdomain.py` 原来
   写 `ROOT/<结果>.json`（仓库根），但归档证据在 `experiments/results/`；
   已把输出路径修到 `experiments/results/`，并同步修正上述 stale 宣称。
4. **默认槽不能据此改**：现有证据支持的是“某些单轮任务上，去掉 ENVELOPE/
   TOOLS 段后出码率更高”，不支持“当前长程 runner 下 v_lean 全部最佳”。
   v_lean 也没有被证明是错的；它是**证据覆盖不足**，不是已判错。

## 本轮已改

- `experiments/fix_probe.py`：结果写到 `experiments/results/fix_probe.json`；
  V0 标注改为 fix_probe 的 0/3（与 ablation 0/6 区分）。
- `experiments/ablation.py`：结果写到 `experiments/results/ablation.json`；
  裸 system 数字改为当前归档的 6/6（旧 15/15 另注）。
- `experiments/crossdomain.py`：结果写到 `experiments/results/crossdomain.json`；
  docstring 的 v_lean 改成 2/6，并明确它是单轮出码测量、不能外推到 T15。
- **未改**：`protocol/v1.yaml` 的 v_lean 文本和字节、默认 slot、系统字节固化
  测试。任何默认改动都要等下面预注册对照。

## 下一步（T29 收尾前必须做）

- 预注册一个当前 runner 的真实对照：同一批任务、同一模型/预算，比较
  `v_lean+HINT` vs `v_simple`（以及是否保留 TOOLS 段的 factor）；每个条件
  至少 5 次，记录 `PASS`、`E_UNPARSABLE`、轮次、token；不要把单轮出码率当作
  runner 成功率。
- 然后才能决定是否调整默认槽；当前结论：**保持 v_lean，但标注其证据适用
  范围，不把它当作已全面验证的默认。**
