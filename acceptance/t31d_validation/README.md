# T31-d 新核心真实模型多轮验证（2026-12-26）

在 T31-d 自有 `core/` 上，对 A/B/C 三题做了 3 轮真实模型复跑（模型
`deepseek-flash`、`v_lean`、`reviewer=auto`、`review_mode=milestone`），
并单独用真实模型验证了重写后的 golden runner（g01 ×3）。

这不是 T15 整体长程验收，也不覆盖 `acceptance/runs/{a,b,c}` 旧 backend
accepted 夹具；它是新核心在同一批任务上的稳定性与人工复核证据。

## 运行方式

```bash
cd /root/workspace/pap-longrun
python3 tools/rerun_real.py --tasks a b c \
  --base-dir /tmp/t15-core-repeat2 --max-steps 12
python3 tools/rerun_real.py --tasks a b c \
  --base-dir /tmp/t15-core-repeat3 --max-steps 12
```

第 1 轮（smoke）证据在 `acceptance/t31d_smoke/`；本目录保存第 2/3 轮：
`repeat-2/`、`repeat-3/` 各含 `summary.json`、`cli.log`、`ws/`（plan、
reviews、cost、source.history、src、tests 等；已排除缓存、`app.db`、
`cost.run`）。`golden-g01/results.json` 是 golden runner 真实验证记录。

## 三轮结果汇总

| 轮次 | A 测试 | B 测试 | C 测试 | 执行 calls | tokens in/out | O4 审查 |
|---|---|---:|---:|---:|---|---|
| 第 1 轮 smoke | 30 passed | 56 passed | 6 passed | 26 | 63145 / 27480 | 3×PROCEED，1 条已知 B minor |
| 第 2 轮 | 30 passed | 56 passed | 6 passed | 24 | 56930 / 15546 | 3×PROCEED，0 findings |
| 第 3 轮 | 30 passed | 56 passed | 6 passed | 23 | 55200 / 14747 | 3×PROCEED，0 findings |
| **合计** | **3/3** | **3/3** | **3/3** | **73** | **175275 / 57773** | **9/9 PROCEED** |

## 人工核验结论

- 9 份 O4 审查报告全部 `verdict=PROCEED`、`gate=pass`、
  `human_required=false`；唯一 finding 是第 1 轮 B 的
  `peak_surcharge` correctness minor（旧 T15-F3 已登记口径），第 2/3 轮
  B 未再报；没有新的审查失败或升级。
- A/B/C 三轮最终测试均为 30/56/6 passed，exit_code 均为 0；测试文件与初始
  夹具逐字节一致（C 的 `test_mod_3.py` 对齐 `acceptance/real/tests/test_mod_3_before.py`）。
- 成本账本 73 条 executor/planner/questioner/reviewer/short_planner 调用
  全部 `ok`，无 LLM 错误；A 在真实运行中触发过 observe / fmt_error /
  bad_source 回填后恢复 PASS。
- 局限：仍是同 3 条简单任务、单一模型与一次重复；不能替代 T15 整体长程
  验收，也不覆盖 T20/T19 整体口径。

## golden runner 真实验证

`golden-g01/results.json`：g01 用新 `golden/run.py` 真实模型跑 3 次，
3/3 PASS，p1=1.00、P3=1.00（1 组）；每次 1 个模型 call，tokens_out
约 410/468/430。它验证了重写后的 golden runner 与 p1/P3 工具真实可用；
不是完整 26 条金标基线，也不能据此宣称模型能力提升。

## 校验

```bash
cd /root/workspace/pap-longrun/acceptance/t31d_validation
sha256sum -c MANIFEST.sha256

cd repeat-2/a/ws && python3 -m pytest tests -q   # 30 passed
cd ../../b/ws && python3 -m pytest tests -q      # 56 passed
cd ../../c/ws && python3 -m pytest tests -q      # 6 passed

# repeat-3 同理
```

## 边界

- 不覆盖 `acceptance/runs/{a,b,c}`；原 accepted 仍是旧 backend 历史证据。
- 不宣称 T15 整体验收、T15 R2、T19/T20 整体验收或 T9/T7 已接线。
- 原始 `/tmp/t15-core-repeat*` 与 `/tmp/t15-core-golden-g01*` 不是权威证据；
  以本目录固定副本与 `MANIFEST.sha256` 为准。
