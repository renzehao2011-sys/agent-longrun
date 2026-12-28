# T20 候选真实 case：agent-pap R2 两个节点（2026-12-29）

## 目的

从 T15 R2 真实项目基线生成 2 个候选 T20 真实 holdout case，验证当前
checkpoint reviewer 是否复现归档审查中的 findings：

- T1 `pap/select_tools.py`：期望 `correctness`（旧 select_tools limit=0
  与 select_with_core 语义不一致）+ `test-evidence`（测试缺 limit=0 断言），
  verdict PROCEED；来源是 T15 R2 归档审查
  `acceptance/t15-r2-agent-pap/reviews/R-T1-*.json`；
- T2 `experiments/tool_prune.py`：期望 `correctness`（main 的 full 标签
  硬编码），verdict PROCEED；来源 `R-T2-*.json`。

这些是候选 case，**尚未加入 review_qfp.py 主 corpus，也未冻结标签**；
expected 来自归档审查，且两处缺陷随后已在 agent-pap `c2ecdd2` 中修复。

## 结果

`make_model_reviewer`（deepseek-flash，非 auto）+ 2 repeats：

- T1：1/2 完整匹配；r0 `[correctness, test-evidence]`，r1 只报
  `test-evidence`；
- T2：0/2 完整匹配；r0 `[correctness, test-evidence]`，r1 只报
  `test-evidence`；
- 4/4 `PROCEED`；总完整匹配 1/4，定位 4/6。

## 结论

- 当前 reviewer 对两个新真实 case 的 minor 召回不稳定，不能直接作为
  冻结 holdout；
- 需要人工确认 expected（尤其 T2 是否真的应只期望 correctness，还是
  test-evidence 也成立），再决定是否加入 T20 主 corpus；
- 不把当前模型输出回写 expected；本轮只是候选材料。

复算：`script.py`、`result.json`、`run.log`；源码/测试副本以 `.py.txt` 存在 `sources/`、`tests/`（避免触发
仓库的 vendor-import 扫描）。
