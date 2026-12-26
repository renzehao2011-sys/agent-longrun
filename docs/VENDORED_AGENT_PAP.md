# vendored agent-pap 快照（已移除，T31-d5）

- **移除日期**：2026-12-26（T31-d5）
- **曾经内容**：agent-pap commit `231932ae03483865a7f47116cf63d3161ab5e466`
  的普通源码快照，位于 `vendor/agent-pap/`；2026-12-22 解除 submodule 后
  作为普通文件保存。
- **现在**：`vendor/` 不存在；本仓默认运行时、golden runner、fixtures 重建
  均不 import `pap`/`agent_pap`。`tests/test_vendor_independence.py` 防止
  重新引入 vendor 依赖。
- **保留的参考资料**：
  - 原 agent-pap 仓库在 `/root/workspace/agent-pap`，已按用户决定冻结为参考；
  - 历史源码在 git 历史中（含 `231932a` 快照明细）；
  - 本仓 `protocol/v1.yaml` 保留了 `v_lean` 等旧槽文本（`core.system` 使用，
    v_lean 字节已固定）。
- **原 agent-pap 主仓库未被修改**。

## 若以后要接回/对照

1. 先确认要接回的 agent-pap commit；
2. 从原仓库或 git 历史取源码到外部目录（是否重新建立 vendor 需另行设计）；
3. 更新 `docs/CONTRACT.md` 与 `core/` 的导入边界；
4. 跑 `./run.sh`、`tests/test_t9_integration.py` 及真实模型验收；
5. vendored 对照不能悄悄替换默认 `core/` 路径。
