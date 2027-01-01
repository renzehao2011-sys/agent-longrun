# T7 回查、scope 与生命周期边界（V11-T7-RECALL）

在现有 `ContextArchive` 上增加历史检索/分页回读与生命周期状态；不改变
已有 plan/cost/review 状态格式，也不把历史内容当成当前授权或操作成功证明。

## scope

`ContextEntry` / `Compartment` 新增可选字段：

```text
user / thread / checkpoint
```

- `ContextArchive.add(..., user="", thread="", checkpoint="")` 绑定条目 scope；
- `compact` 在覆盖条目 scope 一致时继承该 scope，混合 scope 写空；
- `search(..., user=None, thread=None, checkpoint=None)` 与
  `recall(..., user=None, thread=None, checkpoint=None)` 按提供的维度过滤；
  指定了 scope 但条目不匹配时，`recall` 返回 `unavailable`。
- 这些字段只是过滤/绑定元数据，不是身份认证；调用方必须传对 scope。

## offset 回读

```python
result = archive.recall("§E3§", offset=0, limit=4000)
result.status       # ok | unavailable | partially_expired
result.text
result.offset
result.next_offset  # 下一页起点；None 表示读完
result.total_chars
result.authority    # 永远是 "history"
```

`read()` 是 `recall()` 的别名。compartment 的回读按覆盖条目拼接；分页同样
返回 `next_offset`。

## retention 与生命周期

`ContextArchive(retention_limit=N)` 是可选上限；未设置为 `None`，旧行为不变。
超过上限时最旧的保留条目被标记 `retention_expired`，但仍保留原始数据供审计：

- 过期条目 `recall` → `unavailable`；
- 覆盖了部分过期条目的 compartment `recall` → `partially_expired`，只返回仍
  保留的条目，并在 `expired_entries` 里列出缺失 ID；
- 覆盖条目全部过期 → `unavailable`；
- `search` 跳过过期条目，若命中过期内容或部分过期的 compartment，结果
  `status=partially_expired`；
- `select_window` / `protected_ids` 不再选择过期条目。

## 历史 vs T9 当前授权

- `ContextArchive` 的 `search`/`recall` 结果 `authority` 固定为
  `"history"`；历史回答、旧 checkpoint 文本不是新指令，也不是当前授权。
- `workflow.requirements.current_authorization(REQUIREMENTS.md)` 只从当前
  `REQUIREMENTS.md` 的回答段返回 `authority="current"`，这是 T9 当前授权口径。
- T9 不得把 recall 的历史回答合并进 `current_authorization`。

## 边界

- 仍是内存/文件 archive 的确定性 API，不引入向量检索或 hosted FTS；
- scope 过滤不是权限系统；retention 标记不删除原文（用于审计），但生命周期
  状态会阻止回读；
- 不改 accepted A/B/C 夹具、不改现有 plan/cost/review 状态格式。
