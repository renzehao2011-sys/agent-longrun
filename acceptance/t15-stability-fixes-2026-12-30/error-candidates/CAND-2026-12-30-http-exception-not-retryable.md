# CAND-2026-12-30-http-exception-not-retryable：urllib 分块读取异常未归为可重试传输错误，长轨迹直接崩溃

- **状态**：candidate
- **级别**：S1
- **模块**：core/llm.py
- **作者**：agent
- **来源错误**：T15-F15
- **数据集版本**：6ccc66398adaf3516641bf69e4b2d80e88927227

## 现象
long3 运行在模型请求处崩溃：
```
http.client.IncompleteRead: IncompleteRead(0 bytes read)
```
异常未被 `_request_json` 转为可重试的 `LLMTransportError`，整个 run 终止。

## 复现
`acceptance/t15-agent-longrun-long/attempts/long3-http-exception-crash/run.log` 的 traceback。

## 根因
`_request_json` 的 except 只覆盖 `urllib.error.URLError`/`TimeoutError`/`OSError`；`http.client.IncompleteRead` 属于 `http.client.HTTPException`，不在捕获列表，于是透传崩溃。

## 解决
except 增加 `http.client.HTTPException`，转成 `LLMTransportError(retryable=True)`，沿用客户端重试；commit `8d57d79`。

## 预防
- [x] 分块读取中断等 HTTPException 归为可重试传输错误
- [x] 回归 `tests/test_core_llm.py::test_chunked_read_http_exception_is_retryable_transport`

## 证据
- T15-F15 → 拟 ERR-066；修复 commit `8d57d79`
- 证据路径：acceptance/t15-agent-longrun-long/attempts/long3-http-exception-crash/；tests/test_core_llm.py

拟新增条目见 `proposed/ERR-066-http-exception-not-retryable.md`；需独立审查 + 人工审批。
