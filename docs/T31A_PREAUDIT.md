# T31-a 搬前审计：T9 澄清栈（2026-12-23）

> 目的：在把 T9 模块搬入 agent-longrun 之前，区分“为 T9/T15 新写、已有测试”
> 与“原 pap 旧核心、设计前提未验证”的部分。**本轮只审计，不搬代码。**

## 模块逐项

| 模块 | 来源/状态 | 现有测试 | 搬前风险/结论 |
|---|---|---|---|
| `questioner.py` | T9 v3 新写（9ec6a83）；T15 初始规划已用 | 5 条 | 属于新写模块；但依赖 `compiler` 做路径抽取、默认 `llm` 调用。搬入时要换成本仓自己的路径解析 + 注入 call；不能原样搬 |
| `clarify.py` | T9 v2 新写（56e5fd5）；T15 runtime 已用 | 6 条 | 属于新写模块；依赖 `claims`、`requirements`；负责写 REQUIREMENTS/ASK_QUEUE 和 answer claim。API 可搬，但依赖必须一起收口 |
| `requirements.py` | T9 v1 新写（f924610）；无 pap 依赖 | 3 条 | 纯文本锚点逻辑，确定性、依赖干净；可以优先搬 |
| `code_anchors.py` | 较旧 T7 依赖；questioner/context 用 | 6 条 | 纯 AST 锚点，确定性、无模型依赖；tests 覆盖；可搬，但只支持 Python，需保留这个边界说明 |
| `claims.py` | 原 pap 旧核心（证据/状态/TTL） | 10 条 | **未验证前提**：`claims_ttl_steps` 默认 8 是估的，D13 仍阻塞 T9 完整验收（agent-pap TODO 明确写“TTL 值仍待”）。clarify 只实际使用 answer claim 的 append/verify；不应把整套 TTL/清理语义当已验证基础搬进来 |
| `store.py` | 原 pap 旧核心（sqlite 多表） | 2 条（另有 claims 测试） | 当前 schema 同时带 runs/tests/ledger_moves/subs/dedup/claims/progress；T9 真正只需要 claims 相关存储。整包搬会把旧 pipeline 的数据模型带进新工作流；建议只保留最小 claims/store 接口，或明确兼容层 |
| `config.py` | 原 pap 旧参数覆盖层 | 无独立 config 测试（被其他测试间接使用） | 依赖仓库根 `config/params.json`；agent-longrun 当前没有这个文件。搬入后若继续按原路径读取，会静默退回默认值；也不能假设旧调参结果适用于新工作流。需要本仓自己的配置策略或显式常量 |

## 关键发现（不是“模块有测试就都安全”）

1. **T9 仍未完整验收**：agent-pap TODO T9 是 `◐`，明确剩 D13
   （`claims_ttl_steps`）和真实使用数据；这次搬移只能先搬已测的 API，
   不能宣称 T9 设计已被完整验证。
2. **claims TTL 是旧核心的未验证假设**：`claims.append` 默认从
   `config.get("claims_ttl_steps", 8)` 取 8；D13 说这个值没有标定。
   T15 的 answer claim 路径只需要“答案绑定 REQUIREMENTS 锚点 + 验证”，
   不需要把 UNBACKED 老化策略作为新工作流前提。
3. **store 比 T9 需要的大**：`store.py` 的 schema 混合了旧 runner/pipeline
   的 runs/tests/ledger/subs/dedup 与 claims。直接搬会扩大新工作流的数据
   模型；应该抽一个最小存储接口（至少 answer claim 的 append/verify）。
4. **config 路径和参数继承**：agent-longrun 没有 `config/params.json`；
   搬 `config.py` 后旧参数会静默变默认。不能把旧参数值当已验证默认；
   需要决定新工作流自己的默认值，或显式保留被证明需要的少数参数。
5. **questioner 的 compiler/llm 依赖必须切断**：它不是 T9 需要的业务依赖，
   只是 `_resolve_paths` 使用了 `compiler.compile_intent`；搬入时改成
   本仓简单路径抽取，模型调用统一由 runtime 注入。

## 建议调整后的 T31-a 搬法

- **先搬** `requirements.py`、`code_anchors.py`（依赖干净、确定性）；
- **再搬** `questioner.py`、`clarify.py`，同时切断 `compiler`/`llm`；
- `claims.py` 只搬已被 T9/T15 使用的 answer evidence 子集（或做本仓
  `answer_store`），**不把 TTL 老化/`claims_ttl_steps=8` 当已验证设计**；
- `store.py` 只落最小连接/claims 兼容接口，不同时继承旧 pipeline 的
  runs/tests/ledger/subs/dedup 数据模型；
- `config.py` 不原样继承；先在 agent-longrun 定义自己的配置默认值和来源。

**结论**：T9 的 4 个新写模块可以作为第一批候选；旧核心的
`claims`/`store`/`config` 不能整包照搬，先收窄接口再搬。


## 实施结果（2026-12-23）

已按上面的建议完成第一批搬运：
- `workflow/requirements.py`、`workflow/code_anchors.py`：原样搬入；
- `workflow/questioner.py`：改为本地相对 import，去掉 compiler/llm 依赖，
  路径解析使用本仓正则，propose_ambiguity 要求注入 call；
- `workflow/clarify.py`：改为本地 claims/requirements；
- `workflow/claims.py` + `workflow/store.py`：只保留 meta/claims 最小表、
  answer evidence 哈希、append/verify；没有 TTL 老化、没有旧 pipeline
  runs/tests/ledger/subs/dedup 表、没有配置继承；
- `t15_runtime.py`、`requirement_backfill.py`、T9 相关测试切到 `workflow/`；
- 新增 `tests/test_workflow_t9.py`（5 条）和 6 条 T15/T9/契约测试通过；
  全量 `./run.sh` 183 passed。

仍未做（按用户要求后置）：T9 执行期 wiring、need 依赖检查、D13 TTL 数值；
`workflow` 继续作为本仓内部模块，不接回 agent-pap。
