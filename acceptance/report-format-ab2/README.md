# 报告层第二轮：更多状态 + 更严抽取（2026-12-27）

## 设置

第一轮发现单 `test_status` 无法表达混合结果；本轮用 **per-test `tests[]`**，
并新增失败/阻塞状态：

- `short_success`：完成、测试 passed；
- `short_failed`：0/1、测试 failed（断言失败）；
- `long_not_run`：5/6、5 passed + 1 not_run（缺少依赖）、推断/计划；
- `long_blocked`：4/6、4 passed + 2 not_run（T5 等待权限、T6 依赖 T5）、
  推断/计划。

4 组（A_free / B_modules / C_fields / C_epistemic）×4 状态×2 repeats =
**32 份报告 + 下游 JSON 抽取**；真实 `deepseek-flash`。

## 结果

- 32/32 抽取成功、wrong_claims 全部为 0；
- 31/32 完整率 1.0；唯一 0.909 是 `C_fields` 的 `long_blocked` 第 2 次：
  报告里有推断内容，但 C_fields 没要求 kind 字段，下游抽取没有识别到
  inference；
- 报告输出 token（每组 2 次合计）：

| 状态 | A_free | B_modules | C_fields | C_epistemic |
|---|---:|---:|---:|---:|
| short_success | 443 | 170 | 242 | 2712 |
| short_failed | 508 | 388 | 454 | 2316 |
| long_not_run | 996 | 780 | 775 | 5083 |
| long_blocked | 837 | 763 | 893 | 4764 |

C_epistemic 的 fact/inference/plan 结构明显更完整（本轮也没漏 inference），
但 token 约为普通报告的 3–10 倍。

## 判断

- `C_fields` + per-test `tests[]` 是较平衡的默认候选；
- `C_epistemic` 适合关键节点、跨轮交接和需要严格区分事实/推断/计划的状态；
- A/B 在简单状态上也能认真报告，但稳定性和可抽取性弱于 C_fields；
- 本轮仍没有测报告对**最终任务质量**的影响（报告基于固定状态生成），也不能
  证明下游抽取器没有自己的偏差。

下一轮应做真实交接/端到端任务质量，再决定是否把 B + 局部 C 接入
historian/reviewer/handoff；目前不接生产。

复算：`script.py`、`result.json`、`run.log`。
