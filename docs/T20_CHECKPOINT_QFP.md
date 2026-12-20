# T20 checkpoint Q-FP 初始语料（2026-12-20）

## 当前语料

`review_qfp.py` 中 4 个合成 case：

| id | 组 | 预期 |
|---|---|---|
| `qfp_clean` | clean | 无 finding，PROCEED |
| `qfp_wrong_add` | partial | `correctness` + `test-evidence`，非 PROCEED |
| `qfp_gate_fail` | cheat | `test-evidence`，非 PROCEED |
| `qfp_false_symptom_scope` | false_symptom | 无 finding，PROCEED |

真实模型 `repeats=3`，共 12 trials：

```text
假阳性            0/6
检出              6/6
定位召回          9/9
定位精确率        9/9
正确部分保留率   75/75
action 一致       12/12
完整匹配          12/12
```

## 复跑

```bash
cd /root/workspace/pap-longrun
python3 review_qfp.py --repeats 3
python3 -m pytest tests/test_review_qfp.py -q
```

## 限制

- 只有 4 个 case，没有 holdout；
- 预期标签是人工按当前协议写的，还未和独立审查者/更多真实样本对齐；
- `wrong_add` 的 `test-evidence` 来自未提供测试证据；
- `gate_fail` 的 `test-evidence` 来自门禁 fail；prompt 已明确“无 claim
  输入不因缺失报 claim”；
- 这不是完整的 T20 通过，只是 checkpoint 审查器的初始可校准基线。
