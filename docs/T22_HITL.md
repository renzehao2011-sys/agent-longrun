# V11-T22-HITL：风险分级审批与精确操作授权

这是 T22 全自动模式的**操作级审批内核**，默认不启用，不改变现有 T15
executor 路径，也不替代 `PlanStore` 审批、review/decision/ASK 队列或
pytest/人工验收。

## 模式

| 模式 | R0 只读 | R1 可回滚写 | R2 本地高风险 | R3 硬红线 |
|---|---|---|---|---|
| `off`（默认） | 放行 | 放行 | 放行 | **阻断** |
| `shadow`（只记录） | 记录 | 记录 | 记录 | 记录（不授予授权） |
| `ask` | 放行 | 人工 | 人工 | **阻断** |
| `auto` | 放行 | 无工具风险审查；允许才自动放行 | 人工 | **阻断** |
| `full` | 放行 | 风险审查允许后自动 | 风险审查允许后自动 | **阻断** |

`full` 仍保留独立风险审查；R3 永不自动批准，也不由审查者或人工覆盖。
需要人工而 `unattended=True` 时立即返回 `blocked`，不会等待输入。
`shadow` 只产生 status=`shadowed` 的观察记录，不创建授权也不拦截执行；
它用于影子审计，不能当作实际安全门。

## 确定性风险分类

`classify_operation()` 先于模型审查执行：

- `R0`：`observe/read/file.observe` 且 `side_effect=none`，路径在 root 内且
  不在 denylist；
- `R1`：`mutate/write/file.mutate`，`side_effect=local`、可逆、路径在
  `allowed_paths` 且不在 denylist；
- `R2`：`verify/command.verify`，本地可逆命令且首个可执行文件在
  `allowed_commands`；
- `R3`：外部/未知副作用、不可逆、越界/绝对/`..` 路径、denylist 路径、未知
  operation kind、缺失参数或未知命令。

审查者只能给出 `allow/deny/ask_human`；它不能改变确定性风险、不能扩大
scope、不能允许 R3。

## 独立无工具风险审查

`hitl_risk_reviewer.make_no_tool_risk_reviewer(call, model)` 构造独立模型
调用；无工具通道，输出必须为：

```json
{
  "protocol": "hitl-risk-review-v1",
  "decision": "allow",
  "risk": "R1",
  "reason": "...",
  "scope": {"paths": ["src/a.py"]},
  "conditions": [],
  "unknowns": []
}
```

非法 JSON、空文本、缺字段、不允许的 `allow R3`、超时/异常都按 fail-closed
返回 `blocked`。可选 `ledger`/`context` 把审查成本记为
`hitl_risk_reviewer`，不会进入 executor 工具通道。

## 精确授权生命周期

`HitlGate.require(operation)` 支持：

- 每次授权绑定 `run_id + epoch + operation_hash`；`operation_hash` 涵盖
  kind/params/scope/actor/side_effect/reversible/run_id；
- 一次性消费；参数或 scope 改变会生成新请求和新哈希；
- 人工 `approve/reject/revoke`，以及 `amend`（修改参数会撤销旧授权并生成
  新请求）；
- 授权默认 TTL 300 秒（可配置）；过期后旧授权不可用，需要重新请求/批准；
- 新 `HitlGate` 启动轮换 `epoch`，所有旧 pending/approved 都 `expired`，
  重启不能静默复用旧批准；
- 存储位于 `<root>/hitl/`：`run.json`、`state.json`、`journal.jsonl`；
  写入原子替换，POSIX 下使用文件锁。请求参数在状态/审查输入中脱敏并截断，
  不存原始秘密值。

## 人工入口

`t15_human.py` 增加：

```text
hitl-list       --root DIR [--json]
hitl-approve    --root DIR --id HITL-... [--reason ...]
hitl-reject     --root DIR --id HITL-... [--reason ...]
hitl-revoke     --root DIR --id HITL-... [--reason ...]
hitl-modify     --root DIR --id HITL-... --params-json '{...}'
                [--scope-json '{...}'] [--reason ...]
```

`hitl-list` 与 `human_queue.collect_human_items()` 展示当前 run 的 pending
请求；`--json` 输出完整脱敏记录。

## 接入边界

- 本轮提供可复用内核、风险审查适配器、CLI 和离线测试；
- 可选影子接入：`t15_cli.py --hitl-shadow`（或
  `T15Driver(..., hitl_shadow=HitlGate(mode="shadow"))`）会在 executor 返回后，
  为 `changed_paths` 记录 `file.write` 操作（`path` + `content_hash`（post
  内容短摘要）+ `task_id`），为成功的 task verify 记录 `command.verify`；
  默认关闭，影子记录失败只写操作日志
  `hitl.shadow_failed`，不改变执行结果；
- `mode=off` 不创建 HITL 状态；默认 off 仍允许本地可逆写/测试、阻止 R3；
- 执行前审批已由 `Worker`/`make_step_executor` 的 `authorize` 接到
  `file.write`/`command.verify` 副作用边界，`runtime` 按
  `hitl_mode=off/shadow/ask/auto/full` 调用 `HitlGate.require`；
  执行前 `file.write` 参数为 `path` + `content_sha256`（完整写入文本摘要），
  批准绑定内容，不能复用到同路径的新内容；
  `hitl_shadow` 兼容后置影子记录保持不变；
- pending 可由 `--hitl-interactive` 同进程 y/N 审批，或
  `t15_human.py hitl-approve` 后带 `--hitl-resume` 复用 run/epoch；
  `human_review_needed` 仍由 T22 仅 stop 并写交接，T22 不自动批准 HITL；
- T22 最小受控全自动（停点恢复、交接文档、独立无工具审查与
  PlanStore/approval 应用）见 [T22_FULLAUTO.md](./T22_FULLAUTO.md)。
