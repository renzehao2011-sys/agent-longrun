# T31-d 新核心真实模型 smoke（2026-12-26）

这组证据验证 **T31-d 自有 `core/`** 在真实模型上的基本闭环；不是 T15
整体验收，也不改变 `acceptance/runs/{a,b,c}` 的 accepted 夹具。

## 运行方式

使用仓库 `37fa9c7`（T31-d5 已移除 vendor 后的新核心），模型
`deepseek-flash`、`v_lean`、`reviewer=auto`、`review_mode=milestone`；
在 `/tmp` 新目录重建初始失败工作区并运行，完成后把关键产物复制到本目录。

```bash
cd /root/workspace/pap-longrun
python3 tools/rerun_real.py --tasks c \
  --base-dir /tmp/t15-core-smoke-c --max-steps 6
python3 tools/rerun_real.py --tasks a b \
  --base-dir /tmp/t15-core-smoke-ab --max-steps 12
```

`summary-c.json` / `summary-ab.json` 是原运行脚本的汇总；`a/`、`b/`、`c/`
各含 `cli.log` 与 `ws/` 运行产物。入库时排除了 `__pycache__`、
`.pytest_cache`、`*.pyc`、`app.db`、`cost.run`。

## 结果

| 任务 | 初始问题 | 最终测试 | 执行调用 | tokens in/out | 审查 verdict | 审查 findings |
|---|---|---|---:|---|---|---|
| A | order / access_log / task_queue | 30 passed | 12 | 35544 / 17899 | PROCEED | 0 |
| B | report / shapes / pricing | 56 passed | 7 | 19001 / 5796 | PROCEED | 1（`peak_surcharge` minor，已知 T15-F3 旧口径） |
| C | mod_1 / mod_2 / mod_3 | 6 passed | 7 | 8600 / 3785 | PROCEED | 0 |

- 三条运行均 exit_code=0；测试文件与初始夹具逐字节一致（未修改测试）。
- A 的 T3 走了 observe / bad_source_retry / fmt_error / observe 回填后
  PASS，验证了格式错误、坏源码和观察次数上限的实际路径。
- B 的审查 finding 与 accepted B 的已知 minor（`peak_surcharge` 旧口径）
  同源，不是新核心新增回归。
- `ws/source.history/*.json` 是 executor 记录的 pre/post 源码快照。

## 校验

```bash
cd /root/workspace/pap-longrun/acceptance/t31d_smoke
sha256sum -c MANIFEST.sha256

cd /root/workspace/pap-longrun/acceptance/t31d_smoke/a/ws
python3 -m pytest tests -q       # 30 passed
cd ../../b/ws && python3 -m pytest tests -q   # 56 passed
cd ../../c/ws && python3 -m pytest tests -q   # 6 passed
```

## 边界

- 这是新核心的 **smoke/同题复跑**，不是 T15 长程整体验收；accepted A/B/C
  仍保留为旧 backend 历史证据，未覆盖。
- 不宣称 T20/T19 整体通过、T15 R2 完成或 T9/T7 已接线；T24 阈值仍未校准。
- 原始 `/tmp/t15-core-smoke-*` 目录不是权威证据；以本目录固定副本和
  `MANIFEST.sha256` 为准。
