# CAND-2026-12-30-worker-method-constant-mut：worker mut 不接受类内缩进方法、Class.method 和模块级常量

- **状态**：candidate
- **级别**：S1
- **模块**：core/worker.py（mut 替换）
- **作者**：agent
- **来源错误**：T15-F13
- **数据集版本**：6ccc66398adaf3516641bf69e4b2d80e88927227

## 现象
1) attempt4 T3：模型第一次发 `- mut: pap/executor.py#/Worker._allowed`、第二次发 `- mut: pap/executor.py#/_allowed`，两次代码块都按类内 4 空格缩进，下一轮 prompt 分别回填：
```
error=Worker._allowed 的新源码不是合法 Python：unexpected indent
error=_allowed 的新源码不是合法 Python：unexpected indent
```
2) attempt9 T6：`HINT` 是模块级常量，`- mut: pap/run_task.py#/HINT` 被拒：
```
error=代码块里没有 def HINT，无法新增函数
```
随后整文件 replace 又因文件超过 150 行被 rejected_big_rewrite，最终 `E_EMPTY_DELTA`。

## 复现
`acceptance/t15-stability-fixes-2026-12-30/evidence/worker-indent-records.json`（call 7/8 原始响应与下一轮 error）、`worker-constant-records.json`（call 25 响应与下一轮 error）；`acceptance/t15-agent-pap-long/attempts/attempt4-worker-indent-failure/result.json`（T3 bad_source_retry×3）与 `attempt9-module-constant-unsupported/result.json`（T6 rejected_big_rewrite/bad_source_retry）保留事件序列。

## 根因
1. `replace_function` 直接 `ast.parse(new_src)`，没有去掉模型按类内缩进给出的公共缩进；插回时也没有按原函数列偏移重排。
2. `_find_function` 只按简单函数名查找，不支持 `Class.method` 路径。
3. 只支持 def，不支持已存在的模块级/类级赋值（常量）替换，导致大文件中的 HINT 等常量无可用动作。

## 解决
worker 先 `textwrap.dedent` 源码再解析，插回时按 `node.col_offset` 缩进；`_find_function` 支持 `Class.method`；新增 `_find_assignment` 支持替换已存在的模块级/类级赋值；commit `8d57d79`。

## 预防
- [x] 类方法缩进源码、`Class.method`、模块常量替换都有回归（`tests/test_core_worker.py`）
- [x] 与旧条目 ERR-027（agent-pap 的 mut 只支持模块级函数）关联，保留旧条目

## 证据
- T15-F13 → 拟 ERR-064；修复 commit `8d57d79`
- 证据路径：acceptance/t15-stability-fixes-2026-12-30/evidence/worker-indent-records.json、worker-constant-records.json；acceptance/t15-agent-pap-long/attempts/attempt4-worker-indent-failure/；acceptance/t15-agent-pap-long/attempts/attempt9-module-constant-unsupported/；tests/test_core_worker.py；相关：ERR-027

拟新增条目见 `proposed/ERR-064-worker-method-constant-mut.md`；需独立审查 + 人工审批。
