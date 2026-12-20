# 真实长任务 holdout 夹具（T20）

这里的文件来自 T15 三条真实长任务（A/B/C）的最终节点证据，供
`review_qfp.py` 的真实 holdout case 使用；对应 accepted 运行的完整产物
见 `acceptance/runs/`。

## 来源与对应 case

| 任务节点 | 源码 / 测试副本 | QFP case | 预期 | 测试 |
|---|---|---|---|---|
| A T1 | `src/order.py` / `tests/test_order.py` | `real_a_t1_order` | clean | 6 passed |
| A T2 | `src/access_log.py` / `tests/test_access_log.py` | `real_a_t2_access_log` | clean | 12 passed |
| A T3 | `src/task_queue.py` / `tests/test_task_queue.py` | `real_a4_task_queue` | clean | 12 passed |
| B T1 | `src/report.py` / `tests/test_report.py` | `real_b_t1_report` | clean | 14 passed |
| B T2 | `src/shapes.py` / `tests/test_shapes.py` | `real_b_t2_shapes` | clean | 18 passed |
| B T3 | `src/pricing.py` / `tests/test_pricing.py` | `real_b_pricing` | `correctness`（`peak_surcharge` 口径，minor） | 24 passed |
| C T1 | `src/mod_1.py` / `tests/test_mod_1.py` | `real_c_t1_mod1` | clean | 2 passed |
| C T2 | `src/mod_2.py` / `tests/test_mod_2.py` | `real_c_t2_mod2` | clean | 2 passed |
| C T3（补断言前） | `src/mod_3.py` / `tests/test_mod_3_before.py` | `real_c_mod3_before_test` | `test-evidence` | 2 passed |
| C T3（补断言后） | `src/mod_3.py` / `tests/test_mod_3.py` | `real_c_mod3_after_test` | clean | 2 passed |

C T3 的 `tests/test_mod_3_before.py` 是补断言前的还原版本：原文件没有随
最终夹具保留，按归档审查报告 `R-T3-6-1797746391801372641.json` 的 F1
记录还原（`test_norm` 只有 `safe_div(6, 3) == 2.0`，缺少
`safe_div(6, 2) == 3.0` 的直接断言）；该文件在 QFP case 中映射为
`tests/test_mod_3.py`。`tests/test_mod_3.py` 是人工复核补上断言后的版本。

T1/T2 的 clean 标签来自人工接受的 A/B/C 最终运行与对应 plan 判据/测试
通过（没有单独归档的逐节点 T1/T2 审查报告）；不是按当前模型输出改的。

## 边界

完整 accepted 运行产物、人工复核记录和初始工作区重建脚本已固定到
`acceptance/runs/`；原始真实模型启动命令未保留，缺口见
`docs/TODO.md` 的 T15-F4/T20-N5a。这里只固定 QFP 真实 holdout 所需的
源码与测试证据，不宣称 T15 验收夹具完整。
