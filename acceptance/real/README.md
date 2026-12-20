# 真实长任务 holdout 夹具（T20）

这里的文件来自 T15 三条真实长任务（A/B/C）的最终节点证据，供
`review_qfp.py` 的真实 holdout case 使用。

## 来源

- `src/task_queue.py`、`tests/test_task_queue.py`：长任务 A 的 T3
  （`/tmp/t15-acceptance/a4/`），测试 12 passed。
- `src/pricing.py`、`tests/test_pricing.py`：长任务 B 的 T3
  （`/tmp/t15-acceptance/b/`），测试 24 passed。
- `src/mod_3.py`、`tests/test_mod_3.py`：长任务 C 的 T3
  （`/tmp/t15-acceptance/c/`）在人工复核补上 `safe_div(6, 2) == 3.0`
  断言后的版本，测试 2 passed。
- `tests/test_mod_3_before.py`：C 补断言前的还原版本。原文件没有随
  最终夹具保留；按归档审查报告 `R-T3-6-1797746391801372641.json` 的 F1
  记录还原：`test_norm` 只有 `safe_div(6, 3) == 2.0`，缺少
  `safe_div(6, 2) == 3.0` 的直接断言。该文件在 QFP case 中映射为
  `tests/test_mod_3.py`。

## 边界

完整 accepted 运行产物、人工复核记录和初始工作区重建脚本已固定到
`acceptance/runs/`；原始真实模型启动命令未保留，缺口见
`docs/TODO.md` 的 T15-F4/T20-N5a。这里只固定 QFP 真实 holdout 所需的
源码与测试证据，不宣称 T15 验收夹具完整。
