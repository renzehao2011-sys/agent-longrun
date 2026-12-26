# CAND-2026-12-26-requirement-refs：planner 在 requirement_refs 写非 A<n> 文本，被新执行前置检查误当缺失锚点拦截

- **状态**：candidate
- **级别**：S1
- **模块**：paper-longrun / T15 planner+driver
- **作者**：agent
- **来源错误**：
- **数据集版本**：4b0f03644af270443f4b93d44f31122e6a1ec372

## 现象
T31-a/b 接线后第一次真实 smoke 中，B/C 的 plan 里 requirement_refs 出现“问题1：改 src/report.py…”“1”等非锚点文本；T15Driver 把任意字符串当需求引用，缺 REQUIREMENTS 段落时返回 needs_clarification，任务未执行。

## 复现
A/B/C 接线后真实 smoke（/tmp/t15-core-wired-smoke）：B T1 requirement_refs=[问题1：改 src/report.py…, 对应 tests/test_report.py]，C T1 requirement_refs=[1]；run_step 返回 needs_clarification，exit_code=3。

## 根因
执行期 need 前置检查没有限定 requirement_refs 必须是 A<n> 锚点；planner prompt 也未要求只填已有 A<n> 锚点，模型把问题文本/序号写进该字段。

## 解决
planner_adapter._task 与 T15Driver._task_need_refs 只接受 ^A\d+$；planner initial/short prompt 明确 requirement_refs 只能填已存在的 A<n> 或 []；新增回归测试。

commit `bbe1930`

## 预防
回归测试：tests/test_execution_clarify.py::test_non_anchor_requirement_refs_are_ignored、tests/test_planner_adapter.py::test_planner_filters_non_anchor_requirement_refs；真实运行证据 acceptance/t31d_wired_smoke/README.md。

## 测试/门禁候选
- 测试：tests/test_execution_clarify.py
- 测试：tests/test_planner_adapter.py
- 门禁：./run.sh
