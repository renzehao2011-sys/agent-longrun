# T29 v_lean 槽审计（2026-12-22）

> **后续状态（2026-12-27）**：用户批准后，生产 executor 的默认 system 已改为
> `executor_role`（见 `EXECUTOR_SYSTEM_2026-12-27.md`）；`v_lean` 仍保留为
> 686B 冻结 legacy 槽，可显式复现/对照。本文件保留当时审计结论。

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
   2/6。`v_lean` 槽文本曾写“705B，3/3”，与 686B 快照不一致；2026-12-22
   第二轮已等字节改写（仍 686B），快照随之重建。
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

## 2026-12-22 深审：证据链与当前 runner 对照

> 详细记录在 agent-pap `docs/EARLY_OPTIMIZATION_AUDIT.md`；默认 system 字节仍未改。

- `fix_probe` 的 V2（去 ENVELOPE+TOOLS）与 V3（只留 CONTROL LAW+SLOT）
  都是 705B 且**逐字节相同**（v_simple 无 CONTEXT PACK）。旧文档写成
  V2 2/3 → V3 3/3 的递进，实际差异只能来自模型波动；而且这两格用的都是
  v_simple 的槽体，**当前 686B v_lean 从未在这批条件里测过**。
- `protocol/v1.yaml` 的 v_lean 槽正文曾写“705B，3/3”，2026-12-22 第二轮
  用等字节中文表述替换为“单轮对照支持精简； 信封由调用方补，代价是每轮少
  一份结构化收尾。”，v_lean 仍 686B，`snapshots/system_sha256.json` 已重建；
  `PARAM_DECISION_FUNCTIONS.md` / `HANDOFF.md` 的旧数字也已改。
- 预注册并跑了当前 `runner.drive` 对照（agent-pap
  `experiments/v_lean_runner_review.py`，结果
  `experiments/results/v_lean_runner_review.json`；deepseek-flash，3 个数值
  任务 ×5 次，预算 5000，最多 6 轮）：
  - `v_lean + run_task.HINT`：15/15，19 次调用，tokens_out 18761；
  - `v_simple + 同 HINT`：15/15，15 次调用，tokens_out 12348；
  - `v_simple` 无 HINT：5/15，98 次调用（10 次 E_MAX_TURNS）；
  - `v_lean` 无 HINT：0/15，全部 E_UNPARSABLE（15 次格式错重试）。
  （HINT 补 META 七行模板后重跑；首次 precheck 结果见 ERR-055，不作当前结论。）
- 结论边界：当前生产路径 v_lean+HINT 在这批简单任务上可用，**没有复现**
  “v_lean 必导致格式错”的担忧；但 v_simple+HINT 也 15/15 且 token 更低，
  所以这批数据不支持“v_lean 明显更优”，也不支持“完整 system 一定有害”。
  关键发现是 **user 末尾 HINT 是强混杂因素**：R5 的单轮结论不能外推到
  当前 runner；之后比较 system 槽位必须固定并报告 HINT 条件。另：v_lean+HINT 的
  HINT 原来没有 META 七行模板，旧 parse 放行直到接入 E.check 后才暴露（ERR-055），
  现在 HINT 已嵌入 literal_template。
- 默认槽继续保留 v_lean；不凭 n=3 简单任务改默认。槽正文旧数字已修（未改
  字节数）。待做：在更难任务/更大 n 上固定 HINT 重跑。
