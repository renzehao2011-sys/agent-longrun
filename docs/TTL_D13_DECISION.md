# D13 / claims TTL 决策（2026-12-26）

> 背景：旧 agent-pap 的 `claims_ttl_steps` 默认 8 未经标定（D13）；新
> `workflow.claims` 只保留 answer claim 的 append/verify，T31-a5/T31-b2
> 把 TTL/老化留作“另立设计”，不沿用默认 8。

## 当前事实

- 新 workflow 现在只产生 **answer claims**（`kind="answer"`，证据是
  `REQUIREMENTS.md#A<n>` 段落）。其新鲜度已有哈希机制：
  `claims.verify()` 在 REQUIREMENTS 段落变化时把对应 claim 标为 `STALE`；
  `tests/test_workflow_t9.py::test_answer_claim_stales_only_its_anchor`
  保护“只影响被改锚点”。
- 已答需求被人工/AI 重新回答时，有显式路径：
  `requirement_backfill`、`T15Driver.invalidate_requirement`、
  `decision_rework`（退回受影响/下游任务）和 ASK_QUEUE resolved 标记。
- `workflow.claims.due()` 目前有意返回 `[]`，`debt_line()` 返回“无”；
  `context_policy.signals_from()` 仍会 pin `STALE` claim 及其文件。
- T15 现在的代码证据链由 **O3 gate、verify、pre/post 源码快照、O4 审查**
  承担；没有引入“行为 claim 按步数过期”的机制。

## 决定

1. **不恢复旧的固定步数 TTL（`claims_ttl_steps=8`）**，也不把它作为
   `workflow.claims` 的默认行为。D13 的数值没有真实项目标定，不能换个
   名字继续当已验证设计。
2. **answer claim 按证据哈希失效，不按步数老化**。用户已确认的需求/回答
   不应因为又走了 N 步就自动过期；需求变更走哈希 STALE + 显式
   `invalidate_requirement`/rework/人工回答，不做静默到期。
3. **保持 `due()` 为空、`debt_line()` 为“无”为有意设计**。如果未来引入
   behavior/verification claim，再另立“证据新鲜度”设计：
   - 以哈希/门禁/测试重跑证据为主，步数只可作为待标定的辅助信号；
   - 默认关闭，数值经 T24 真实项目轨迹校准后再启用；
   - 不把旧默认 8 带到新设计，不与 answer claim 混用同一老化规则。
4. 因此 D13/TTL **不阻塞当前 T9 执行期接线**；旧的 `claims_ttl_steps`
   只作为历史参考（`/root/workspace/agent-pap` 冻结仓库）。

## 触发重新设计的条件

- 新 workflow 开始记录行为/验证类 claims，且 O3/O4 证据无法直接回答
  “这条结论是否仍然有效”；
- 真实项目的长轨迹显示：哈希校验不足以发现证据退化，且 T24 能提供
  步数/时间窗口的校准数据。

在那之前：

- 不实现 step TTL、不填 DEBT 伪造值、不恢复旧 config 参数覆盖层；
- 保持 `tests/test_workflow_t9.py` 的哈希失效测试和现有 needs/clarify
  行为不变；
- 任何要改变此决定的方案，先补设计/对照与 T24 证据，再改默认。
