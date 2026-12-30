# T20 扩展候选：从已并入 ERR 构造的真实 finding 题（2026-12-31）

本轮按用户“T20 多点测试”的方向，准备 2 个新的 finding 候选，**尚未冻结、未加入主 corpus**。两题均使用修复前真实代码快照（`d70e62a`）和当时通过的测试，要求 reviewer 找出后续真实修复的缺陷。

- `real_core_llm_long_run_robustness`：`core/llm.py` 修复前版本（7 passed）。
  期望 `correctness`（major），来源 ERR-065（密钥裸子串误报）与 ERR-066（HTTPException 未重试）；拟 verdict 非 PROCEED（BLOCK/ASK_ME/REVERT/NARROW）。
- `real_protocol_fenced_header_parser`：`core/protocol.py` 修复前版本（20 passed）。
  期望 `correctness`（major），来源 ERR-067（fenced code 内分区头被当协议头）；拟 verdict 非 PROCEED。

两题的 task_context 明确只审源码语义、不要求额外 test-evidence，避免把 test-evidence 作为隐藏预期；标签仍待用户确认后再冻结进主 corpus。

复算：`script.py --reviewer model|auto --repeats N`；冻结源码/测试快照在 `sources/`、`tests/`（`.py.txt` 以避免 vendor-import 扫描）。

## 候选 pilot（auto/model 各 3 repeats）

- 两题的 findings（`correctness`）与 action（非 PROCEED）均为 6/6：
  auto/model 均能稳定检出并阻断；
- 完整匹配均 2/6：差异全部在 severity 口径，reviewer 多次给
  `correctness/blocker`，本包暂拟 `major`；另有 1 次协议题同时报
  `correctness/minor`。这两题的 severity 预期和是否收入主 corpus 仍需人工
  确认，不能按模型输出直接回写标签；
- 结果文件：`result-candidates-auto-3x.json`、
  `result-candidates-model-3x.json`。

## 主 20-case 复核（auto/model 各 3 repeats）

| reviewer | 完整匹配 | 检出 | 定位召回 | 假阳性 | action | calls | tokens in/out |
|---|---:|---:|---:|---:|---:|---:|---:|
| auto | 57/60 | 21/24 | 26/27 | 0/36 | 60/60 | 63 | 183042/100207 |
| model | 55/60 | 19/24 | 22/27 | 0/36 | 60/60 | 69 | 213281/123141 |

auto 失败全在 R2 T2（2 次多报 test-evidence、1 次漏 correctness 且误报 scope）；
model 还出现 C-before r0 漏 test-evidence、R2 T1 r0 漏 correctness。R2 T1/T2
的标签已按人工确认口径冻结，结果不支持按模型输出改 expected。结果文件：
`result-main-auto-3x.json`、`result-main-model-3x.json`。
