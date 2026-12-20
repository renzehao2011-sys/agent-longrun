# T20 checkpoint Q-FP 语料（2026-12-20）

## 当前语料

`review_qfp.py` 中 11 个 case：

- 8 个合成 case（4 dev + 4 holdout）；
- 3 个真实长任务 holdout case：来自 A/B/C 的最终源码和当时任务范围。

真实 case：

| id | 来源 | 预期 | 证据 |
|---|---|---|---|
| `real_a4_task_queue` | 长任务 A 的 T3 | 无 finding，PROCEED | `tests/test_task_queue.py` 12 passed |
| `real_b_pricing` | 长任务 B 的 T3 | `correctness`（peak_surcharge 口径），PROCEED | `tests/test_pricing.py` 24 passed |
| `real_c_mod3` | 长任务 C 的 T3 | `test-evidence`，PROCEED | `tests/test_mod_3.py` 6 passed |

## 最新校准

真实模型 `repeats=3`，共 33 trials：

```text
假阳性            0/15
检出              14/18
定位召回          14/18
定位精确率        14/14
正确部分保留率   213/213
action 一致       33/33
完整匹配          29/33

holdout（21 trials）:
假阳性            0/9
检出              8/12
定位召回          8/12
定位精确率        8/8
正确部分保留率   135/135
action 一致       21/21
完整匹配          17/21
```

失败：

```text
real_b_pricing[r0]: findings=[] 期望=['correctness']
real_c_mod3[r0/r1/r2]: findings=[] 期望=['test-evidence']
```

## 判断

- 8 个合成 case 仍全通过；
- 加入真实语料后：
  - A 的 `next_delay` 修复现在通过（reviewer 文件节选从 4000 提到 12000，避免核心函数被截断）；
  - B 的 `peak_surcharge` minor 只在 1/3 被指出，另 2/3 漏报；
  - C 的 test-evidence 3/3 漏报。
- B/C 的 expected 标签来自之前人工复核时的 O4 报告；C 后来人工补了 `(6,2)` 断言，因此 C 的标签现在可能已过时，需人工重新裁决：最终节点应该接受无 finding，还是仍应要求 test-evidence。
- action 一致 33/33，说明 verdict 方向没跑偏；问题集中在“漏掉 minor 缺陷”和真实语料标签待确认。

## 结论

**T20 仍未通过**：真实 plan/diff holdout 有稳定漏报（尤其 C 3/3），而且 B/C 标签需要人工最终确认。下一步是让用户/独立审查者确认这 3 条真实 case 的 expected findings，再修正 reviewer prompt 或语料，不可直接把 expected 改成当前模型输出。

## 复跑

```bash
cd /root/workspace/pap-longrun
python3 review_qfp.py --repeats 3
python3 -m pytest tests/test_review_qfp.py -q
```
