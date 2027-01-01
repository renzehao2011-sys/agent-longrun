# T24 新真实任务集：agent-longrun 6 任务（2027-01-01）

从 agent-longrun `d70e62a` 快照抽取的一组**新的独立任务**：任务来自该快照
之后的核心/审查/恢复修复，但避开了既有 T24 4 任务的 worker/llm/protocol/
executor_context 组合。快照上复制当前冻结测试，真实 `deepseek-flash` 执行；
固定计划、reviewer/gates 关闭，`max_turns=16`。

## 任务集

1. `core/runner.py` + `core/executor.py`：截断重试/不应用、observe/refuse
   提示、大文件 `no_replace`、source images 只含改动路径；冻结
   `tests/test_core_executor.py`。
2. `goal_drift.py`：now 为空时使用唯一 active task；冻结
   `tests/test_goal_drift.py`。
3. `reviewer_adapter.py`：截断输出预算重试；冻结
   `tests/test_reviewer_adapter.py`。
4. `tool_reviewer_adapter.py`：工具 reviewer 截断重试与轮次用尽后的最终报告；
   冻结 `tests/test_tool_reviewer_adapter.py`。
5. `checkpoint_review.py`：trigger API 收窄为 marked_done/milestone_done；冻结
   `tests/test_checkpoint_review.py`。
6. `t15_driver.py`：milestone/progress 触发、单 active task、source history
   回滚；冻结 `tests/test_t15_driver.py`。

## 结果

| 阈值 | 状态 | done | calls | tokens in/out | weighted | archive | compartments | historian | 失败点 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 8/2 | completed | 6/6 | 33 | 1113812/176534 | 9,940,512 | 24 | 3 | 3 | 无；最终 118 passed |
| 8/4 | failed | 4/6 | 25 | 743281/168663 | 9,176,431 | 17 | 2 | 2 | T5 `E_EMPTY_DELTA` |
| 16/4 | failed | 4/6 | 24 | 805720/114501 | 6,530,770 | 17 | 1 | 1 | T5 `E_EMPTY_DELTA` |
| 32/4 | failed | 5/6 | 36 | 1323296/200991 | 11,372,846 | 18 | 0 | 0 | T6 `E_OBSERVE_LOOP` |

8/2 基线完成全部 6 个任务、最终 118 tests passed、3 次 historian
compaction；这是本轮唯一全完成样本。8/4 与 16/4 在 T5（checkpoint_review）
失败，32/4 通过 T5 但在 T6（t15_driver）因 observe loop 失败；这些失败点说明
新任务集确实包含失败面，但也可能混入单次模型波动，不能把阈值差异当成唯一
原因。每个阈值只有 n=1，**默认 historian 8/2 保持不动**。

## 失败与修订记录

- T1/T2 最初分开时，T1 的 `verify` 选择器会被 executor 推导为整个
  `tests/test_core_executor.py`，导致它反复验证未完成的 runner 测试；已合并
  为一个任务后 8/2 基线完成。失败现场保留在
  `attempts/attempt1-8-2-max-turns/`、`attempts/attempt2-7tasks-16turns/`。
- 8/4、16/4 首次运行因两次 `SSL UNEXPECTED_EOF_WHILE_READING` 中断；保留下
  失败日志并重跑，重跑记录为当前 `results/`；网络失败现场在
  `attempts/attempt3-network-8-4-16-4/`。
- 32/4 为单次真实失败，不是网络错误；结果保留。

## 边界

- 仍是 agent-longrun 同一仓库的新任务集，不是新的第三方真实项目；新增了
  6 个不同于既有 T24 的任务和 24 archive entry 的更长轨迹，但仍不能替代
  更大规模、多轮重复。
- 真实模型实验不进入离线门禁；不接受 T24 的默认阈值因单次结果而改变。

证据：`results/result-{8-2,8-4,16-4,32-4}.json`、`frozen-tests/`、
`logs/`、`attempts/`、`script.py`、`run-*.sh`、`MANIFEST.sha256`。
