# System 策略对照：role / v_lean / 无 system（2026-12-27）

## 目的

比较四种 system 策略，输出协议统一为文本三区信封：

1. `role`：当前默认 276B `executor_role` system
2. `v_lean`：旧 686B legacy slot
3. `no_system_hint`：system 为空，把 role 文本放进 user side `extra_user`
4. `no_system_only_hint`：system 为空，user 仅保留 `PROTOCOL_HINT`

6 个金标（`g01` 和 `g03` 短；`g12/g21/g23/g26` 较长/大文件），每组 2
repeats，共 **48 次**真实 `deepseek-flash` executor。

## 结果

| 组 | 通过 | calls | tokens in | tokens out | system 字符数 |
|---|---:|---:|---:|---:|---:|
| role | 12/12 | 14 | 22890 | 7853 | 112 |
| v_lean | 12/12 | 14 | 24318 | 11658 | 290 |
| no_system_hint | 12/12 | 15 | 24577 | 10274 | 0 |
| no_system_only_hint | 12/12 | 14 | 22036 | 6575 | 0 |

四组全部通过，无 abort；只有 `no_system_hint` 出现过一次
`bad_source_retry`（多 1 次调用）。

## 观察

- 这 6 个金标上，**无 system、仅 `PROTOCOL_HINT` 也全部可用**，且总 tokens
  最低（22036/6575）；
- `role` 比 `v_lean` 更省（system 276B vs 686B），验证前一轮换默认的方向；
- 无 system 可能依赖任务简单/协议提示足够强，不能证明长程/复杂任务同样安全；
  当前默认继续保留 `executor_role`，不据 48 次小样本切无 system；
- 这条与动作协议/报告层 A/B/C 是不同实验轴，不能混在一起下结论。

复算：`script.py`、`result.json`、`run.log`。
