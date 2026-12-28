# Tool calling vs 文本/JSON 结构化输出（2026-12-28）

## 目的

比较四种 action 输出通道：

- `text`：当前文本三区信封；
- `json_object`：JSON 输出 + `response_format=json_object`；
- `json_schema`：JSON 输出 + `response_format=json_schema`；
- `tool`：DeepSeek 原生 tool calling，强制调用 `emit_response`，工具参数
  即同一份 executor JSON 响应（内容协议仍由 `parse_json_response` 解析）。

6 个金标（g01/g03/g12/g21/g23/g26）×4 组×2 repeats=**48 次**
真实 `deepseek-flash`。

## 首轮失败：提示词冲突

第一版 `tool` 组直接复用了 `JSON_PROTOCOL_HINT`，其中写了
“不要输出 tool_call 或函数调用标记”，与强制 `tool_choice` 冲突；
模型返回普通 content，包装器拿不到 tool_calls，tool 组全部
`fmt_error / E_UNPARSABLE`。已新增可选 `protocol_hint` 参数，为 tool 组
提供专用提示词后重跑。现场保存在
`attempts/attempt1-hint-conflict/`（含 debug log）。

## 结果

| 组 | 通过 | calls | tokens in | tokens out |
|---|---:|---:|---:|---:|
| text | 12/12 | 14 | 22890 | 7641 |
| json_object | 12/12 | 15 | 24874 | 12140 |
| json_schema | 12/12 | 15 | 27973 | 19138 |
| tool | 12/12 | 15 | 31267 | 13600 |

\* tool 组 12/12 通过；tool 调用 15/15 次均实际使用 `tool_calls`。
`text` 仍最省，`tool` 的输入/输出 token 都最高；通过率没有提升。

## 结论与边界

- provider 支持 tool calling，且强制 `tool_choice` 可用；但 tool 通道比
  文本/JSON 更贵，没有通过率优势；
- 本轮只是**单 `emit_response` 工具作为输出序列化通道**，不是“多工具
  选择 + 工具结果回灌”的完整 agent loop；后者未测试；
- 决定：归档实验、保留 `protocol_hint` 可选参数、默认仍走文本协议，
  不把 tool calling 接入生产；多工具 loop 后置。

复算：`script.py`、`result.json`、`run.log`、`attempts/`。
