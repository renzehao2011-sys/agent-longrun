# 声明式文件验收判据（V11-ACCEPT-FILE-CRITERIA）

这是对 DeerFlow `file:...` 文件判据的**离线、小范围**实现，不替代 pytest
或人工验收，也不改 accepted A/B/C 夹具。

## 语法

```text
file:<相对路径> json-valid
file:<相对路径> json-keys:["key-a","key-b"]
file:<相对路径> markdown-headings:["Install","Usage"]
```

`<相对路径>` 必须位于指定 root 内（拒绝绝对路径、`..`、反斜杠和越界
symlink）。`json-keys` 检查 JSON 顶层对象的键；`markdown-headings` 检查
Markdown 的 ATX 标题文本（可带或不带前导 `#`）。

## 三值结果

- `holds`：文件可读、内容满足判据；
- `does not hold`：文件可读，但内容不满足判据（非法 JSON、缺 key、缺标题等）；
- `UNVERIFIED`：证据不足或不可判定（文件缺失、超 1,000,000 字节、非法 UTF-8、
  读取失败、路径越界、判据语法错误）。

多个判据合并时：任一 `does not hold` → `does not hold`；否则任一
`UNVERIFIED` → `UNVERIFIED`；全部 `holds` → `holds`。空判据列表保持
`UNVERIFIED`，不猜通过。

## CLI

```bash
python3 tools/check_file_criteria.py --root . \
  --criteria 'file:config.json json-valid' \
  --criteria 'file:config.json json-keys:["name","version"]' \
  --criteria 'file:README.md markdown-headings:["Install"]'
```

退出码：`0` 全部 `holds`，`1` 存在 `does not hold`，`2` 其余（含
`UNVERIFIED`）。`--json` 输出完整结果；`--criteria-file` 读取 YAML/JSON 的
字符串列表（或 `file_criteria` 键）。

## 接入 T15 gate（可选）

`gate_adapter.Gate`/`gates.yaml` 新增可选 `file_criteria` 字段：

```yaml
gates:
  - name: config_file_criteria
    command: ["python3", "-c", "print('ok')"]
    scope: ["config.json"]
    criteria: "json config valid"
    file_criteria:
      - 'file:config.json json-valid'
      - 'file:config.json json-keys:["name","version"]'
```

gate 命令在隔离副本中运行，文件判据也在该副本上评估；任一判据不是
`holds` 时该 gate 不会 `passed`。若命令本来通过而判据为
`UNVERIFIED`，gate status 为 `unverified`（不是 `pass`），结果中的
`file_criteria` 保留每条的 `holds`/`does not hold`/`UNVERIFIED` 详情。

## 边界

- 只实现三种确定性判据；不引入模型 evaluator 作为完成判定权威。
- 不改现有 gate 的默认行为（无 `file_criteria` 的 gate 与原来一致）；
  不替代 pytest/人工验收；accepted A/B/C 夹具不改。
- 文件大小、编码、路径边界和内容检查都是确定性检查；证据缺失保持
  `UNVERIFIED`，不猜通过。
