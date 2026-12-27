# ERR-056：planner 在 requirement_refs 写非 A<n> 文本，被新执行前置检查误当缺失锚点拦截

- **日期**：2026-12-26 ｜ **级别**：S1 ｜ **状态**：Fixed
- **模块**：T15 planner/driver（`planner_adapter.py`、`t15_driver.py`）
- **分类**：pap-longrun / 规划与任务契约

## 现象

T31-a/b 接线后第一次 A/B/C 真实 smoke 中，B/C 的 plan 里
`requirement_refs` 出现“问题1：改 src/report.py…”“对应 tests/test_report.py”、
“1”等非 A<n> 锚点文本；`T15Driver` 把任意字符串当需求引用，缺
`REQUIREMENTS.md` 对应段落时返回 `needs_clarification`（exit=3），任务没有执行。

## 根因

1. 执行期 `need` 前置检查未限定 `requirement_refs` 必须是 `A<n>` 锚点；
2. planner prompt 未要求只填已存在的 `A<n>`，模型把问题文本/任务序号写进该字段；
3. 字段解析与使用之间缺少“只接受合法锚点”的边界，错误输出到执行前才暴露。

## 解决

`planner_adapter._task` 与 `T15Driver._task_need_refs` 只接受 `^A\d+$`；
initial/short planner prompt 明确 `requirement_refs` 只能填已存在的 `A<n>` 或 `[]`。
commit `bbe1930`。回归测试：
`tests/test_execution_clarify.py::test_non_anchor_requirement_refs_are_ignored`、
`tests/test_planner_adapter.py::test_planner_filters_non_anchor_requirement_refs`。

## 预防

- `[x]` 解析 planner 输出时只接受合法 `A<n>`；非锚点不触发执行期误拦
- `[x]` prompt、adapter、driver 三处口径一致
- 真实运行证据：`acceptance/t31d_wired_smoke/attempts/requirement-refs-misblock/`
  与 `acceptance/t31d_wired_smoke/README.md`

## 现场

`planner_adapter.py`、`t15_driver.py` · commit `bbe1930` ·
`acceptance/t31d_wired_smoke/README.md`
