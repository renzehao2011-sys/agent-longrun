# 独立进程只读 O4 reviewer（V11-O4-INDEP，2027-01-01）

> 状态：**实验性 opt-in**。默认 `reviewer_kind` 仍是 `auto`；本模式未切换
> 默认，也尚未完成真实 T20 21-case 与两条真实项目的对比。

## 目标

把 O4 审查从“同一进程里的模型调用”推进到独立的只读 reviewer 进程：

- 审查根目录先做快照，worker 只看到快照，不拿到原目录路径；
- worker 只有只读工具，没有 write/edit/提交/递归 review 工具；
- 模型调用由父进程代理，凭据不进入 worker 环境，成本仍记在父进程账本；
- 最终报告仍走 `checkpoint-review-v1` 校验，任何 worker/协议/超时失败都
  fail-closed。

## 实现

新增 [`independent_reviewer.py`](../independent_reviewer.py)：

1. 父进程 `make_independent_reviewer()` 对 `ReviewRequest.root` 做快照
   （排除 `.git`/缓存/虚拟环境/`node_modules`），把请求序列化为 JSON 交给
   子进程；
2. 子进程以 `--worker` 启动同一文件，`cwd` 指向快照，使用
   `tool_reviewer_adapter` 的只读工具循环（`list_files` / `read_file` /
   `search` / 隔离副本 `run_check`）；
3. 子进程需要模型时通过 JSON 行协议向父进程发出 `model_call`；父进程调用
   注入的模型函数（runtime/QFP 的 tracked call）并把结果返回；
4. 子进程返回报告后，父进程再次 `validate_review_report`，并用 harness
   进程身份覆盖 `reviewer.model` / `reviewer.session` /
   `reviewer.readonly`（不再只信模型自报）；
5. 协议错误、模型代理失败、子进程异常、超时都抛
   `IndependentReviewerError`；超时会杀掉 worker 进程组；
6. worker 环境只保留运行所需变量，去掉 `PAP_*`/`AGENT_LONGRUN_*` 等父进程
   凭据；`PYTHONDONTWRITEBYTECODE=1` 避免向仓库写字节码。

## 接入

```bash
python3 t15_cli.py ... --reviewer independent
python3 review_qfp.py --repeats 1 --reviewer independent
```

```python
build_t15_runtime(..., reviewer_kind="independent")
```

`reviewer_kind` 仍默认 `auto`；`model` / `tool` / `auto` 路径不变。

## 当前证据

- 单元/集成测试：`tests/test_independent_reviewer.py`、
  `tests/test_t15_runtime.py`（model/tool/independent）、
  `tests/test_review_qfp.py`（independent 成本记账）、
  `tests/test_t15_cli.py`（参数透传）；
- 受控证据：`acceptance/v11-o4-indep-2027-01-01/`（stub，无真实模型）：
  - 子进程返回报告并验证 harness 身份；
  - worker `run_check` 的 marker 不写回原目录；
  - `../secret.txt` 越界读被拒且 secret 未进入提示；
  - `readonly=false` 报告跨进程 fail-closed；
  - runtime 调用计入 `component=reviewer`（1 call / 40/16 tokens / 0 errors）。

## 仍未完成

- T20 21-case 上对比 `model` / `auto` / `independent` 的完整匹配、假阳性、
  成本和 known variance；
- 两条真实项目上的受控复核；
- 在证据充分且用户确认前，不切换默认 reviewer。

## 安全边界

独立进程不是 OS 沙箱：worker 运行同一用户的可信代码，只读工具限制和路径
越界检查是应用层边界；worker 不拿原始目录路径，也没有写工具，`run_check`
只在隔离副本运行固定 pytest。不要把它当成对恶意本机代码或任意命令执行的
安全隔离。
