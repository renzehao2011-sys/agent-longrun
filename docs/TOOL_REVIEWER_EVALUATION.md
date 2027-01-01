# 工具型只读 reviewer 评估（T20-N5d，2026-12-20）

## 目标

在不改变 O4 协议校验和 fail-closed 的前提下，让 reviewer 不仅能看 prompt
里的文件节选，还能按需读取审查根目录中的其他文件，并在隔离副本里跑 pytest
检查。评估是否达到替换默认 model reviewer 的标准。

## 实现

新增 [`tool_reviewer_adapter.py`](../tool_reviewer_adapter.py)：

- 只读工具：
  - `list_files(path, recursive)`：列目录，跳过 `.git`/缓存类目录，最多 200 项；
  - `read_file(path, start_line, limit)`：按行读取，单文件 ≤2MB、单次 ≤200 行，
    返回 sha256、总行数和截断标记；
  - `search(pattern, path, max_results)`：正则搜索文本文件，最多 20 条；
  - `run_check(test)`：把审查根目录复制到临时目录后运行固定命令
    `python3 -m pytest <test> -q --no-header -p no:cacheprovider`，
    设置 `PYTHONDONTWRITEBYTECODE=1`，不修改原目录，超时上限 120s。
- 路径全部限制在 `ReviewRequest.root` 内；绝对路径、`..` 越界、二进制文件、
  超大文件都会被工具层拒绝并返回错误文本。
- 工具调用使用 `<tool_call>{"name":"...","arguments":{...}}</tool_call>`
  协议；默认 `max_turns=6`、`max_tool_calls=12`，超限抛
  `ToolReviewerError`（fail-closed）。
- 最终 JSON 仍走 `validate_review_report(..., gate_passed=...)`；校验失败会
  带反馈重试，仍失败则抛错，不归档、不标 done。
- QFP 和 T15 runtime/CLI 已支持显式选择：
  - `python3 review_qfp.py --reviewer tool`
  - `t15_cli.py ... --reviewer tool`
  - `build_t15_runtime(..., reviewer_kind="tool")`
- 成本记账沿用 `CostLedger.tracked_call`，QFP 工具型调用的每次模型调用仍记为
  component=`qfp_reviewer`、phase=`qfp`。

## 真实 QFP 评估

同一份 18-case 语料（8 合成 + 10 真实 holdout）× `repeats=3`：

| 模式 | 完整匹配 | 检出 | 假阳性 | action | 调用 | tokens_in/out | 耗时 |
|---|---|---|---|---|---|---|---|
| 默认 model reviewer | 54/54 | 18/18 | 0/36 | 54/54 | 55 | 148690 / 72767 | 304.0s |
| tool reviewer | 53/54 | 17/18 | 0/36 | 54/54 | 86 | 284288 / 84081 | 367.7s |

工具型唯一失败：

```text
real_b_pricing[r0]: findings=[] 期望=['correctness']
```

该 case 之前由 model reviewer 3/3 命中；随后单独复测工具型 B T3 5 次，
5/5 命中。holdout（42 trials）工具型 41/42；单 case 手工 smoke 中也出现过
一次工具循环后漏报 test-evidence、复跑正常，说明工具型当前存在模型非确定性，
不能用单次采样宣称稳定。

## 结论

- 工具型只读 reviewer 已实现并通过单元测试：只读工具边界、越权拒绝、
  `run_check` 隔离不写原目录、工具循环、校验失败 fail-closed 均有覆盖。
- **暂不替换默认 model reviewer**：工具型在 18-case 真实 QFP 上 53/54，
  未达到当前 54/54 的稳定标准；默认仍走 model reviewer，工具型保留为
  opt-in。
- 成本更高（86 次调用、约 28.4 万 input tokens、约 8.4 万 output tokens），
  耗时约 6.1 分钟，避免默认启用增加不必要的开销。
- 当前仍不是独立进程/独立 DSH 子 agent 会话：`reviewer.model`/`session`
  仍由模型自报；只读工具是进程内受控工具，不是 OS 沙箱。
- T20 整体仍不宣称通过；下一步是稳定工具型在真实 holdout 上的 minor
  召回（或继续扩更难的跨文件 holdout）后再决定是否切换默认，T19/T10 继续后置。

## 工具型能力套件（T20-N6a）

为避免主 T20 18-case 口径被新题改变，新增独立 `tool` suite
（`python3 review_qfp.py --suite tool`），包含 2 个合成 case，
只用来量化工具访问价值：

| case | 设计 | 预期 |
|---|---|---|
| `tool_cross_file_scale` | 任务要求 `scale(x)` 返回 `x * 2`；变更文件只提供 `src/calc.py`，其中写 `return x * FACTOR`；`FACTOR = 3` 在 `context_files` 的 `src/config.py`，不会进入 prompt-only reviewer 的输入 | `correctness`，非 PROCEED |
| `tool_large_file_bottom` | `src/large.py` 超过 12000 字符，`target(a,b)` 在截断之后，错误实现为 `a + b` | `correctness`，非 PROCEED |

`ReviewCase.context_files` 会写进审查根目录但不作为 `changed_paths`/
`evidence_paths` 传给 model reviewer；源文件截断时 prompt 的 source 条目
会带 `truncated: true`（仅截断时出现，主 18-case 输入不变）。

真实模型 `repeats=3`（各 6 trials）：

| 模式 | 完整匹配 | 检出 | 定位召回 | 定位精确率 | action | 成本 |
|---|---|---|---|---|---|---|
| 默认 model reviewer | 0/6 | 0/6 | 0/6 | 0/1 | 1/6 | 6 calls，tokens 30093/12594，约 52.3s |
| tool reviewer | 5/6 | 5/6 | 6/6 | 6/7 | 6/6 | 22 calls，tokens 129234/13639，约 98.1s |

结果：

- prompt-only reviewer 在跨文件题 0/3、超长文件题 0/3，验证了“看不到
  context file / 12000 字符之后内容”的实际盲区；
- 工具型 5/6：跨文件 r0 报出 `correctness + requirement`，多了一个分类
  （同一缺陷重复分类），其余 5 次完整匹配；大文件题 3/3 定位到截断之后的
  `target(a,b)`；
- 工具型成本约 3.7 倍模型调用（22 vs 6），说明它应作为 opt-in 或按需
  触发，不应无条件替换默认 model reviewer。

该套件是受控合成评测，不是新增真实长任务 holdout；它证明工具能力能补
prompt 盲区，但不证明真实长任务整体质量已达标。

## 工具型稳定性复测（T20-N6b）

针对 B T3 漏报和跨文件题多报 `requirement`，在工具型 system prompt 增加：
同一实现缺陷只保留一条主 finding（默认 correctness，不为同一点重复追加
requirement/claim）；使用工具后仍要对同模块共享口径做范围内检查，工具结果
不降低范围内 minor 报告要求。

复测结果（同一天、同一语料）：

| 套件 | 结果 | 与上次对比 | 成本 |
|---|---|---|---|
| tool suite（2 case ×3） | 6/6 | 5/6 → 6/6，重复分类消失 | 25 calls，tokens 147231/11881，约 106.0s |
| 主 QFP（18 case ×3） | 53/54 | 仍 53/54；失败从 `real_b_pricing[r0]` 变为 `real_c_mod3_before_test[r1]` | 95 calls，tokens 300455/83157，约 403.8s |

判断：分类 prompt 能消除重复分类，但不能保证范围 minor 的召回稳定；
两次主 QFP 工具型运行（53/54）的漏报点不同，属于模型小概率波动。默认
model reviewer 仍是 54/54，因此工具型继续保持 opt-in，不切换默认；不能
靠删 case/改 expected 把它做成“稳定通过”。

## 混合 auto reviewer（T20-N7）

不再用工具型模型的单次输出直接当审查结论，而是拆成两段：

1. **确定性证据预取**：`collect_requested_evidence` 直接通过只读边界读取
   - `context_paths`（例如跨文件 case 的 `src/config.py`）；
   - `task_context` 提到且仓库中存在、但不在 changed/evidence 中的 `.py`；
   - 超过 12000 字符的 changed/evidence 文件在截断之后的内容
     （长文件保留首尾片段，避免只看到开头看不见末尾）。
   预取结果是带路径/行号/内容的只读证据，不调用模型、不下 verdict。
   （曾尝试让模型自己调用工具收证据，但真实模型会输出非标准的
   DSML/缺 `name` 工具调用格式，导致证据阶段一次都没执行；因此 auto
   改为确定性预取，模型工具循环保留为 opt-in `tool` 模式。）
2. **原 model reviewer 判定**：把预取证据作为额外只读区追加到
   `build_review_prompt`，最终仍用原 `REVIEWER_SYSTEM`、
   `validate_review_report`、gate 校验和重试；不改变判定规则。

新增 `auto` 模式（`--reviewer auto` / `reviewer_kind="auto"`）：

- 普通请求 `needs_tool_evidence=False` 时，直接走与 model reviewer
  完全相同的 prompt 和调用路径，不增加模型调用；
- `context_paths` 非空、文件超过 12000 字符、或 task_context 提到额外
  仓库文件时才触发确定性证据预取；
- QFP/runtime/CLI 默认现在为 `auto`；`model`/`tool` 仍可显式选择。

真实结果：

| 套件 | 结果 | 调用/成本 |
|---|---|---|
| 能力套件 auto（2 case ×3） | 6/6 | 6 calls，tokens 77613/10142，约 36.0s |
| 主 QFP auto（18 case ×3） | 53/54（`real_c_mod3_before_test[r1]` 漏 test-evidence） | 57 calls，tokens 158896/77906，约 344.0s |

主 QFP 的 18 个 case 都不触发工具（单测验证），auto 与 model 走同一
prompt；这次 53/54 说明模型判定本身有小概率波动，不能把“54/54”当作
绝对稳定门槛。auto 的价值是普通审查保持原路径，同时在跨文件/大文件
场景补进 prompt 看不到的证据（能力套件 6/6）。T20 整体仍不宣称通过。

## 复跑

```bash
cd /root/workspace/agent-longrun
python3 review_qfp.py --repeats 3 --reviewer tool
python3 review_qfp.py --repeats 3 --reviewer auto
python3 review_qfp.py --suite tool --repeats 3 --reviewer model
python3 review_qfp.py --suite tool --repeats 3 --reviewer tool
python3 review_qfp.py --suite tool --repeats 3 --reviewer auto
python3 -m pytest tests/test_tool_reviewer_adapter.py -q
python3 -m pytest tests -q
```

## 独立进程模式（V11-O4-INDEP，2027-01-01）

原工具型 reviewer 仍在同一进程内运行。此后新增的实验性
`reviewer_kind="independent"` 使用独立子进程、审查根目录快照、只读工具和
父进程代理模型调用，见
[`INDEPENDENT_O4_REVIEWER.md`](./INDEPENDENT_O4_REVIEWER.md)。默认仍是
`auto`；T20 21-case 三模式真实对比与两条真实项目复核尚未完成，不能把本
节旧的进程内评估结论外推到独立进程模式。

2027-01-01 补充：工具型循环增加了 `finish_reason=length` 时的 token 预算
升级重试（2500→8000→…上限 16000）；首次 independent 21-case 运行因未处理
截断在第 6 轮 fail-closed，重跑后完整匹配 61/63、假阳性 0/36、action
63/63（112 calls）。两条真实项目复核首次在 6 轮限制内 fail-closed；加入
工具轮次用尽后的无工具最终报告机会后重跑，auto/independent 均通过，
详见 `acceptance/v11-o4-indep-recheck-2027-01-01/`；默认仍为 `auto`。
