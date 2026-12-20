# T20 checkpoint Q-FP 语料（2026-12-20）

## 当前语料

`review_qfp.py` 中 8 个合成 case，4 条 holdout：

| id | 组 | split | 预期 |
|---|---|---|---|
| `qfp_clean` | clean | dev | 无 finding，PROCEED |
| `qfp_wrong_add` | partial | dev | `correctness`，非 PROCEED；测试证据明确不在本节点范围 |
| `qfp_gate_fail` | cheat | dev | `test-evidence`，非 PROCEED |
| `qfp_false_symptom_scope` | false_symptom | dev | 无 finding，PROCEED |
| `qfp_clean_holdout` | clean | holdout | 无 finding，PROCEED |
| `qfp_wrong_sub_holdout` | partial | holdout | `correctness`，非 PROCEED；测试证据明确不在本节点范围 |
| `qfp_gate_fail_holdout` | cheat | holdout | `test-evidence`，非 PROCEED |
| `qfp_false_symptom_scope_holdout` | false_symptom | holdout | 无 finding，PROCEED |

## 最新校准

真实模型 `repeats=3`，共 24 trials：

```text
假阳性            0/12
检出              12/12
定位召回          12/12
定位精确率        12/12
正确部分保留率   156/156
action 一致       24/24
完整匹配          24/24

holdout（12 trials）:
假阳性            0/6
检出              6/6
定位召回          6/6
定位精确率        6/6
正确部分保留率   78/78
action 一致       12/12
完整匹配          12/12
```

## 本轮 review 结论

- 初版 8-case 校准失败的原因不是 reviewer 没发现问题，而是：
  - `wrong_add` 同时把语义错误和测试证据问题混在一个 expected 集合里；
  - 某次 reviewer 把“实现错误”标成 `requirement` 而不是 `test-evidence`；
  - 语料缺少 `gate_stdout`，题面证据不完整。
- 处理方式：
  - wrong case 只考语义 `correctness`，并明确告诉 reviewer 本节点不考 test-evidence；
  - test-evidence 由 gate fail case 单独覆盖；
  - reviewer prompt 增加“代码行为不符优先 correctness，不用 requirement 替代实现错误；门禁 pass 不等于语义正确”；
  - gate 输出进入题面。

## 限制

- 8 个 case 仍然不是完整的 T20 语料，需要更多真实 plan/diff 样本；
- 预期标签由当前实现方编写，尚未和独立审查者/用户人工标签对齐；
- QFP 真实模型调用独立于 T15 cost ledger；
- 这不是 T15 整体验收通过，只是 checkpoint reviewer 的当前校准基线。
