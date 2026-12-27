# T15-F5..F8 错误集候选合并审阅包（2026-12-27）

本包把 T15 执行期发现的 4 条已修复缺陷整理成合并材料；已通过独立审查 +
人工审批并入权威 error-dataset（ERR-056～ERR-059，合并 commit `c16481d`）。

- 候选作者：`agent`（不能作为独立审查人或人工审批人）
- 候选发现时间：2026-12-26 ～ 2026-12-27
- 发现时 error-dataset pin：`fa6a18919a6b8384484b5eeba122b639adea71ae`（55 条）
- 已合并 error-dataset commit：`c16481d861bfe0dce51bf30c13dbda934bd39a71`（59 条）
- 已合并编号：`ERR-056` ～ `ERR-059`
- 当前 pap-longrun 验证基线：`./run.sh` **280 passed**

## 候选一览

| 候选 | 最终编号 | 级别 | 修复 commit | 现象 | 证据 / 测试 |
|---|---|---|---|---|---|
| T15-F5 | ERR-056 | S1 | `bbe1930` | planner `requirement_refs` 写非 `A<n>` 文本被误当缺失锚点，B/C 被拦截 | `acceptance/t31d_wired_smoke/attempts/requirement-refs-misblock/`；`tests/test_execution_clarify.py`、`tests/test_planner_adapter.py` |
| T15-F6 | ERR-057 | S2 | `f569b23` | planner `budget.rounds` 小于任务数，提前 `budget_exhausted` | `acceptance/t31-f6-fix/README.md`、`retry-real-smoke/result.json`；`tests/test_planner_adapter.py` |
| T15-F7 | ERR-058 | S1 | `3ad26dd` | planner `next` 列出超过 2 个任务，prepare 被 `next 最多 2 个` 拒绝 | `acceptance/t15-long-ac1/attempts/attempt1-next-limit/`；`tests/test_planner_adapter.py` |
| T15-F8 | ERR-059 | S1 | `3ad26dd` | planner 把“tests 未被修改”列成 `done_when`，任务全完成后 short planner 返回 gaps | `acceptance/t15-long-ac1/attempts/attempt2-validation-gap/`；`tests/test_planner_adapter.py` |

结构化索引见 [`candidates.json`](./candidates.json)；四条候选快照在
`candidates/`；按 error-dataset 规范起草的条目在 `proposed/`（已并入
error-dataset `errors/`）。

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
- 本包 `merge_approved=true`，已完成独立审查与人工审批。

```text
独立审查：reviewer=lead  verdict=APPROVE  evidence=本包 README/MANIFEST + commit 599b269 + error-dataset c16481d  date=2026-12-27
人工审批：approver=用户（本对话确认“我都看过了”）  note=同意合并  date=2026-12-27
```

## 合并记录（2026-12-27）

1. 已把 `proposed/` 四个文件写入 error-dataset `errors/`，编号 ERR-056～ERR-059；
2. 已更新 `error-dataset/errors/README.md`、`errors/CATEGORIES.md` 与根 `README.md`
   索引/总数：pap-longrun S1 8→11、S2 4→5、总数 12→16，全库 55→59；
3. error-dataset `./run.sh` 通过（59 entries, index synced）；
4. 合并 commit `c16481d`（同一提交还修复了原错误集索引错位、7 条缺
   `## 现场`、ERR-015 级别格式、ERR-019/020/021 文档残留（agent-pap `2f6f4b1`）
   与 ERR-045/047 表述，并给 lint 增加对应结构与索引检查）。

## 验证命令

```bash
cd /root/workspace/pap-longrun
./run.sh
python3 - <<'PY'
import json
d = json.load(open('acceptance/error-candidates-review-2026-12-27/candidates.json'))
assert d['merge_approved'] is True and d['status'] == 'merged'
assert len(d['candidates']) == 4
assert d['merged_error_dataset_commit'].startswith('c16481d')
print('review packet ok')
PY
```
