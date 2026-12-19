# O0 跨仓接口契约

> 状态：2026-12-20，进行中。当前已有 read-only checkout 桥和 smoke test；
> 最小打包 / 只读 submodule 的最终分发方式尚未落定（本机尝试 submodule
> 拉取时网络阻塞，未保留半成品）。

## 1. 固定版本

| 项 | 值 |
|---|---|
| agent-pap `__version__` | `1.6.1` |
| reference commit | `f3d41545f8ed52bb26b337b913d5b010f514cc22` |
| 固定方式 | 只读 checkout；测试用 `AGENT_PAP_ROOT` 指向，不复制源码 |

本仓依赖 `pap-longrun → agent-pap`；反向不允许。当前只在测试/桥接层
读取 agent-pap，不修改它、不把 `pap/` 源码复制进来。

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

### 暂未纳入

- `pap.runner.drive` / `python3 -m pap.run_task`：执行入口尚未固定；
  T15 真正执行前必须在本文补上允许的调用方式和返回结果契约；
- T20/T21 工具只通过其公开检查命令/工具脚本被调用，不复制实现。

## 3. 使用边界

1. agent-pap 只读：不写它的文件、不改它的测试、不做 monkeypatch 内部实现；
2. 只通过上面的公开函数；需要新入口时先改本契约；
3. 测试可注入 stub 模型/答案；测试不得依赖真实 token；
4. `pap/` 不能 import `heavy/`（agent-pap 自己的红线，本仓不绕过）；
5. 本仓不能反向被 agent-pap import。

## 4. 契约 smoke test

```bash
cd pap-longrun
AGENT_PAP_ROOT=/root/workspace/agent-pap \
  python3 -m pytest tests/test_contract_smoke.py \
                  tests/test_t9_integration.py -q
```

smoke test 检查：
- `pap.__version__ == 1.6.1`；
- questioner/clarify/store/ContextArchive 入口存在；
- `propose_ambiguity` 有 `plan`/`gaps`，`clarify` 有
  `answerer`/`allow_assume`/`max_questions`；
- 真实 T9 questioner/clarify 能通过 planning_loop 完成两轮规划。

## 5. 后续待定

- 最小打包：给 agent-pap 提供可固定版本的安装入口；
- 或只读 submodule：在 pap-longrun 固定 gitlink；
- 两者选定并跑通后，才能把 O0 标为完成并把 `AGENT_PAP_ROOT` 降为开发兜底。
