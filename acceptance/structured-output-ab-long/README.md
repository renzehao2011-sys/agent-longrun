# 自写 6 任务多步骤结构化输出对照（2026-12-27）

## 设置

- 自写 6 个独立模块/测试、固定 6 任务计划、真实 `deepseek-flash` executor；
  text / json_prompt / json_object / json_schema 四组，每组 6 次 executor 调用。
- 默认 `executor_role` system；无 reviewer/gates；每组独立 workspace。

## 结果

| 组 | 通过 | tokens in | tokens out |
|---|---:|---:|---:|
| text | 6/6 | 2790 | 911 |
| json_prompt | 6/6 | 2772 | 1063 |
| json_object | 6/6 | 2904 | 1002 |
| json_schema | 6/6 | 4104 | 733 |

四组均 `run completed`、6/6 done、无 format error/abort。
`text` 总 token 最低；`json_schema` 输入开销最大；结构化输出没有带来完成率
差异。

## 边界

- 自写 6 个简单独立任务，不是长程多 big-step；无 planner/reviewer；
- 仅 action channel 的 C 级协议对照，不能替代报告层 A/B/C 实验；
- 不宣称 T15/T24 整体验收。

复算：`script.py`、`result.json`、`run.log`。
