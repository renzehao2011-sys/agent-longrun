# 结构化输出 vs 文本信封对照实验（2026-12-27）

## 目的

比较 executor 当前文本三区信封与结构化 JSON 输出，并细分：

1. `text`：文本信封 + `PROTOCOL_HINT`，不开 response_format（当前默认）
2. `json_prompt`：JSON 提示词 + 本地 JSON parser，不开 response_format
3. `json_object`：JSON 提示词 + provider `response_format={"type":"json_object"}`
4. `json_schema`：JSON 提示词 + provider `response_format={"type":"json_schema",...}`

4 个金标：短任务 `g01_threshold`、`g03_floor_guard`；长文件任务
`g21_bigfile_tax`、`g23_task_queue`；每组每 case **2 repeats**，共 **32 次**
真实 `deepseek-flash` executor、每次独立 workspace。

## 结果

| 组 | 通过 | calls | tokens in | tokens out | 合计 tokens |
|---|---:|---:|---:|---:|---:|
| text | 8/8 | 10 | 17580 | 4254 | 21834 |
| json_prompt | 8/8 | 10 | 17550 | 6595 | 24145 |
| json_object | 8/8 | 10 | 17770 | 6212 | 23982 |
| json_schema | 8/8 | 10 | 19770 | 4161 | 23931 |

短任务 / 长文件任务分组也都 4/4 通过；没有 format retry、abort、verify 失败
或协议解析错误。

## 观察

- 这 4 个金标对四组都太容易，**通过率没有差异**（ceiling effect）；
- `text` 总 token 最少；`json_prompt` / `json_object` 输出 token 明显更大；
  `json_schema` 输入 token 增加（schema 元数据），输出虽较短但总成本仍高于 text；
- 没有发现新的运行时缺陷；本轮新增的 JSON 协议 parser 与 provider
  `response_format` 路径在 32 次真实调用中均正常。
- 不能据此断言结构化输出没有价值；下一步应扩大样本到更难/更长/多任务场景，
  并测试 planner/reviewer 的结构化输出。

## 设计说明

- 文本组走 `core.protocol.parse_response`；JSON 组走
  `core.json_protocol.parse_json_response`；
- JSON schema 为宽松 schema（不强制 strict 模式），provider 已接受；
- 每组 system 都是当前默认 276B `executor_role`，避免 system 变化混杂。

复算：`script.py`、`result.json`、`run.log`。
