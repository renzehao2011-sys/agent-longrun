# Agent-longrun 快照真实任务长轨迹（2026-12-29～30）

## 目的与场景

第二个真实项目目标：**agent-longrun 自身快照 `d70e62a`**（2026-12-29
HEAD，早于本轮稳定性修复）。参考测试从当前工作树复制，不改快照源。

任务集（4 个小组件修复，便于单任务内完成）：

1. `core/worker.py`：类内缩进方法、`Class.method`、模块级/类级常量替换
2. `core/llm.py`：`finish_reason`/`reasoning_tokens`、密钥边界匹配、
   `http.client.HTTPException` 可重试
3. `core/protocol.py`：`PROTOCOL_HINT` 增加变量级 mut 与 150 行 replace 限制
4. `core/executor.py`：源码节选被截断时标注 `need: observe <path>`

## 结果

| 尝试 | 结果 | 关键证据 |
|---|---|---|
| long1 | crash：`sk-` 密钥检查把普通文本 `task-input` 误报为明文密钥 | `attempts/long1-secret-guard-crash/` |
| long2 | 3 任务版失败：T1/T2 done；T3 三次截断后 `E_OUTPUT_TRUNCATED`，同时暴露 `drive` 函数过大不适合单次替换 | `attempts/long2-3task-truncated/` |
| long3 | crash：urllib 分块读取中断（`http.client.IncompleteRead`）未归类为可重试 transport error | `attempts/long3-http-exception-crash/` |
| long4 | **completed**：4/4 done、39 tests passed；14 executor + 1 historian calls、200664/59991 executor tokens；archive 8（6 compacted/2 live/1 compartment）、historian 1 次；weighted 3,329,871 | `attempts/long4-4task-completed/` |

## 判断

- agent-longrun 自身快照上的真实任务也可以完成；4 任务产生 8 条 observation，
  默认 8/2 恰好触发 1 次 historian 压缩。
- long2 说明把 3 个文件改动合成一个大任务会让 `drive` 整体替换变成巨大
  输出；后续拆成 4 个小任务（long3/long4）后完成。
- 这是单次真实轨迹样本，不进入离线门禁；不等于 T15/T24 整体验收。
- 复算：`attempts/*/script.py`（依赖本地 `/root/workspace/pap-longrun`
  git 快照 `d70e62a` 与当前测试文件）。
