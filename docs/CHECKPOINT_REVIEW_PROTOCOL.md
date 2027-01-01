# 检查点审查输出协议 v1

> 状态：O4 协议（2026-12-20）。供关键节点/里程碑的独立子 agent 审查使用。
> 本协议规定顺序、输入、输出；driver/归档已在
> [`checkpoint_review.py`](../checkpoint_review.py) 落地；T20 21-case
> 基线已收口，真实独立子 agent 仍属 V11-O4-INDEP 待做。
> 阈值、模型选择、命令清单属于配置，不写死在协议里。

## 1. 顺序：先全量门禁，再独立审查

1. 关键节点或里程碑到达时，先由 O3 门禁适配层跑**全量门禁**；
2. 把门禁结果（命令、退出码、耗时、环境、证据 hash）作为审查输入；
3. 再由与生产者不同上下文的只读子 agent 审查；
4. 审查只产出报告，不修改文件、不递归再开审查者。

门禁 fail 时审查仍可以运行，用来解释“哪里错、为什么错”，但 verdict
不得是 `PROCEED`。没有门禁结果输入的审查报告无效。

## 2. 审查输入

审查者必须读取原始证据，不读生产者自己的总结或自陈：

- 本节点的 diff / commit / 文件 hash；
- 全量门禁的命令、退出码、stderr/输出摘要、证据 hash；
- 只读证据路径 `evidence_paths`（测试文件、验证材料）；
- 相关 REQUIREMENTS.md 锚点、claim、plan revision；
- 需要检查的 DecisionRecord（尤其 tentative 假设的 confidence_basis）；
- 节点 id、里程碑、允许范围、预算。

报告必须绑定输入快照（commit/hash/plan revision），避免拿旧审查当新结论。

`evidence_paths` 只用于核对验收判据和测试覆盖：审查者可以读取它们，
但不能改文件。未提供的文件必须写进 `not_reviewed`/`unverified`，
不能因为“测试文件没提供”就断言测试缺失；门禁 fail 本身仍是
`test-evidence` 证据。

reviewer 可以使用只读工具补充证据（`tool_reviewer_adapter.py`：列目录、
读文件、搜索、在隔离副本里跑 pytest），但仍不得改原目录、提交或递归 review；
工具结果只是输入证据，最终 JSON 仍必须通过 `validate_review_report`，
超工具轮次/校验失败一律 fail-closed。当前默认 reviewer 是 `auto` 模式：
普通请求走原 model prompt，遇到跨文件/截断文件时先确定性预取证据再
交给同一 model 判定；`model`/`tool` 仍可显式选择。

## 3. 输出：ReviewReport

```json
{
  "protocol": "checkpoint-review-v1",
  "review_id": "R1",
  "reviewer": {"model": "...", "session": "...", "readonly": true},
  "node": {"id": "M1", "kind": "milestone", "plan_revision": "rev-3"},
  "gate": {
    "status": "pass",
    "evidence_refs": ["gate:cmd-1#exit0", "gate:hash-abc"],
    "command_results": [
      {"name": "pytest", "command": "python3 -m pytest -q",
       "exit_code": 0, "elapsed_ms": 0, "evidence_ref": "gate:cmd-1"}
    ]
  },
  "artifacts": [
    {"path": "src/a.py", "content_hash": "sha256:...", "change": "新增校验入口",
     "task_ids": ["T3"], "evidence_refs": ["diff:abc"]}
  ],
  "findings": [
    {"id": "F1", "category": "correctness", "severity": "blocker",
     "location": "src/a.py#/add",
     "wrong": "负数分支被先计算吞掉",
     "why": "入口先算后校验，违背了 D2 的推荐假设",
     "fix": "在函数入口先判断负数并返回错误",
     "reverify": "pytest tests/test_a.py::test_negative",
     "evidence_refs": ["test:abc", "code:def"],
     "related_decision": "D2"}
  ],
  "preserve": [
    {"item": "src/a.py#/add", "reason": "正常路径与边界行为正确",
     "evidence_refs": ["test:abc"]}
  ],
  "assumption_check": [
    {"decision_id": "D2", "basis_ref": "tests/test_a.py::test_negative",
     "status": "invalidated", "note": "负数测试失败"}
  ],
  "not_reviewed": [{"scope": "docs/SPEC.md", "reason": "不在本节点范围"}],
  "unverified": [{"claim": "外部服务未实测", "reason": "本节点无凭据"}],
  "human_required": true,
  "verdict": "BLOCK",
  "summary": "负数校验顺序错误，需修正后重跑门禁。"
}
```

### 3.1 产物清单 `artifacts`

审查者自己从仓库/diff 读取并列出当前关键节点的产物，不从生产者摘要抄：

- 路径与 content hash；
- 本节点改了什么；
- 关联任务；
- 验证引用。

`artifacts` 不需要贴全文，但必须能由 hash/diff 定位。

### 3.2 发现 `findings`

每条发现必须拆开四个问题，不能写成自然语言大段：

- `where`：`location`（文件#符号/行、任务、claim 或 decision id）；
- `what`：`wrong`（观察到的偏差）；
- `why`：`why`（原因、被破坏的判据/约束、影响）；
- `how`：`fix` + `reverify`（怎么改、改完跑什么）。

`category` 至少覆盖 correctness / requirement / scope / test-evidence /
claim / security / assumption；`severity` 至少 blocker / major / minor。
每条发现必须有 evidence_refs。

### 3.3 保留 `preserve`

必须明确列出“已正确、不要连带改坏”的部分及证据；这是 Q-FP 的
“正确部分保留”口径在 O4 的落点，防止审查为了找错而一律要求重写。

### 3.4 假设检查 `assumption_check`

对 O6 DecisionRecord 的 tentative 假设，逐项检查 confidence_basis：

- `invalidated`：审查 verdict 不能是 `PROCEED`，并触发 O6 critical；
- `weakened`/`unknown`：列出，交给 planner/用户复核；
- 审查者不修改 DecisionRecord，只报告。

### 3.5 Verdict

- `PROCEED`：门禁通过，未发现 blocker/major 阻断；
- `NARROW`：大方向可行，但当前范围需要缩小；
- `REVERT`：当前节点的改动应回退；
- `ASK_ME`：需要用户判断，尤其是高影响/不可逆决策；
- `BLOCK`：有确定阻断项，必须修后重验。

有 blocker 或 `gate.status=fail` 时不能 `PROCEED`；是否 `ASK_ME`/`BLOCK`
由发现的性质决定。`human_required` 必须显式标出。

## 4. 不变量

1. 审查者只读，不直接改代码、不提交、不递归再开审查者。
2. 先全量门禁，后审查；门禁结果缺失视为审查无效。
3. 审查者读原始证据，不读生产者自陈。
4. “哪里错 / 错在哪 / 为什么错 / 怎么改 / 怎么复验”五项必须可区分。
5. `preserve`、`not_reviewed`、`unverified` 不能省略；没有发现时也必须有
   产物与门禁证据。
6. 审查报告绑定输入 hash；状态变化后旧报告自动失效。
7. 审查不修改 DecisionGate 决策；只报告 basis 状态，触发由 O6/T15 处理。

## 5. 非目标

- 不定义子 agent 的 prompt；
- 不规定审查模型；
- 不保证 AI 的 `why` 一定正确；
- 不在本协议里实现 driver、门禁或归档。

## 6. T15 接线范围（2027-01-01）

T15Driver 当前只接线两个 O4 触发节点：

- `marked_done`：`review_mode=every_step` 时，任务标 done 后跑
  `layer=step` 审查，`node_kind=key_node`；
- `milestone`：`review_mode=milestone` 时，当前任务窗口全部 done 后跑
  `layer=milestone` 审查，`node_kind=milestone`。

早期草稿的 commit/merge/changed_goal/changed_deps/consecutive_failures/
budget_threshold/error_promotion/irreversible 在 T15 没有对应事件或节点，
已从 `ReviewTriggerInput`/`review_triggers` 删除，避免保留不可达声明。
未来若有真实事件需要这些触发，必须同时补 driver 接线与集成测试后再写入
协议或文档。
