# T15 稳定性修复候选来源（2026-12-30）

本目录是对 2026-12-29～30 真实长轨迹与 T20 复核中暴露、修复的问题做候选
记录的来源目录。

- 核心稳定性修复 commit：`8d57d79`
- reviewer 截断修复与 T20 复核 commit：`40ed424`
- 详细证据：`acceptance/t15-agent-pap-long/`、
  `acceptance/t15-agent-longrun-long/`、`acceptance/t20-r2-candidates/`、
  `acceptance/t20-qfp-recheck-2026-12-30/`
- 候选审阅包：`acceptance/error-candidates-review-2026-12-30/`

本目录 `error-candidates/` 只保存候选源文件；是否并入 error-dataset 仍需独立
审查 + 人工审批。error-dataset 当前保持在 61 条（pin `6ccc663`），未修改。
