# T31-d 自有核心设计（已完成离线版，2026-12-26）

> 目标：用 agent-longrun 自己的协议/LLM/executor/runner/verify 替换 T15
> 默认执行路径对 `vendor/agent-pap` 的依赖。离线门禁通过后已切换默认并移除
> vendor 快照与旧 backend；原 agent-pap 仓库/历史 commit 仍可作外部参考。
> T31-c5 的 legacy 结论见 `REVIEW_LEGACY_ANALYSIS.md`。
> 约束：不改 accepted A/B/C 夹具（`acceptance/runs/{a,b,c}` 的任务数据）；
> 不改 `v_lean`/默认 system 字节；不宣称 T9/T7 接线、T15 R2、T19/T20 验收通过。

> **后续变更（2026-12-27）**：用户批准调整 `v_lean`/默认 system；生产
> executor 默认改为 `executor_role` 角色 system，`v_lean` 保留为 686B
> legacy 槽。见 `EXECUTOR_SYSTEM_2026-12-27.md`；其余 T31-d 结论不变。

## 模块与所有权

新增 `core/`（本仓自有，不 import `pap`/`agent_pap`）：

| 模块 | 职责 |
|---|---|
| `core/protocol.py` | 自有模型输出协议：三区信封解析/校验、DELTA 行动语法、错误分类、协议提示词 |
| `core/system.py` | 自有 system 构造：默认 `v_lean` 字节不变；读取本仓 `protocol/v1.yaml` |
| `core/llm.py` | 独立 OpenAI 兼容 HTTP 调用、重试/错误分类、usage、离线 stub、密钥检查 |
| `core/worker.py` | 工作区执行器：observe/act/replace_function/set_docstring/JSON set/verify；路径与 allowlist/denylist |
| `core/runner.py` | 多轮闭环：调模型 → 解析协议 → 观察/改文件 → verify → 回填失败；轮次/重试上限与 token 累计 |
| `core/executor.py` | T15 `StepRequest` → 自有 runner → `StepOutcome`；pre/post 快照、changed_paths、evidence |
| `protocol/v1.yaml` | 从当前快照复制的协议文本；`v_lean` 字节与哈希固定（见下） |

`planner_adapter.py`、`reviewer_adapter.py`、`t15_runtime.py` 的默认模型调用
也切到 `core.llm`。`workflow/` 的 T9/T7 是独立包，继续保留。
T31-d5 已移除 `vendor/agent-pap`、`agent_pap.py`、`agent_pap_executor.py`
和旧 `tools/qfp.py`；`tests/test_vendor_independence.py` 防止再引入。

## T31-d-o1：自有输出协议

**决定**：保留三区信封（META / DELTA / NOTE）作为线格式，但**不继承旧 META
七行**；自有协议只要求 META 一行 `s`，其余字段由执行结果产生而不是让模型
自报。保留三区的原因：`v_lean` 系统字节禁止改动且本身不含格式说明，T29 的
当前 runner 对照显示 `v_lean + HINT` 可用、无 HINT 时 0/15；重写协议格式会
改变 HINT 且没有当前 runner 证据。旧字段 `conf/next/intent/tokens_used/verify/
artifacts` 和报告四键不进入新协议（它们不是 T15 执行所需，token 由 provider
usage 记账，verify 由真实测试判定）。

线格式（每轮一条回复，代码块放在 NOTE 之后，不属于 NOTE）：

```text
=== META ===
s: ok
=== DELTA ===
- mut: src/a.py#/f
=== NOTE ===
<=120 chars, may be empty
```python
def f():
    ...
```
```

- `s`：`ok | partial | fail | need`。`ok/partial` 必须至少有一个行动；`fail/need`
  可无行动，runner 以 `E_MODEL_FAIL`/`E_MODEL_NEED` 结束并带上 NOTE。
- DELTA 支持的行动：
  - `- mut: <path>#/<func>`：替换/新增函数；代码块放该函数完整源码。
  - `- mut: <path>#/<func>.__doc__`：只换 docstring；代码块放 docstring 文本。
  - `- mut: <path>#/<json-pointer> set <json>`：只支持 `.json/.yaml/.yml` 配置。
  - `- replace: <path>`：整文件替换；代码块放完整文件（大文件默认拒绝，须用函数级 mut）。
  - `- need: observe <path>`：请求观察，执行体代跑后回填；同一 target 默认最多 2 次。
- 错误码保持明确分类：`E_UNPARSABLE`、`E_ACTION_CHANNEL`（输出 tool_call/函数
  调用标记）、`E_EMPTY_DELTA`、`E_BAD_MUT`、`E_OBSERVE_LOOP`、`E_MAX_TURNS`、
  `E_BAD_SOURCE`、`E_NO_DIFF`、`E_NOT_ALLOWED`、`E_BIG_REWRITE`、`E_MODEL_FAIL`、
  `E_MODEL_NEED`、`E_BAD_JSON`、`E_NO_TARGET`、`E_OUTPUT_TRUNCATED`。
- 格式错给明确回填并可重试（默认最多 2 次）；不自称 verify 结果，真实结果由
  executor 跑测试决定；`E_EMPTY_OK` 改为 `E_EMPTY_DELTA`/`E_MODEL_FAIL` 语义。
- 输出截断：模型在 reasoning 上耗尽 `max_tokens` 时，provider 的
  `finish_reason=length` 与 `reasoning_tokens` 会带回来；runner 将该响应视为
  `truncated`（不执行其中的半截动作），回填截断原因并提高下一次调用预算后重试
  （默认最多重试 2 次、预算 8000→16000→24000；仍截断则
  `E_OUTPUT_TRUNCATED`）。默认单任务轮次 `max_turns=12`；格式重试 2 次。
- 协议细节：解析分区头时忽略 fenced code 块内的 `=== META/DELTA/NOTE ===`
  文本；容忍相邻重复的分区头；NOTE 后的代码块不再污染 NOTE。
- 继承的保护原则（不是旧实现）：`v_lean` 系统字节不变；路径必须逐字匹配；
  不把模型自报 token 入账；verify 不认模型自称；NOTE 超限不算通过。

## T31-d-o2：T15 真正需要的能力

- **路径范围/allowlist**：T15 任务显式给出 `paths`（目标文件），`--allow-path`
  显式扩展；新 executor 的有效可写范围 = `paths ∪ allow_paths`（路径参数仍须
  仓库内相对路径，禁止 `..`/绝对路径；denylist 优先，见 `core.worker`）。
  这与 T27 的“显式扩展、默认不放开、denylist 优先”一致；不再用旧协议全局
  allowlist 打包所有 `src/tests/docs` 可写（避免测试被默认放开）。
- **观察**：`need: observe` → sha/行数/锚点或（第二次/`detail`）全文；只读、
  不越出 root，denylist 文件拒绝观察。观察内容在下一轮 prompt 里以
  `context_entries` 明示（已读，不要重复 observe）；同一 target 多次观察被拒时
  回填全部被拒目标；超过 `BIG_FILE_LINES` 的可写文件会标进 `no_replace`，提示
  改用函数/变量级 mut。
- **改文件/新增函数**：整文件替换、函数替换、新增函数、docstring-only、JSON
  pointer set；支持类内方法（接受模型给出的缩进源码，`Class.method` 目标）
  与已存在的模块级/类级常量赋值替换；AST 校验、签名检查
  （`allow_signature_change` 显式参数，不由关键词推断）。
- **测试选择**：支持多测试文件集合；全部任务 verify/done_when/title 中提到的
  测试都运行（ERR-048/042）；显式 `test_path(s)` 与任务 verify 冲突时报错；
  结果记录实际跑过的测试集合。
- **verify 反馈**：pytest 失败摘要（FAILED/ERROR/E 行）回填给下一轮；不只看
  “失败了几条”。verify 通过但净改动为空 → `E_NO_DIFF`，不得 ok。
- **任务输入**：预置的当前目标文件内容超过节选上限时标注
  （节选；完整内容用 `need: observe <path>`）；超过大文件阈值的可写文件在
  prompt 中列入 `no_replace`。
- **失败重试**：格式错、坏源码、空转分别计数；总模型调用数/观察次数/重试次数
  都有硬上限（runner 参数显式可配，默认值固定并测试）。
- **成本记账**：每轮 usage 来自 LLM 返回，runner 累计；T15 的 `tracked_call`
  仍负责 ledger；不猜 token。
- **context/审查回调**：T15 driver 在 executor 之后跑 gate 和 O4 审查；
  executor 返回 evidence + pre/post 快照；T7 ContextArchive/pressure/historian
  已在 T31-b1/b4 接入（core/context_bridge + archive 持久化 + historian 成本）。
- **pre/post 快照**：对可写范围内的文件（含显式 allow_paths 展开出的现有文件）
  取前/后字节；changed_paths 由字节比较得出，不依赖模型自报的 target。

## T31-d-o3：去掉旧 compiler 推断

- 新 executor **不再调用** `pap.compiler.compile_intent`，不按中文关键词推断
  intent/risk/L2，不生成旧 IR/mandate。
- `paths`/`test_paths` 由显式参数给出；缺省时只用**简单本地规则**：从
  `task.title`/`done_when` 中抽取已存在的文件路径（测试文件不作为默认可写目标）。
  找不到路径或测试时显式报错，不静默猜。
- 风险分类不靠关键词：文件执行器只做 allowlist 内的可回滚文本写入，无删除/
  对外发送/支付动作；这些动作不在 v1 executor 能力内（需要时另立 L2 设计）。
- 函数签名变更由调用方显式 `allow_signature_change` 决定（默认 False），
  不继承旧 runner 的“参数/签名”关键词启发式；T15 runtime/CLI 已暴露
  `allow_signature_change`/`--allow-signature-change`。

## T31-d-o4：独立 LLM wrapper 与成本

- `core.llm.call(model, system, user, max_tokens)`，不 import `pap.llm`；
  只用标准库 `urllib`，不复用 vendor 的 protocol/quirks 模块。
- 配置：优先 `AGENT_LONGRUN_BASE_URL`/`AGENT_LONGRUN_API_KEY`/
  `AGENT_LONGRUN_MODEL_ID`，兼容旧 `PAP_BASE_URL`/`PAP_API_KEY`/`PAP_MODEL_ID`；
  env 文件入口保持现有 `t15_runtime.load_env_file`（默认仍读旧路径，另支持新变量）。
- 请求：`system`/`user`/`max_tokens`/`temperature`（默认 0，可 env 覆盖）；
  超时、重试次数显式；传输/429/5xx 重试，401/400 等不重试；
  错误抛自有异常并保留 provider 错误信息，不 `SystemExit` 直接杀进程。
- usage：`tokens_in/tokens_out/hit_rate/cached/finish_reason/reasoning_tokens`
  全部来自 provider 响应；分块读取中断等 `http.client.HTTPException` 归为可
  重试传输错误；
  offline 默认仍可配置（与旧 `PAP_OFFLINE` 兼容），stub 不伪造“成功改代码”。
- 密钥保护：发送前检查 system/user 不含当前配置 key 或 token-shaped
  `sk-…`/`Bearer …` 明文；按 token 边界/长度匹配，避免把 `task-input`、
  测试夹具短串等误报；不把 key 写入 prompt/ledger/日志；不做旧的全盘扫描，
  只做发送内容检查。
- 成本记账由 `cost_ledger.tracked_call` 继续包装；新增测试覆盖 provider usage、
  失败记录、离线 stub、错误分类。

## T31-d-o5：executor/runner/verify 的明确规则

- **多测试**：verify 列表来自任务文本中的测试路径（全部）或显式参数；
  全部运行，失败摘要返回；不得静默只取第一个（ERR-048）。
- **新增函数**：`replace_function` 在目标函数缺失时追加；但代码块必须有匹配
  的 `def <目标名>`，改名/删函数/改签名按显式规则拒绝或报错。
- **格式错误**：`E_UNPARSABLE`/`E_ACTION_CHANNEL`/`E_EMPTY_DELTA` 有上限重试并
  回填具体错误；不把格式错当成功。
- **循环上限**：总模型调用上限、同一 observe target 次数、坏源码重试、空转
  连续次数、最大轮次都显式；超限返回带错误码的 FAIL。
- **source pre/post 快照**：executor 在运行前/后拍可写路径字节；changed_paths
  由真实差异计算；无净改动不能 ok（ERR-048）。
- **测试防篡改**：默认可写范围不含测试文件（任务 `paths`/`allow_paths` 要显式
  包含才能写）；golden runner 重写后继续接 `golden.guard` 测试篡改守卫。

## T31-d-o6：fixtures 归属

- `golden/cases/` 本仓已有 26 条金标数据；`acceptance/runs/reproduce_initial.py`
  已改为读本仓 `golden/cases`（A/B 用 g21..g26），C 仍用本仓
  `acceptance/real/tests/test_mod_3_before.py` 与内嵌 broken；
  修改该脚本/README 后重算 `acceptance/runs/MANIFEST.sha256`。
- accepted A/B/C 的任务数据（plan/events/reviews/src/tests/task.txt/gates.yaml）
  不改；只改重建脚本/说明等元数据并同步 manifest。
- `golden/run.py`/`golden/repeat.py` 已重写为基于 `core/` 的 runner；
  `golden/guard.py` 保留并补本仓测试。
- `acceptance/real/` 与 `golden/cases/` 保持既有用途；不互相替换。
- 旧 vendor QFP/golden runner 测试只迁移思路，不迁旧核心依赖。

## T31-d-o7：切换顺序（已执行）

1. 实现 `core/` 自有协议/LLM/worker/runner/executor 与离线测试；旧 backend
   在切换前保留作对照。
2. 将 `t15_runtime.build_t15_runtime` 默认 executor/模型调用切到 `core`。
3. `planner_adapter.py`/`reviewer_adapter.py`/`t15_runtime.py` 默认模型调用
   切到 `core.llm`。
4. 离线门禁 `./run.sh` 全绿后，把 `reproduce_initial.py` 改为读本仓
   `golden/cases` 并重算 accepted manifest；accepted A/B/C 任务数据未改。
5. 离线门禁再次全绿后移除 `vendor/agent-pap`、legacy backend 与旧
   `tools/qfp.py`，并新增 vendor 独立性守卫测试。

## 新核心真实模型 smoke 与多轮验证（2026-12-26）

在切换后的自有 `core/` 上，用 `deepseek-flash` / `v_lean` / `reviewer=auto` /
`review_mode=milestone` 对 A/B/C 同题做了真实模型复跑：

- A：30 tests passed，O4 PROCEED，0 findings，12 calls / 35544+17899 tokens；
- B：56 tests passed，O4 PROCEED，1 条已知 `peak_surcharge` minor
  （旧 T15-F3 口径），7 calls / 19001+5796 tokens；
- C：6 tests passed，O4 PROCEED，0 findings，7 calls / 8600+3785 tokens；
- 三条均 exit 0，测试文件未被修改；A 的 T3 实际走了 observe /
  bad_source_retry / fmt_error 回填后 PASS。

原始证据固定在 `acceptance/t31d_smoke/`（含 MANIFEST、plan/reviews/cost/
source.history 与 README）；**不覆盖** `acceptance/runs/{a,b,c}` 的旧 backend
accepted 夹具。这是同题 smoke/复跑证据，仍不宣称 T15 整体验收或 T20/T19 通过。

随后用同设置又跑了 A/B/C 第 2、3 轮，并把证据固定在
`acceptance/t31d_validation/`（含 MANIFEST、每轮 plan/reviews/cost/
source.history、两轮 summary 与 README）：

- 三轮合计：A/B/C 每轮均 30/56/6 passed，9/9 O4 PROCEED，
  exit 0，测试文件未修改；共 73 次执行调用、tokens in/out
  175275/57773，账本 0 errors；
- 人工核验 9 份 O4 报告：8 份 0 findings，唯一 finding 是第 1 轮 B 的
  已知 `peak_surcharge` minor；无新增审查失败/人工升级；
- 重写后的 golden runner 也用真实模型验证：g01 ×3 全过，
  p1=1.00 / P3=1.00（证据在 `acceptance/t31d_validation/golden-g01/`）。

这仍只是同一批简单任务、单一模型的三轮复跑，不替代 T15 整体长程验收。

## 接线后真实模型 smoke（2026-12-26）

T31-a1..a3（执行期 clarify/need/gap）与 T31-b1/b4（T7 context/pressure/
historian）接线后，以 `bbe1930` 代码状态重新跑了真实模型：

- A/B/C：30/56/6 passed，O4 PROCEED（B 仍为已知 `peak_surcharge` minor）；
  A 产生 1 条 observation archive；B/C 本次无 observe。证据
  `acceptance/t31d_wired_smoke/`。
- 真实运行发现并修复了一个接线缺陷：planner 把问题文本/数字写进
  `requirement_refs` 时被误当缺失锚点拦截；现在只接受 `A<n>` 锚点。
- 定向 smoke（假 planner 固定 plan，真实 executor + historian）：
  REQUIREMENTS 的 A1 在执行期被 clarify 回答并传入 executor；预置 archive
  2 条观察，historian 自动压缩为 1 个 compartment，成本账本分别记录
  `executor` 与 `historian`。
- 运行中一次 C 因 planner 给出 `budget.rounds=2`（3 个任务）而按设计
  `budget_exhausted`；全新重跑 C 通过。记录在
  `acceptance/t31d_wired_smoke/attempts/` 与 README。

后续修复（T15-F6，commit `f569b23`）：initial planner prompt 明确
`budget.rounds >= 待执行任务数`；`parse_initial_plan` 对不足的预算报
`PlannerOutputError`，初始 planner 重试时带上次错误反馈；不静默放宽 driver
预算语义。真实 C 重跑 `budget.rounds=3`、6 passed、O4 PROCEED，证据
`acceptance/t31-f6-fix/`；离线 `./run.sh` 273 passed。

另在 2026-12-26 跑了一个真实 T9 smoke（`acceptance/t31-a4-t9-smoke/`）：
questioner 对返回值歧义生成 1 个问题，clarify 按默认值写回
`REQUIREMENTS.md` A1（`source=ASSUME`）并写 `ASK_QUEUE.md`，planner 读取
需求后 prepare=ready、生成 plan `P1` 和 `budget.rounds=3`；这验证了
workflow 版 questioner→clarify→planner 基本接线，不等同多轮长程验收。

这仍不是 T15 整体长程验收；historian 默认阈值未用真实长轨迹校准。

未执行/未宣称：T15 整体长程验收、T15 R2、T19/T20 整体验收、接线后的真实模型
smoke（T31-a1..a3、T31-b1/b4 已离线接线）。
`workflow.reviews*`/`inspect` 已按 T31-c5 结论在 T31-d 后删除。

## 固定基线（不许改）

- `v_lean` system 686B，sha256：
  `c506a12a9da68f62737303034a31351c5b1937230a2a41b9f61ce0230ed403ae`
- accepted A/B/C 夹具任务数据不改；本仓 `golden/cases` 26 条不改。
- T31-a/T31-b 的未接线项（执行期 clarify/need/gap、TTL、T7 接 T15）继续后置。
