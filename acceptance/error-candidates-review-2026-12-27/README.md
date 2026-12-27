# T15-F5..F8 错误集候选合并审阅包（2026-12-27）

本包把 T15 执行期发现的 4 条已修复缺陷整理成**待独立审查 + 人工审批**的
合并材料；**没有写入权威 error-dataset**。

- 候选作者：`agent`（不能作为独立审查人或人工审批人）
- 候选发现时间：2026-12-26 ～ 2026-12-27
- 当前 error-dataset pin：`fa6a18919a6b8384484b5eeba122b639adea71ae`（55 条）
- 建议新增编号：`ERR-056` ～ `ERR-059`（合并前请再次确认当前编号）
- 当前 pap-longrun 验证基线：`./run.sh` **280 passed**

## 候选一览

| 候选 | 建议编号 | 级别 | 修复 commit | 现象 | 证据 / 测试 |
|---|---|---|---|---|---|
| T15-F5 | ERR-056 | S1 | `bbe1930` | planner `requirement_refs` 写非 `A<n>` 文本被误当缺失锚点，B/C 被拦截 | `acceptance/t31d_wired_smoke/attempts/requirement-refs-misblock/`；`tests/test_execution_clarify.py`、`tests/test_planner_adapter.py` |
| T15-F6 | ERR-057 | S2 | `f569b23` | planner `budget.rounds` 小于任务数，提前 `budget_exhausted` | `acceptance/t31-f6-fix/README.md`、`retry-real-smoke/result.json`；`tests/test_planner_adapter.py` |
| T15-F7 | ERR-058 | S1 | `3ad26dd` | planner `next` 列出超过 2 个任务，prepare 被 `next 最多 2 个` 拒绝 | `acceptance/t15-long-ac1/attempts/attempt1-next-limit/`；`tests/test_planner_adapter.py` |
| T15-F8 | ERR-059 | S1 | `3ad26dd` | planner 把“tests 未被修改”列成 `done_when`，任务全完成后 short planner 返回 gaps | `acceptance/t15-long-ac1/attempts/attempt2-validation-gap/`；`tests/test_planner_adapter.py` |

结构化索引见 [`candidates.json`](./candidates.json)；四条候选快照在
`candidates/`；按 error-dataset 规范起草的待合并条目在 `proposed/`。

## 独立审查要核对什么

1. 候选的现象、根因、修复是否与代码和 commit 对应；尤其确认没有把
   “prompt 修复”写成“机制已被穷尽证明”。
2. 测试是否真实存在并在当前离线门禁中通过：
   `./run.sh`（280 passed）。
3. 失败原始尝试、修复后真实运行证据是否可复核，而不是只信候选文字。
4. 拟合并条目是否符合 error-dataset 的 SPEC（现象/根因/解决/预防/现场、
   日期/级别/状态/模块/分类等必填项与章节）；是否应保持 `Fixed`，还是应标注更多边界。
5. 合并范围是否只为新增 ERR-056～059 + 索引同步，不覆盖已有条目。

## 审批门

按 `error_registry.require_merge_approval`：

- 独立审查必须是 `APPROVE`，且有 reviewer 与 evidence；
- reviewer 不能等于候选作者（`agent`）；
- 人工审批必须有 approver；人工不能等于独立审查人；
- 本包当前 `merge_approved=false`，尚未有独立审查或人工审批。

```text
独立审查：reviewer=________________  verdict=APPROVE/REJECT  evidence/date=________________
人工审批：approver=________________  note/date=________________
```

## 审批后如何合并

1. 把 `proposed/` 四个文件复制到 error-dataset `errors/`（必要时确认编号）；
2. 更新 `error-dataset/errors/README.md`、`errors/CATEGORIES.md` 与根 `README.md`
   索引/总数；`CATEGORIES.md` 总览需同步为 pap-longrun S1 8→11、S2 4→5、
   总数 12→16，全库 55→59（lint 不校验该计数表）；
3. 在 error-dataset 运行 `./run.sh`（lint 必须通过）；
4. 把 error-dataset 的合并 commit 写回本包/相应 handoff，再关闭 O5-F5F8。

## 验证命令

```bash
cd /root/workspace/pap-longrun
./run.sh
python3 - <<'PY'
import json
d = json.load(open('acceptance/error-candidates-review-2026-12-27/candidates.json'))
assert d['merge_approved'] is False and len(d['candidates']) == 4
print('review packet ok')
PY
```
