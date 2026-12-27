# T15-F10 错误候选合并审阅包（2026-12-27，已合并）

本包把 AC5 发现的 every-step 审查门禁层错误整理为合并材料；已通过独立审查 +
人工审批并入 error-dataset（ERR-061，合并 commit `6ccc663`）。

- 候选作者：`agent`（不能作为独立审查人或人工审批人）
- 审查前 error-dataset pin：`78f4387f664d63026687182285d1f88d231f8be0`（60 条）
- 已合并 error-dataset commit：`6ccc66398adaf3516641bf69e4b2d80e88927227`（61 条）
- 已合并编号：`ERR-061`
- 当前 pap-longrun 验证基线：`./run.sh` **288 passed**

## 候选

| 候选 | 编号 | 级别 | 修复 commit | 现象 | 证据 |
|---|---|---|---|---|---|
| T15-F10 | ERR-061 | S1 | `2937b53` | every-step 审查误用 milestone 全量门禁，未来任务测试失败阻塞当前任务 | `acceptance/t15-long-ac5/attempts/attempt1-milestone-gate/`；`tests/test_t15_driver.py` |

结构化索引见 [`candidates.json`](./candidates.json)；候选快照在
`candidates/`；按 error-dataset SPEC 起草的条目在 `proposed/`。

## 审查意见与精确化

用户批量审查结论：通过。候选/条目中的现象已精确为“首次尝试（kill→resume
后）”；合并计数说明补齐 pap-longrun 合计 17→18。合并前已核对：

1. `T15Driver` 按 `review_mode` 选择 `step` / `milestone`；every-step 只跑
   changed paths 匹配的门禁。
2. 回归 `test_every_step_review_uses_step_gate_layer` 存在并通过。
3. 首次 NARROW 证据、修复后 AC5 结果和 counts 一致。

## 审批记录

```text
独立审查：reviewer=lead  verdict=APPROVE
  evidence=packet MANIFEST/候选快照核对；2937b53 修复与回归；
           AC5 结果核对；./run.sh 288 passed；error-dataset lint 61 entries
  日期=2026-12-27

人工审批：approver=user
  note=批量审查“通过”；完成两个精确化建议后合并
  日期=2026-12-27
```

## 合并记录

1. `proposed/ERR-061-...md` 复制为 error-dataset
   `errors/ERR-061-every-step-review-milestone-gate.md`；
2. 同步 `errors/README.md`、`errors/CATEGORIES.md`、根 `README.md` 索引与计数
   （pap-longrun S1 12→13、pap-longrun 合计 17→18，总数 60→61）；
3. error-dataset `./run.sh` 通过（61 entries, index synced）；
4. error-dataset 合并 commit `6ccc663`；关闭 O5-F10。
