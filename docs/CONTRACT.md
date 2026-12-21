# O0 跨仓接口契约

> 状态：2026-12-21，O0 ✅。引入方式定为**只读 git submodule**
> `vendor/agent-pap`，不再复制源码；smoke test 和真实 T9 集成测试都通过。

## 1. 固定版本

| 项 | 值 |
|---|---|
| agent-pap `__version__` | `1.6.1` |
| reference commit | `045f32bff3d9eda72510b5782d9a3859c64b8ca1` |
| 固定方式 | 只读 git submodule `vendor/agent-pap`（`.gitmodules` + gitlink） |

本仓依赖 `pap-longrun → agent-pap`；反向不允许。当前只在测试/桥接层
读取 agent-pap，不修改它、不把 `pap/` 源码复制进来。`AGENT_PAP_ROOT`
仅作为本地开发覆盖，默认使用 submodule。

## 2. 允许的公开入口

### T9（当前 planning_loop 使用）

- `pap.questioner.propose_ambiguity(task, root, *, plan="", gaps=None, ...)`
- `pap.clarify.clarify(ir, root, conn, *, answerer=None,
  allow_assume=False, max_questions=None)`
- `pap.store.connect(path)`：为 `clarify` 提供 claim DB；
- `pap.questioner.QuestionerOutputError` / 参数校验结果。

调用形状由 [`planning_loop.py`](../planning_loop.py) 直接消费；不得在
T15 里重写 questioner/clarify 的内部规则。

### T7（预留）

- `pap.context.ContextArchive`（add/expand/render 等）
- `pap.context.render_baseline`（如 T15 需要滚动上下文渲染）

当前 planning 切片尚未消费 T7；T15 driver 接入时按本契约登记。

### T9 ASSUME 回填（已纳入）

- `pap.requirements.fields(text, anchor)`：读取 `REQUIREMENTS.md` 的
  question/answer/source；
- `pap.requirements.set_answer(text, anchor, answer, source)`：只改回答/来源；
- `pap.claims.append(conn, claim, kind=, ev=, root=)` 与
  `pap.claims.Evidence(type, files, node=)`：记录人工回答 claim；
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
cd pap-longrun
git submodule update --init --recursive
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

- 用只读 submodule 固定 agent-pap；不复制源码、不反向依赖；
- 更新 agent-pap 时先在 submodule 里升级到明确 commit，再改本契约的
  reference commit 和一整套 smoke/集成测试；
- 最小打包保留为以后可选项，不在 O0 实现。
