# ERR-061：every-step 审查误用 milestone 全量门禁，未来任务未完成会阻塞当前任务

- **日期**：2026-12-27 ｜ **级别**：S1 ｜ **状态**：Fixed
- **模块**：T15 driver（`t15_driver.py`）
- **分类**：pap-longrun / 执行与验收

## 现象

T15-LONG-AC5 首次尝试（kill→resume 后）：4 任务计划，`review_mode=every_step`、gates 开启；
T1 执行完成后，真实 O4 返回 `NARROW`。报告指出 T1 自身
`src/lib_1.py` / `tests/test_lib_1.py` 通过，但 milestone 聚合门禁把尚未执行
的 T2–T4 测试也纳入并判 fail，T1 无法 PROCEED，run 停在 `review_blocked`。

## 根因

`T15Driver` 调用 `run_checkpoint_review` 时无条件传 `layer="milestone"`；
milestone 层会运行全部 gates，而 every-step 审查应只运行与当前任务 changed
paths 匹配的 `step` 层。未来任务的测试失败被当成本任务审查失败。

## 解决

`T15Driver` 根据 `review_mode` 选择 review layer：`step`（every_step）或
`milestone`（milestone）；新增回归
`tests/test_t15_driver.py::test_every_step_review_uses_step_gate_layer`；
commit `2937b53`。修复后 AC5 重跑 `completed`：4/4 done、真实 O4 每步审查
T1–T4 全部 PROCEED、SIGKILL 恢复后 T1 未重跑。

## 预防

- `[x]` every-step 使用 step 门禁层，milestone 才使用全量门禁
- `[x]` 多任务 + every-step + gates 回归覆盖
- `[x]` AC5 真实证据：`acceptance/t15-long-ac5/`

## 现场

`t15_driver.py` · commit `2937b53` ·
`acceptance/t15-long-ac5/attempts/attempt1-milestone-gate/`
