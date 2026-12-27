# CAND-2026-12-27-every-step-review-milestone-gate：every-step 审查误用 milestone 全量门禁

- **状态**：candidate
- **级别**：S1
- **模块**：pap-longrun / T15 driver
- **作者**：agent
- **来源错误**：
- **数据集版本**：78f4387f664d63026687182285d1f88d231f8be0

## 现象
T15-LONG-AC5 首次尝试（kill→resume 后）：4 任务计划，`review_mode=every_step`、gates 开启；
T1 执行完成后 review 阶段收到真实 O4 `NARROW`，报告指出 T1 自身
`src/lib_1.py`/`test_lib_1` 通过，但 milestone 聚合门禁把尚未执行的 T2–T4
测试也纳入并判 fail，导致 T1 无法 PROCEED，run 停在 review_blocked。

## 复现
`acceptance/t15-long-ac5/attempts/attempt1-milestone-gate/ws/reviews/R-T1-2-*.json`：
verdict=NARROW，finding 明确列出 test_lib_2/3/4 失败；`plan.md` 中 T2–T4 仍为
pending；`review.pending.json` 仍存在。

## 根因
`T15Driver` 调用 `run_checkpoint_review` 时无条件传 `layer="milestone"`；
`milestone` 层会跑全量 gates，而 every-step 审查应只跑与当前任务 changed paths
匹配的 `step` 层。未来任务的测试失败被当成本任务审查失败。

## 解决
`T15Driver` 根据 `review_mode` 选择 review layer：
`step`（every_step）或 `milestone`（milestone）；新增回归
`tests/test_t15_driver.py::test_every_step_review_uses_step_gate_layer`；
commit `2937b53`。修复后 AC5 重跑 completed：4/4 done，真实 O4 每步审查
T1–T4 全部 PROCEED，SIGKILL 恢复后 T1 不重跑。

## 预防
保留 every-step + 多任务 + gates 的回归；修复后 AC5 作为真实证据。当前错误集
编号到 ERR-060，拟新增 ERR-061（还需独立审查 + 人工审批）。

commit `2937b53`
