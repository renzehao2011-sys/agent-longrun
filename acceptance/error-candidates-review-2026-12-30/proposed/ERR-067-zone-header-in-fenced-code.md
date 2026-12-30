# ERR-067：协议解析把代码块内的分区头当协议头，修改 PROTOCOL_HINT 被拒绝

- **日期**：2026-12-30 ｜ **级别**：S1 ｜ **状态**：Fixed
- **模块**：core/protocol.py
- **分类**：pap-longrun / 执行与验收

## 现象

T24 真实 4 任务 4/2 早先运行：模型输出 `- mut: core/protocol.py#/PROTOCOL_HINT`，代码块是三引号 PROTOCOL_HINT（内含字面量 `=== META ===`/`=== DELTA ===`/`=== NOTE ===`），解析报：
```
error=E_UNPARSABLE: 分区顺序应为 META/DELTA/NOTE，实为 ['META', 'DELTA', 'NOTE', 'META', 'DELTA', 'NOTE']
```

## 根因

`parse_response` 对整段文本按行收集所有 `=== ... ===` 头，没有跳过 fenced code 块；`split_zones` 在 NOTE 后遇到 fence 退出后，代码块内仍出现可见头行时会覆盖 zones。修改含模板头（协议/常量/测试）的文件会触发误判。

## 解决

头部收集跳过 fence 内行；`split_zones` 在 NOTE 后遇到第一个 fence 终止，不再把代码块内容当分区；并容忍相邻重复分区头；commit `8d57d79`。

## 预防

- [x] 代码块内模板头不触发 E_UNPARSABLE（`tests/test_core_protocol.py::test_zone_headers_inside_fenced_code_are_ignored`）
- [x] 相邻重复分区头容错单测

## 现场

`core/protocol.py:207` · commit `8d57d79` · `acceptance/t15-stability-fixes-2026-12-30/evidence/protocol-fenced-header-records.json`、`protocol-4-2-prefix-result.json`
