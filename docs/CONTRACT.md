# 跨仓接口契约（当前：本仓自有核心）

> 状态：2026-12-27（executor_role system 切换）。`vendor/agent-pap` 快照已移除；本仓默认运行时
> 不再 import `pap`/`agent_pap`。原 agent-pap 仓库保持冻结参考，不构成运行时
> 依赖。历史 O0 的 vendored 快照契约见本文件末尾“历史”。

## 1. 自有核心公开入口（默认路径）

`core/` 是本仓唯一的模型执行核心，不依赖 vendor：

- `core.system.build_executor_system()`：生产 executor 默认使用
  `executor_role` 角色 system（276B，sha256 `a2cc1f...62ec87c`）；
  旧 `build_system(slot="v_lean")` 仍保留 686B 冻结字节
  （sha256 `c506a1...ede403ae`），可通过显式 `slot="v_lean"` 复现/对照；
  详见 `docs/EXECUTOR_SYSTEM_2026-12-27.md`。
- `core.protocol.parse_response(text)` / `build_response(...)`：三区信封
  （META/DELTA/NOTE）自有协议；META 只要求 `s`；动作 `mut`/`replace`/
  `need: observe`；代码块在 NOTE 之后。
- `core.llm.call(model, system, user, max_tokens)`：独立 OpenAI 兼容 HTTP
  客户端；优先 `AGENT_LONGRUN_*`，兼容旧 `PAP_*` 环境变量；错误分类、
  重试、provider usage；默认离线 stub。
- `core.worker.Worker`：observe/act/replace_function/set_docstring/
  json_pointer_set/verify；可写范围由显式 `paths` + `--allow-path` 决定，
  denylist 永远优先；测试文件默认不在可写范围。
- `core.runner.drive(...)`：多轮闭环、协议错误回填、观察/改文件/verify、
  显式轮次/重试/观察上限、token 累计；无净改动不得 ok（E_NO_DIFF）。
- `core.executor.make_step_executor(...)`：T15 `StepRequest` → `StepOutcome`，
  带 pre/post 字节快照、由真实差异计算的 changed_paths、evidence；默认
  `protocol_mode="text"`，可选 `protocol_mode="json"` + `response_format`
  用于结构化输出对照实验。

默认接线：

- `t15_runtime.build_t15_runtime(...)` 使用 `core.executor` 与 `core.llm`；
- `planner_adapter`/`reviewer_adapter` 默认模型调用使用 `core.llm`；
- `golden/run.py`/`golden/repeat.py` 使用 `core` runner；
- `acceptance/runs/reproduce_initial.py` 读本仓 `golden/cases/`。

## 2. T9/T7（已在本仓 workflow/）

- T9：`workflow/questioner.py`、`clarify.py`、`requirements.py`、
  `code_anchors.py` 与最小 `workflow/claims.py`/`store.py`。T15 执行期
  clarify 已接：`Task.requirement_refs` 与文本 `need: [A1]` 作为执行前置，
  缺回答走 questioner/clarify；short planner gaps 走有限轮再问（T31-a1..a3，
  离线测试；真实模型 smoke 未重跑）。
- T7：`workflow/context.py`、`context_policy.py`、`pressure.py`、
  `historian.py`、`progress.py`（**必须保留**，用户 2026-12-26 明确要留，
  不属于 legacy 删除对象）。已通过 `core/context_bridge.py` 接入 T15 执行
  循环：观察归档到 ContextArchive、pressure 预算/回收、context_policy
  retention、historian 自动压缩（fail-closed）与 `historian` 成本记账；
  archive 持久化在目标 root 的 `context.archive.json`（T31-b1/b4，离线测试）。
- T13/T14 legacy 的 `workflow/reviews.py`、`reviews_query.py`、`inspect.py`
  已在 T31-d 后按 T31-c5 结论删除；O4 JSON 归档仍是唯一审查归档路径。

## 3. 使用边界

1. `core/`、`t15_runtime`、planner/reviewer adapter、golden runner 与
   fixtures 不得 import vendor `pap` 或旧的 `agent_pap`/`agent_pap_executor`；
   `tests/test_vendor_independence.py` 守卫，`vendor/` 不存在。
2. `v_lean` legacy 槽 686B 字节与 accepted A/B/C 夹具任务数据不改；生产
   executor 默认 `executor_role`（用户 2026-12-27 批准）；
3. T9/T7 执行期接线已离线完成（T31-a1..a3、T31-b1/b4）并做过接线后真实
   smoke（`acceptance/t31d_wired_smoke/`）；D13/TTL 已决定不恢复固定步数
   TTL（answer claim 用哈希/显式失效，见 `docs/TTL_D13_DECISION.md`）；
   T15 R2、T19/T20 验收仍未完成，不宣称通过。
4. 旧 backend 代码已删除；如后续要对照/接回原 agent-pap，先在 `/root/workspace/agent-pap`
   或 git 历史中取源码，再另行更新本契约。

## 4. 验证入口

```bash
cd agent-longrun
./run.sh
python3 -m pytest tests/test_acceptance_runs.py \
                tests/test_vendor_independence.py \
                tests/test_core_protocol.py tests/test_core_llm.py \
                tests/test_core_executor.py tests/test_golden_guard.py -q
```

## 历史（已失效的 O0 契约）

- 2026-12-20：O0 固定 agent-pap 只读 submodule（版本 1.6.1，commit
  `f3d4154`），允许入口为 `pap.compiler.compile_intent`、`pap.runner.drive`、
  `pap.llm.call`、`pap.run_task.HINT` 等。
- 2026-12-22：解除 submodule，`vendor/agent-pap` 作为普通源码快照
  （来源 `231932ae03483865a7f47116cf63d3161ab5e466`）。
- 2026-12-26：T31-d 自有核心完成并切换默认；vendor 快照、旧
  `agent_pap.py`/`agent_pap_executor.py`、旧 `tools/qfp.py` 移除。历史细节
  保留在 git 历史与 `docs/TODO.md` 的 handoff 注释中。
