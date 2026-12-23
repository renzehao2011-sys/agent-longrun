# O0 跨仓接口契约

> 状态：2026-12-22 已独立化。`vendor/agent-pap` 原先是只读 git submodule；
> 为独立开发已移除 submodule/gitlink，保留为**普通源码快照**（来源
> agent-pap commit `231932a`），不再自动挂接主项目；O0 smoke 和真实 T9
> 集成测试通过。后续要接回主项目时另开契约变更。

## 1. 固定版本

| 项 | 值 |
|---|---|
| agent-pap `__version__` | `1.6.1` |
| reference commit | `231932ae03483865a7f47116cf63d3161ab5e466` |
| 固定方式 | 普通 vendored 源码 `vendor/agent-pap`（无 `.git`/gitlink；`231932a` 来源快照） |

本仓已从 `agent-pap` 主项目的 submodule 挂接中拆出，独立加载
`vendor/agent-pap` 源码；不再自动回退到 `/root/workspace/agent-pap`，也不再
通过 `AGENT_PAP_ROOT` 指向主项目。反向依赖仍不允许。

## 2. 允许的公开入口

### T9（2026-12-23 已搬到本仓 `workflow/`）

T9 的 `questioner`、`clarify`、`requirements`、`code_anchors` 以及最小
`claims`/`store` 已搬到本仓 `workflow/`，runtime、requirement_backfill 和
测试不再从 agent-pap 加载 T9。旧 `pap.questioner`/`pap.clarify`/`pap.store` 仅作为
vendored 参考保留，不再属于本仓生产契约。

### T7（2026-12-23 已搬到本仓 `workflow/`）

- `workflow.context.ContextArchive`（add/expand/render 等）
- `workflow.context.render_baseline`、`workflow.pressure`、`workflow.historian`、
  `workflow.context_policy`、`workflow.progress` 已在本仓 `workflow/`。
- 当前 planning 切片尚未消费 T7；接入时按本契约登记（旧 vendored 同名模块
  仅作参考，不再作为本仓生产依赖）。

### T9 ASSUME 回填（已迁到 `workflow/`）

- `workflow.requirements.fields(text, anchor)`：读取 `REQUIREMENTS.md` 的
  question/answer/source；
- `workflow.requirements.set_answer(text, anchor, answer, source)`：只改回答/来源；
- `workflow.claims.append(conn, claim, kind=, ev=, root=)` 与
  `workflow.claims.Evidence(type, files, node=)`：记录人工回答 claim；
- 只允许在 source=ASSUME 时回填；用户已答/已确认的 REQUIREMENTS 不覆盖；
- 调用方还需写 `ASK_QUEUE.md` 的 resolved 标记（由
  `requirement_backfill.py` 完成）。

### 暂未纳入

- T20/T21 工具只通过其公开检查命令/工具脚本被调用，不复制实现。

### T15 执行入口（已纳入）

- `pap.compiler.compile_intent(task)`；
- `pap.runner.drive(root=, task=, ir=, mandate=, slot=, call=,
  test_path=, model=, max_turns=, dry_run=)`；
  - 必须传 `call`（测试用 stub）或由 adapter 构造 `pap.llm.call`；
  - `runner.drive` 会修改目标 root，不修改 agent-pap；
  - T27 起 `mandate["allowlist"]` 支持任务级显式扩展（T15 `--allow-path`），
    默认仍使用协议 allowlist，denylist 永远优先；
  - 使用 v_lean 时由 adapter 拼上 `pap.run_task.HINT`；
- `pap.llm.call` 仅由 adapter/生产调用方用于真实模型；测试不联网；
- `pap.run_task.HINT` 作为 v_lean 的协议格式提示复用，不复制文本。

`agent_pap_executor.py` 封装上述入口：`runner.drive` 的 Result 转成
`StepOutcome`（ok/evidence/changed_paths/tokens_used/note）。

## 3. 使用边界

1. agent-pap 只读：不写它的文件、不改它的测试、不做 monkeypatch 内部实现；
2. 只通过上面的公开函数；需要新入口时先改本契约；
3. 测试可注入 stub 模型/答案；测试不得依赖真实 token；
4. `pap/` 不能 import `heavy/`（agent-pap 自己的红线，本仓不绕过）；
5. 本仓不能反向被 agent-pap import。

## 4. 契约 smoke test

```bash
cd agent-longrun
python3 -m pytest tests/test_contract_smoke.py \
                tests/test_t9_integration.py -q
```

smoke test 检查：
- `pap.__version__ == 1.6.1`；
- questioner/clarify/store/ContextArchive 入口存在；
- `propose_ambiguity` 有 `plan`/`gaps`，`clarify` 有
  `answerer`/`allow_assume`/`max_questions`；
- 真实 T9 questioner/clarify 能通过 planning_loop 完成两轮规划。

## 5. 已决定

- 2026-12-22 之前使用只读 submodule；现为独立开发已解除挂接，
  `vendor/agent-pap` 保留为普通源码快照（来源 `231932a`）；
- 不反向依赖 agent-pap；后续接回主项目时再按 O0 更新来源 commit 和
  smoke/集成测试；
- 不再把主项目源码目录作为自动 fallback。
