# V11-O4-INDEP 受控证据（2027-01-01）

本证据验证 **独立进程只读 O4 reviewer** 的实现边界；模型为确定性 stub，
**不调用真实模型**，也不替代 T20 21-case 或真实项目的模型对比。

## 场景

1. **直接报告**：`make_independent_reviewer` 启动子进程，模型调用由父进程代理；
   返回的 `checkpoint-review-v1` 报告通过校验，`reviewer` 身份由 harness/进程
   证明（`model=stub-independent`、`session=independent-process:<pid>`、
   `readonly=true`）；原审查根目录内容 hash 不变。
2. **worker 工具循环**：worker 通过 `run_check` 在隔离副本运行 pytest；测试在
   副本中写入 `marker.txt`，原审查根目录没有 marker，也没有 `.pytest_cache`。
3. **路径越界**：worker 请求 `read_file('../secret.txt')` 被拒；父进程收到的
   模型提示中不含 `TOP-SECRET`，包含“路径越过审查根目录”。
4. **fail-closed**：worker 返回 `readonly=false` 的非法报告时，父进程抛
   `IndependentReviewerError`，原目录不变；不归档、不标记 done。
5. **runtime 接线与成本**：`build_t15_runtime(..., reviewer_kind="independent")`
   使用独立 reviewer；父进程代理的模型调用计入 `component=reviewer`，本次
   1 call / tokens_in=40 / tokens_out=16 / errors=0。

## 边界

- 这是受控 stub 场景；真实 T20 21-case（model / auto / independent 的完整
  匹配、假阳性、成本）与两条真实项目复核仍需单独运行并固定证据。
- 默认 `reviewer_kind` 仍是 `auto`；独立 reviewer 是 opt-in，不是新的默认。
- 独立进程没有写工具，看到的是审查根目录的快照；`run_check` 在副本运行。
  这不是 OS 沙箱，不能防恶意本机代码；模型凭据不进入子进程环境。
- 证据：`result.json`、`run.log`、`script.py`、`MANIFEST.sha256`。
