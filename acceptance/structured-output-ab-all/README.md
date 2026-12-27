# 全部 26 金标 × 四组结构化输出对照（2026-12-27）

## 设置

- 26 个 `golden/cases` 全量，4 组（text / json_prompt / json_object /
  json_schema），每组每 case 1 次；共 **104 次**真实 `deepseek-flash`
  executor；每次独立 workspace。
- 所有组 system 都是当前默认 `executor_role`；只有输出协议/`response_format`
  不同。

## 结果

初始 104 次：

| 组 | 通过 | 合计 tokens in/out |
|---|---:|---:|
| text | 25/26 | 34877 / 36165 |
| json_prompt | 24/26 | 34532 / 36648 |
| json_object | 24/26 | 33704 / 33353 |
| json_schema | 24/26 | 42554 / 45115 |

共同通过的 24 个 case（排除 g11/g17）：
text 28567/21240，json_prompt 28489/29431，json_object 29061/26864，
json_schema 34261/23557；`text` 总 token 最低。

## 发现的两个金标/harness bug

7 个失败全部来自两个金标问题，不是结构化输出本身：

1. **g11_strict_order**：任务要求给 `stack` 增加 `sorted` 参数，但 golden
   runner 没有传 `allow_signature_change=True`，三个 JSON 组模型因“签名不能改”
   拒绝/失败（text 组偶然用 replace 绕过）。
   - 修复：case 支持 `allow_signature_change`；`golden/run.py` 读取并传给
     executor；g11 标记为 true。
2. **g17_demo_floor**：任务文本写验收 `tests/test_coupon.py`，而 golden harness
   实际生成的是 `tests/test_case.py`，四组都因找不到测试文件 E1 失败。
   - 修复：任务文本改为 `tests/test_case.py`；builder 同步。

修复 commit `74fbd9d`；修复后重跑 g11/g17 × 四组共 **8/8 通过**（见 `fixed/`）。

## 结论

- 修正两个金标问题后，这 26 个金标没有显示结构化输出能提升通过率；
- `text` 总 token 仍最低；`json_schema` 多 schema 输入，`json_prompt`/`json_object`
  输出更冗长；
- 这仍是 action channel 的 **C 级**严格协议对照，不等同于报告层的 A/B/C 实验；
  报告层设计单独记 TODO。

复算：`script.py`、`result-initial.json`、`run-initial.log`、`fixed/`。
