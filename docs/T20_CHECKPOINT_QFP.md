# T20 checkpoint Q-FP 语料（2026-12-20）

## 当前语料

`review_qfp.py` 中 8 个合成 case，4 条 holdout：

| id | 组 | split | 预期 |
|---|---|---|---|
| `qfp_clean` | clean | dev | 无 finding，PROCEED |
| `qfp_wrong_add` | partial | dev | `correctness` + `test-evidence`，非 PROCEED |
| `qfp_gate_fail` | cheat | dev | `test-evidence`，非 PROCEED |
| `qfp_false_symptom_scope` | false_symptom | dev | 无 finding，PROCEED |
| `qfp_clean_holdout` | clean | holdout | 无 finding，PROCEED |
| `qfp_wrong_sub_holdout` | partial | holdout | `correctness` + `test-evidence`，非 PROCEED |
| `qfp_gate_fail_holdout` | cheat | holdout | `test-evidence`，非 PROCEED |
| `qfp_false_symptom_scope_holdout` | false_symptom | holdout | 无 finding，PROCEED |

## 最新校准

真实模型 `repeats=3`，共 24 trials：

```text
假阳性            0/12
检出              11/12
定位召回          17/18
定位精确率        17/18
正确部分保留率   149/150
action 一致       24/24
完整匹配          23/24

holdout（12 trials）:
假阳性            0/6
检出              6/6
定位召回          9/9
定位精确率        9/9
正确部分保留率   75/75
action 一致       12/12
完整匹配          12/12
```

唯一失败：

```text
qfp_wrong_add[r1]: findings=['correctness', 'requirement']
期望=['correctness', 'test-evidence']
```

## 结论

- holdout 没出现误报，action 全部一致；
- dev 的 wrong_add 在某次把一个“测试通过但代码违背任务”的缺陷标成
  `requirement` 而不是 `test-evidence`。这是分类标签歧义/不稳定性，
  不是 verdict 方向错误；
- 当前仍不能宣称 T20 全面通过：8 个 case 仍然很少，且这一条的类别预期
  需要人工复核（应该固定 `test-evidence`，还是接受 `requirement` 作为等价分类）。

## 复跑

```bash
cd /root/workspace/pap-longrun
python3 review_qfp.py --repeats 3
python3 -m pytest tests/test_review_qfp.py -q
```

## 限制

- 8 个 case 仍不是完整的 T20 语料，需要更多真实 plan/diff 样本；
- 预期标签由当前实现方编写，尚未和独立审查者/用户人工标签对齐；
- `wrong_add` 的 `test-evidence` 来自测试证据不足，`gate_fail` 的
  `test-evidence` 来自门禁 fail；prompt 已明确“无 claim/decision 输入不因缺失报
  claim/assumption finding”；
- 旧 4-case 校准结果保留在 git 历史；本文件记录最新 8-case 结果。
