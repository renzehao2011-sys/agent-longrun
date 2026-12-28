# Planner / Reviewer 结构化输出 pilot（2026-12-28）

## 设置

- Planner：初始 planner，任务来自 `g01_threshold`、`g21_bigfile_tax`；
- Reviewer：干净审查案例（`src/a.py` 返回 2，gate pass）；
- 组：`text`（当前 JSON 文本契约）vs `json_object`
  （`response_format={"type":"json_object"}`）；
- 2 repeats；真实 `deepseek-flash`。

## 结果

- Planner 2 案例×2 组×2 repeats=8 次：**8/8 解析并规划成功**，1 call，
  无重试；所有计划有 task/verify。
  - text tokens：5846 in / 4850 out；
  - json_object：5934 in / 4135 out；
- Reviewer 1 案例×2 组×2 repeats=4 次：**4/4 校验通过**，
  verdict 均 PROCEED、findings=0，1 call。
  - text tokens：3140 in / 1340 out；
  - json_object：3184 in / 1197 out。

## 结论

- 当前 JSON 文本契约在这两个入口上已经稳定，`json_object` 没有减少
  解析/校验失败或重试（本轮全是 1 call）；
- `json_object` 增加输入 token、略减少输出 token，总成本接近；
  默认继续沿用当前文本 JSON 契约，不把 `response_format` 设为 planner/
  reviewer 默认；
- 本轮没有测 planner/reviewer 的正式 `json_schema` 约束（它们的输出契约
  较复杂，适配器尚无独立 JSON Schema 定义），也没有测更大的真实规划输入。

复算：`script.py`、`result.json`、`run.log`。
