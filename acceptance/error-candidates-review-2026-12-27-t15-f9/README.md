# T15-F9 错误候选合并审阅包（2026-12-27）

这是 AC3 新发现的 human accept reviewer 泄漏缺陷的待审包；**尚未写入
error-dataset**，等待独立审查 + 人工审批。

- 候选作者：`agent`（不能作为独立审查人或人工审批人）
- 当前 error-dataset pin：`7b444aa70c0e40785fd6ec16931f6c7b6ee607b9`（59 条）
- 建议新增编号：`ERR-060`（合并前请确认当前编号）
- 当前 pap-longrun 验证基线：`./run.sh` **284 passed**

## 候选

| 候选 | 建议编号 | 级别 | 修复 commit | 现象 | 证据 |
|---|---|---|---|---|---|
| T15-F9 | ERR-060 | S1 | `a1b4d4d` | human accept 后未恢复原 reviewer，后续任务被强制 PROCEED 跳过审查 | `acceptance/t15-long-ac3/attempts/attempt1-reviewer-leak/`；`tests/test_t15_driver.py` |

结构化索引见 [`candidates.json`](./candidates.json)；候选快照在
`candidates/`；按 error-dataset SPEC 起草的条目在 `proposed/`。

## 独立审查要核对什么

1. `accept_review` 的实现与修复 commit `a1b4d4d` 对应，确认 `finally` 恢复
   reviewer 覆盖异常/非 ok 路径。
2. 回归测试确实存在并通过：`test_human_accept_restores_reviewer_for_later_tasks`。
3. 首次失败尝试证据与 AC3 修复后重跑证据都可复核。
4. 拟新增 ERR-060 符合 error-dataset SPEC（日期/级别/状态/模块/分类、现象/
   根因/解决/预防/现场）。
5. 合并范围仅为 ERR-060 + 索引同步，不覆盖已有 ERR-056..059。

## 审批门

按 `error_registry.require_merge_approval`：

- 独立审查必须 `APPROVE`，reviewer 不能等于 `agent`；
- 人工审批必须有 approver，人工不能等于独立审查人；
- 本包当前 `merge_approved=false`。

```text
独立审查：reviewer=________________  verdict=APPROVE/REJECT  evidence/date=________________
人工审批：approver=________________  note/date=________________
```

## 审批后如何合并

1. 把 `proposed/` 文件复制到 error-dataset `errors/ERR-060-...md`；
2. 同步 `errors/README.md`、`errors/CATEGORIES.md`、根 `README.md` 索引与
   计数（pap-longrun S1 11→12，总数 59→60）；
3. 在 error-dataset 运行 `./run.sh`；
4. 把 error-dataset 合并 commit 写回本包/相应 handoff，再关闭 O5-F9。
