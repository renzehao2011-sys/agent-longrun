# V11-RUN-TOOL 真实 --real 端到端验证（2027-01-01）

用新的 `tools/run_real_project.py` 显式 `--real` 复跑真实
`agent-longrun` `d70e62a` 4 任务快照：

```bash
python3 tools/run_real_project.py \
  --workspace /tmp/v11-run-tool-real \
  --source-repo /root/workspace/pap-longrun --snapshot d70e62a \
  --task-file acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/task.txt \
  --gates acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/gates.yaml \
  --copy-file tests/test_core_worker.py=tests/test_core_worker.py \
  --path core/worker.py --path core/llm.py --path core/protocol.py \
  --path core/executor.py --reviewer none --max-steps 8 --real
```

真实结果：

- 4/4 任务 done，最终 41 tests passed；`--reviewer none`，所以本 run 没有
  review verdict（`review.status=unknown`、review count 0）。
- 20 calls、tokens 275659/81677、weighted 4,359,509、errors=0。
- 新工具自动写 `summary.json`（工具级摘要+run_summary）与 `run.receipt.json`；
  回执 `status=completed`、trace_id=`run-1798815970459989634`、done_tasks
  T1-T4、changed_files 为 `core/executor.py`、`core/llm.py`、`core/protocol.py`、
  `core/worker.py`、missing_usage 为空。
- summary 已并入 receipt 路径/状态/trace_id；`context_budget_ratio` 等缺失用量
  仍为 `unknown`，没有填 0。

证据：`summary.json`、`run.receipt.json`、`run.log`、`plan.md`、
`plan.events.jsonl`、`cost.jsonl`、`cost.run`、`task.txt`、`gates.yaml`、
`MANIFEST.sha256`。
