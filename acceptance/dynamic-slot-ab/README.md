# 动态 system 槽位选择 pilot（2026-12-28）

## 规则

按金标难度动态选择 system：

- `L1` → 空 system（仅 user `PROTOCOL_HINT`）；
- `L2/L3` → `executor_role` 112 字符。

对照 `role`（全 executor_role）、`none`（全空 system）；26 个金标 × 3 组 ×
1 repeat = **78 次**真实 `deepseek-flash`。

## 结果

| 组 | 通过 | calls | tokens in | tokens out |
|---|---:|---:|---:|---:|
| role | 26/26 | 32 | 32945 | 48735 |
| none | 26/26 | 33 | 32104 | 46945 |
| dynamic | 25/26 | 34 | 35139 | 57419 |

- dynamic 唯一失败是 `g11_strict_order`，`E_UNPARSABLE`（6 calls）；它走的是
  `executor_role` 分支，`role`/`none` 组在同题均通过；这是单 repeat 下的随机
  失败，不能归因于选择规则本身，但也没有重复证据；
- 本轮看，静态 `none` 通过 26/26 且 token 最低；dynamic 在 L1 上省下 role
  前缀，但在 L2/L3 上仍带 role，加上运行波动，总 token 反而最高；
- 结论：**动态槽位在这批金标上没有收益**，不接入生产；默认继续
  `executor_role`，不动 legacy `v_lean`。

## 边界

- 只有 1 repeat、26 个自造金标，且此前无 system 仅 HINT 在 6 个金标上已验证；
  不能据 `none` 26/26 直接切默认；
- 动态规则仅按 `level` 字段，未覆盖真实任务复杂度/风险；
- 继续做需要更多任务来源或更稳定的规则特征，当前不建议追加。

复算：`script.py`、`result.json`、`run.log`。
