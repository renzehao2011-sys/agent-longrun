# ERR-065：密钥检查用裸子串，task-input 等普通文本误报为明文密钥

- **日期**：2026-12-30 ｜ **级别**：S1 ｜ **状态**：Fixed
- **模块**：core/llm.py
- **分类**：pap-longrun / 执行与验收

## 现象

真实长轨迹运行中断：
```
core.llm.LLMConfigError: 明文密钥出现在将要发送的内容里（sk-…）
```
旧实现使用无边界子串检查 `"sk-" in text`；任何含 `sk-` 的普通文本都会误报。原始记录中 attempt7 的 historian 输出含普通短语 `task-input`（含子串 `sk-`），long1 的任务 prompt 也含 `task-input`（见 `evidence/secret-guard-trigger.json` 的原始记录行）。

## 根因

`assert_no_secret_in` 用 `prefix in text` 对 `"sk-"`/`"Bearer "` 做无边界子串匹配，普通单词/测试夹具（如 task-input、sk-secret）也会命中；长任务必然在历史源码/测试里遇到。

## 解决

改为 token 边界 + 长度匹配（`sk-` 后至少 20 个字符、Bearer 后至少 24 个），并精确匹配当前配置的 API key；commit `8d57d79`。

## 预防

- [x] 普通词/短测试夹具不触发；真实形似密钥的 token 仍拒绝
- [x] 回归 `tests/test_core_llm.py::test_secret_guard_ignores_ordinary_words_and_code_mentions`

## 现场

`core/llm.py:21` · commit `8d57d79` · `acceptance/t15-stability-fixes-2026-12-30/evidence/secret-guard-trigger.json` · `acceptance/t15-agent-pap-long/attempts/attempt7-secret-guard-crash/`、`acceptance/t15-agent-longrun-long/attempts/long1-secret-guard-crash/`
