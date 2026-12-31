# T20 21-case 复核（去掉有歧义的 agent-pap R2 T2，2026-12-31）

用户确认 R2 T2（`real_agent_pap_r2_t2_tool_prune`）的任务契约本身存在
`test-evidence` / `scope` 歧义，已从 `review_qfp.py` 主 corpus 移除；候选
证据仍保留在 `acceptance/t20-r2-candidates/`，不再计入 T20 指标。主 corpus
现为 **21-case**：8 个合成 case + 13 个真实 holdout（A/B/C 共 10、R2 T1、
2 个 ERR 修复前快照）。

## 结果（真实 deepseek-flash，各 3 repeats）

| reviewer | 完整匹配 | 假阳性 | action | 检出 | 定位召回 | 定位精确 | 保留 | 严重度 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| auto | **62/63 (98.4%)** | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 411/411 | 17/18 |
| model | **61/63 (96.8%)** | 0/36 | 63/63 | 26/27 | 29/30 | 29/29 | 411/411 | 16/18 |

剩余失败：
- auto：`real_c_mod3_before_test[r0]` 漏报 `test-evidence`（1 次）；
- model：`real_agent_pap_r2_t1_select_tools[r2]` 漏报 `correctness`（1 次）；
  `real_protocol_fenced_header_parser[r1]` severity 报 `major/minor` 而非
  `blocker`（1 次）。

成本：auto 74 calls、tokens 256739/150104、weighted 7,761,939；model 69 calls、
tokens 233975/134460、weighted 6,956,975；errors=0。

## 判断与边界

- 去掉歧义 T2 后，两个 reviewer 的完整匹配都达到 96% 以上，假阳性 0/36、
  action 63/63、定位精确 29/29；之前 22-case 中的 R2 T2 多报不再干扰指标。
- 这是**新跑的 21-case 结果**，不是从旧 22-case 数字直接相减；模型随机性仍在。
  仍不能宣称 100% 无波动；剩余失败已列出。
- 这证明 21-case 基线结果，是否据此正式关闭 T20 仍需按已确认的验收线
  （建议：假阳性 0、action 100%、完整匹配 ≥90%，known variance 记录在案）。
- 运行命令：`run-21.sh`；证据：`result-21-auto-3x.json`、
  `result-21-model-3x.json`、`cost-*.jsonl`、`run.log`。


## 收口决定（2027-01-01）

用户确认按基线验收线关闭 T20：**假阳性 0、action 一致 100%、完整匹配
≥90%**。21-case 的 auto/model 均达标（62/63、61/63）；剩余失败作为
known variance 记录，不宣称 100%。不再加入 6 个 clean 归档或新真实 diff，
不按模型当前输出改 expected；R2 T2 候选仅作为归档证据保留。T15/R2 正式
人工验收仍单独挂在 TODO，不因 T20 收口自动通过。
