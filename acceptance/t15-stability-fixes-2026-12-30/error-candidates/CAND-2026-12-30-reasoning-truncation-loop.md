# CAND-2026-12-30-reasoning-truncation-loop：推理输出耗尽 max_tokens 后截断，runner 误当格式错并循环

- **状态**：candidate
- **级别**：S1
- **模块**：core/llm.py、core/runner.py（T15 executor runner）
- **作者**：agent
- **来源错误**：T15-F11
- **数据集版本**：6ccc66398adaf3516641bf69e4b2d80e88927227

## 现象
agent-pap 真实长轨迹 attempt8，T4 连续出现 no_code 并最终 E_EMPTY_DELTA：
```
events=5 [observe,observe,no_code,no_code,no_code] calls=5 verify=FAIL(E_EMPTY_DELTA) abort=E_EMPTY_DELTA
```
对应调用 tokens_out=8000/8000（budget=8000），`finish_reason=length`，`reasoning_tokens=7150/6699/6247`，正文只有 2304/3660/5161 字符。

## 复现
acceptance/t15-agent-pap-long/attempts/attempt8-truncated-response-no-code/result.json；call_outcomes 中连续 `finish_reason=length`。

## 根因
1. `core.llm.call` 只返回 text/tokens_in/tokens_out/hit_rate/cached，不返回 provider 的 `finish_reason`/`reasoning_tokens`。
2. runner 只能按 text 解析：reasoning 吃掉输出预算后正文为空/半截，被当成 `E_UNPARSABLE`/`no_code` 重试，且每次重试仍用同一 8000 输出预算，最终循环成 `E_EMPTY_DELTA`/`E_MAX_TURNS`。
3. 没有把“截断”与“格式错”区分开，也没有重试预算升级。

## 解决
`core.llm` 返回 `finish_reason`/`reasoning_tokens`；`core.runner` 在 `finish_reason=length` 时记录 `truncated`，不执行半截响应，并把输出预算 8000→16000→24000 重试（最多 2 次，仍失败 `E_OUTPUT_TRUNCATED`）；commit `8d57d79`。

## 预防
- [x] provider 响应保留 `finish_reason`/`reasoning_tokens`
- [x] 截断响应不得被当作可解析动作执行；预算升级重试
- [x] 回归覆盖 `tests/test_core_executor.py` 的 truncated 相关测试

## 证据
- T15-F11 → 拟 ERR-062；修复 commit `8d57d79`
- 证据路径：acceptance/t15-agent-pap-long/attempts/attempt8-truncated-response-no-code/；tests/test_core_executor.py

拟新增条目见 `proposed/ERR-062-reasoning-truncation-loop.md`；需独立审查 + 人工审批。
