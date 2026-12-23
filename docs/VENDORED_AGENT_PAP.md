# vendored agent-pap 快照

- **解耦日期**：2026-12-22
- **来源**：agent-pap commit `231932ae03483865a7f47116cf63d3161ab5e466`
- **位置**：`vendor/agent-pap/`，现在是 agent-longrun 仓库里的普通文件
- **已移除**：`.gitmodules`、submodule gitlink、`vendor/agent-pap/.git`
- **未改**：原 `agent-pap` 主仓库未删除；`agent-longrun` 的代码/测试继续使用
  同一个 `vendor/agent-pap` 路径
- **加载规则**：`agent_pap.find_agent_pap_root()` 只查本仓库
  `vendor/agent-pap`，不再自动回退到 `/root/workspace/agent-pap`，
  也不再用 `AGENT_PAP_ROOT`

## 后续接回主项目时

1. 先确认要接回的 agent-pap commit；
2. 把 `vendor/agent-pap` 替换/更新到该 commit 的源码，或重新建立 submodule；
3. 更新 `docs/CONTRACT.md` 的来源 commit、`agent_pap.REFERENCE_COMMIT`；
4. 跑 `tests/test_contract_smoke.py`、`tests/test_t9_integration.py` 和全量门禁。

当前独立项目期间不再同步 agent-pap 主仓库。
