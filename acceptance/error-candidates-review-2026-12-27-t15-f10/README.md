# T15-F10 错误候选合并审阅包（2026-12-27）

这是 AC5 新发现的 every-step 审查门禁层错误；**尚未写入 error-dataset**，
等待独立审查 + 人工审批。

- 候选作者：`agent`（不能作为独立审查人或人工审批人）
- 当前 error-dataset pin：`78f4387f664d63026687182285d1f88d231f8be0`（60 条）
- 建议新增编号：`ERR-061`（合并前请确认当前编号）
- 当前 pap-longrun 验证基线：`./run.sh` **288 passed**

## 候选

| 候选 | 建议编号 | 级别 | 修复 commit | 现象 | 证据 |
|---|---|---|---|---|---|
| T15-F10 | ERR-061 | S1 | `2937b53` | every-step 审查误用 milestone 全量门禁，未来任务测试失败阻塞当前任务 | `acceptance/t15-long-ac5/attempts/attempt1-milestone-gate/`；`tests/test_t15_driver.py` |

结构化索引见 [`candidates.json`](./candidates.json)；候选快照在
`candidates/`；按 error-dataset SPEC 起草的条目在 `proposed/`。

## 独立审查要核对什么

1. `T15Driver` 现在按 `review_mode` 选择 `step` / `milestone` layer，且
   every-step 仅跑 changed paths 匹配的门禁。
2. 回归测试 `test_every_step_review_uses_step_gate_layer` 存在并通过。
3. 首次 `NARROW` 证据（T1 自身通过、T2–T4 仍 pending 且测试失败）可复核。
4. AC5 修复后重跑证据：真实 O4 4 次 every-step PROCEED、T1 未重跑。
5. 拟新增 ERR-061 符合 error-dataset SPEC；合并范围仅 ERR-061 + 索引同步。

## 审批门

按 `error_registry.require_merge_approval`：

- 独立审查必须 `APPROVE`，reviewer 不能等于 `agent`，且必须提供审查
  evidence；
- 人工审批必须有 approver，人工不能等于独立审查人；
- 本包当前 `merge_approved=false`。

```text
独立审查：reviewer=________________  verdict=APPROVE/REJECT  evidence/date=________________
人工审批：approver=________________  note/date=________________
```

## 审批后如何合并

1. 把 `proposed/` 文件复制到 error-dataset `errors/ERR-061-...md`；
2. 同步 `errors/README.md`、`errors/CATEGORIES.md`、根 `README.md` 索引与
   计数（pap-longrun S1 12→13，总数 60→61）；
3. 在 error-dataset 运行 `./run.sh`；
4. 把 error-dataset 合并 commit 写回本包/相应 handoff，再关闭 O5-F10。
