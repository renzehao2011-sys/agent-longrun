# T15-F9 错误候选合并审阅包（2026-12-27，已合并）

本包把 AC3 发现的 human accept reviewer 泄漏缺陷整理为合并材料；已通过独立
审查 + 人工审批并入 error-dataset（ERR-060，合并 commit `78f4387`）。

- 候选作者：`agent`（不能作为独立审查人或人工审批人）
- 审查前 error-dataset pin：`7b444aa70c0e40785fd6ec16931f6c7b6ee607b9`（59 条）
- 已合并 error-dataset commit：`78f4387f664d63026687182285d1f88d231f8be0`（60 条）
- 已合并编号：`ERR-060`
- 当前 pap-longrun 验证基线：`./run.sh` **285 passed**

## 候选

| 候选 | 编号 | 级别 | 修复 commit | 现象 | 证据 |
|---|---|---|---|---|---|
| T15-F9 | ERR-060 | S1 | `a1b4d4d` | human accept 后未恢复原 reviewer，后续任务被强制 PROCEED 跳过审查 | `acceptance/t15-long-ac3/attempts/attempt1-reviewer-leak/`；`tests/test_t15_driver.py` |

结构化索引见 [`candidates.json`](./candidates.json)；候选快照在
`candidates/`；按 error-dataset SPEC 起草的条目在 `proposed/`。

## 审查意见与修复

用户批量审查结论：基本通过，可作为独立审查材料；建议合并前修 3 个小点。
三项均已修：

1. 本 README 审批门补上 `require_merge_approval` 要求的 **reviewer 必须有
   evidence**。
2. 首次失败现场补存 `attempts/attempt1-reviewer-leak/attempt1-error.log`
   （IndexError traceback 摘录）。
3. 新增 `run_step` 抛异常/返回非 ok 的失败路径回归
   `test_human_accept_restores_reviewer_on_failure_paths`。

## 审批记录

```text
独立审查：reviewer=lead  verdict=APPROVE
  evidence=packet MANIFEST/候选快照核对；a1b4d4d finally 恢复 reviewer；
           失败路径回归通过；./run.sh 285 passed；error-dataset lint 60 entries
  日期=2026-12-27

人工审批：approver=user
  note=批量审查“基本通过”，要求修 3 个小点；修完后指示“改好了以后写进错误集就行”
  日期=2026-12-27
```

## 合并记录

1. `proposed/ERR-060-...md` 复制为 error-dataset
   `errors/ERR-060-human-accept-reviewer-leak.md`；
2. 同步 `errors/README.md`、`errors/CATEGORIES.md`、根 `README.md` 索引与计数
   （pap-longrun S1 11→12，总数 59→60）；
3. error-dataset `./run.sh` 通过（60 entries, index synced）；
4. error-dataset 合并 commit `78f4387`；关闭 O5-F9。
