# Agent-pap 真实项目扩展长轨迹（2026-12-29～30）

## 目的与场景

在已通过 14 tests 的 R2 2 任务基线（`acceptance/t15-r2-agent-pap/`）上，
用 **agent-pap pre-R2 快照** 跑真实项目的更长任务轨迹，供 T15 稳定性与
T24 真实阈值校准使用。快照固定为 `eb61947`；参考测试从当前 agent-pap
复制，不修改原仓。

任务集：

1. `pap/select_tools.py`：CORE_TOOLS + `select_with_core`
2. `experiments/tool_prune.py`：三条件复核 helper/main
3. `pap/executor.py`：mandate allowlist
4. `pap/compiler.py`：compiler risk/intent bug fixes
5. `pap/envelope.py`（后扩展）：分区顺序、报告四字段、NOTE 与代码块校验
6. `pap/run_task.py`（后扩展）：`HINT` 七行 META 字段模板

前 4 任务曾三次失败（attempt1–3）；后续修复后 4 任务完成（attempt5），
扩展到 6 任务后最终完成（attempt12）。

## 结果

| 尝试 | 任务数 | 结果 | 关键证据 |
|---|---:|---|---|
| attempt1 | 4 | failed：T3 `E_MAX_TURNS`；16 calls、182546/48923 | `attempts/attempt1-4task-max-turns/` |
| attempt2 | 4 | failed：T3 `E_OBSERVE_LOOP`；18 calls、200824/19451 | `attempts/attempt2-observe-loop-t3/` |
| attempt3 | 4 | failed：T2 `E_OBSERVE_LOOP`；11 calls、96501/25984 | `attempts/attempt3-observe-loop-t2/` |
| attempt4 | 4 | failed：T3 三次 bad_source（模型给出类内缩进方法）→`E_EMPTY_DELTA`；T1/T2 done | `attempts/attempt4-worker-indent-failure/` |
| attempt5 | 4 | **completed**：4/4 done、21 tests passed；10 calls、94810/21077；archive 7（historian 未触发） | `attempts/attempt5-4task-completed/` |
| attempt6 | 6 | failed：实验脚本显式 `paths` 漏 `pap/envelope.py`，T5 `E_NOT_ALLOWED` | `attempts/attempt6-missing-envelope-path/` |
| attempt7 | 6 | crash：`sk-` 密钥检查把 `task-input` 误报为明文密钥（LLMConfigError） | `attempts/attempt7-secret-guard-crash/` |
| attempt8 | 6 | failed：T4 截断输出被当作可解析响应，进入 no_code 循环 | `attempts/attempt8-truncated-response-no-code/` |
| attempt9 | 6 | failed：T1–T5 done；T6 `HINT` 为模块级常量且整文件 replace 被拒 | `attempts/attempt9-module-constant-unsupported/` |
| attempt10 | 6 | failed：T1–T4 done；T5 在 8 轮耗尽 `E_MAX_TURNS` | `attempts/attempt10-max-turns-t5/` |
| attempt12 | 6 | **completed**：6/6 done、54 tests passed；21 calls、235310/70618；archive 13（8 compacted/5 live/1 compartment）、historian 1 次；weighted 3,766,210 | `attempts/attempt12-6task-completed-final/` |

## 期间修复的问题（按暴露顺序）

- **观察循环/提示**：观察内容在 `context_entries` 中明确标注已读取；拒绝
  多次观察时列出全部目标；`no_replace` 标出超过 150 行的文件。
- **输出截断**：`core.llm` 返回 `finish_reason`/`reasoning_tokens`；
  `E_OUTPUT_TRUNCATED` 在 `finish_reason=length` 时提高预算重试，且截断响应
  不再被当作可解析结果执行。
- **方法/常量编辑**：`core.worker` 接受类内缩进方法、`Class.method` 目标，
  支持已存在的模块级/类级常量赋值替换。
- **协议解析**：忽略代码块内的分区头，容忍相邻重复分区头；格式重试默认
  改为 2 次。
- **密钥保护误报**：`sk-`/`Bearer ` 改为 token 边界/长度匹配，并精确匹配
  当前配置 key；同时补 `http.client.HTTPException` 可重试传输错误。
- **轮次上限**：单任务默认 `max_turns` 从 6 提到 12（有 attempt10 的
  `E_MAX_TURNS` 证据）。

## 判断

- 修复后，agent-pap pre-R2 快照上的扩展真实轨迹可以稳定完成 6 个任务并
  通过全部 54 个参考测试；形成了可用于 T24 的真实长轨迹样本（13 条
  observation，默认 8/2 触发 1 次 historian）。
- 这是单模型、单次运行的真实项目基线，不等于 T15 整体验收，也不能替代
  T19/T20/T24 的整体结论；真实模型实验不进入离线门禁。
- 复算：各 `attempts/*/script.py` + `result.json` + `run.log`；依赖本地
  `/root/workspace/agent-pap` 快照与测试；不修改 agent-pap 工作区。
