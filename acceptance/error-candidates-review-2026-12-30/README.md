# T15 稳定性新增错误候选审阅包（2026-12-30 创建，2026-12-31 已合并）

本包把 2026-12-29～30 真实长轨迹与 T20 复核中暴露并已修复的问题，整理成
error-dataset 候选合并材料。**已通过独立审查 + 人工审批并入 error-dataset（ERR-062–068，合并 commit `6b84ce2`）。**

- 候选作者：`agent`（不能作为独立审查人或人工审批人）
- error-dataset pin：`6ccc66398adaf3516641bf69e4b2d80e88927227`（61 条）
- pap-longrun 验证基线：`./run.sh` **338 passed**（当前；修复提交时点 `7675da4` 为 336，审阅包测试加入后为 338；包初版 HEAD `c768b5a`）
- 修复提交：`8d57d79`（core 稳定性修复）、`40ed424`（reviewer 截断修复与 T20 复核）
- 状态：`merged`，`merge_approved=true`
- 已合并 error-dataset commit：`6b84ce2fa0367a6f3dcb4eff283578f362182ca0`（68 条）

## 候选一览

| 候选 | 拟编号 | 级别 | 修复 commit | 现象 | 证据 |
|---|---|---|---|---|---|
| T15-F11 | ERR-062 | S1 | `8d57d79` | 推理输出耗尽 max_tokens，runner 未识别 finish_reason=length，截断响应被误当格式错并循环 | `acceptance/t15-agent-pap-long/attempts/attempt8-truncated-response-no-code/`、`tests/test_core_executor.py` |
| T15-F12 | ERR-063 | S1 | `40ed424` | reviewer 截断重试不提高输出预算，auto 6x 连续 3 次 length 后中断 | `acceptance/t20-r2-candidates/truncation-before-fix.json`、`tests/test_reviewer_adapter.py` |
| T15-F13 | ERR-064 | S1 | `8d57d79` | worker mut 不支持类内缩进方法、`Class.method`、模块级常量 | `acceptance/t15-agent-pap-long/attempts/attempt4-*`、`attempt9-*`、`tests/test_core_worker.py` |
| T15-F14 | ERR-065 | S1 | `8d57d79` | 密钥检查裸子串匹配，`task-input` 等普通文本误报 | `acceptance/t15-agent-pap-long/attempts/attempt7-secret-guard-crash/`、`acceptance/t15-agent-longrun-long/attempts/long1-secret-guard-crash/` |
| T15-F15 | ERR-066 | S1 | `8d57d79` | `http.client.HTTPException` 未归为可重试传输错误，长轨迹崩溃 | `acceptance/t15-agent-longrun-long/attempts/long3-http-exception-crash/` |
| T15-F16 | ERR-067 | S1 | `8d57d79` | 协议解析把 fenced code 内的分区头当协议头，修改 `PROTOCOL_HINT` 被拒 | `evidence/protocol-fenced-header-records.json`、`tests/test_core_protocol.py` |
| T15-F17 | ERR-068 | S3 | `40ed424` | T20 R2 候选 `gate_stdout` 把两文件合计 `14 passed` 写进单文件 case | `acceptance/t20-r2-candidates/README.md`、`tests/test_t20_r2_candidates_evidence.py` |

结构化索引见 [`candidates.json`](./candidates.json)，候选快照在 `candidates/`，
按 error-dataset SPEC 起草的条目在 `proposed/`，本包补充摘录在 `evidence/`。

## 审查时需注意

1. **ERR-064 与已有 ERR-027 的关系**：ERR-027 是 agent-pap 旧 `mut` 只支持模块级
   函数的已披露限制；本条是 pap-longrun `core/worker` 的类内缩进方法/
   `Class.method`/模块常量替换修复。已按审查建议两条都保留，ERR-064 现场已加
   `相关：ERR-027`。
2. **ERR-068 是 S3 证据数据错误**（不是运行时产品 bug）；按审查建议保留。
3. 7 条已写入 error-dataset：`errors/README.md`、`errors/CATEGORIES.md`、根
   `README.md` 与计数已同步（61→68；pap-longrun S1 13→19、S3 0→1、合计
   18→25）；`error-dataset ./run.sh` lint 通过（68 entries, index synced）。
4. 修复后结果见 `acceptance/t20-r2-candidates/` 与
   `acceptance/t20-qfp-recheck-2026-12-30/`；本轮验证门禁 `./run.sh` 338 passed。

## 审批状态

按 `error_registry.require_merge_approval` 的审批门：

- `independent_review.verdict` 必须是 `APPROVE`，且 reviewer 与 evidence 均非空；
- reviewer 不能等于候选作者（`agent`）；
- 人工审批必须有 approver，且不能等于独立审查人；
- 以上满足后 `merge_approved` 才能置 `true`。

```text
独立审查：reviewer=lead verdict=APPROVE
  evidence=packet MANIFEST/candidates/proposed核对 + fix commit 8d57d79/40ed424
           + 审查修正（基线 338、原始记录证据、ERR-064 相关 ERR-027）
           + ./run.sh 338 passed + error-dataset lint 68 entries, index synced
  date=2026-12-31
人工审批：approver=user
  note=整体成立，可以合并错误集；先修正数字基线与证据原文不一致（已修正）
  date=2026-12-31
合并：error-dataset commit 6b84ce2fa0367a6f3dcb4eff283578f362182ca0
  计数：总 61→68；pap-longrun S1 13→19、S3 0→1、合计 18→25；
  lint：68 entries, index synced
```

合并前核对：fix commit 与回归测试存在、现象原文与证据路径一致、与既有
ERR 不重复、合并后 lint/CATEGORIES/README 计数同步（均已通过）。
