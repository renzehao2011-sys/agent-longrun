# 真实长任务运行夹具（T15/T20）

这里固定了 T15 三条真实模型长任务的 accepted 运行产物，来源是
`/tmp/t15-acceptance/`：

| 目录 | 来源 | 说明 |
|---|---|---|
| `a/` | `/tmp/t15-acceptance/a4/` | 长任务 A：order / access_log / task_queue，30 tests passed |
| `b/` | `/tmp/t15-acceptance/b/` | 长任务 B：report / shapes / pricing，56 tests passed |
| `c/` | `/tmp/t15-acceptance/c/` | 长任务 C：mod_1 / mod_2 / mod_3，6 tests passed |

`/tmp/t15-acceptance/` 下的 `a/`、`a2/`、`a3/` 是 A 的旧尝试，不是本次
人工复核接受的版本，未入库。

## 每个目录包含

- `task.txt`、`gates.yaml`、`plan.md`、`plan.events.jsonl`、`plan.history/`；
- `decisions.json`、`run.log.md`、`reviews/`；
- `src/`、`tests/` 的最终源码与测试。

## 已排除

- `__pycache__/`、`.pytest_cache/`、`*.pyc`；
- `app.db`：三条运行里的 agent-pap SQLite store，入库前核对过所有表均为
  0 行，属于空运行状态，不是人工复核证据。

## 人工复核相关事实

- A 同时保留旧的无任务范围审查 `reviews/R1.json`（ASK_ME）和带任务范围
  的 `reviews/R-T3-6-1797746284070309661.json`（PROCEED）；两个
  task_queue 既有缺陷登记为 T15-F1/T15-F2 deferred。
- B 的 `reviews/R-T3-6-1797746324076609646.json` 指出
  `peak_surcharge()` 旧口径（correctness minor），人工接受
  `total_bill()` 修复并登记 T15-F3 deferred。
- C 的 `tests/test_mod_3.py` 是人工复核补上
  `safe_div(6, 2) == 3.0` 断言后的版本；补断言前的还原样本在
  `acceptance/real/tests/test_mod_3_before.py`，审查报告是
  `reviews/R-T3-6-1797746391801372641.json`。
- 三条任务的运行方式与人工复核结论见 `docs/T15_ACCEPTANCE.md`。

## 初始工作区重建

原始临时 setup/run 命令没有保存成脚本，但从仓内固定来源可以重建初始
工作区：A/B 来自 `vendor/agent-pap/golden/cases/g21..g26` 的 `base`/`test`，
C 来自 `vendor/agent-pap/pap/step_run.py` 的 broken 定义与
`acceptance/real/tests/test_mod_3_before.py`。`reproduce_initial.py`
只写初始失败工作区以及该运行的 `task.txt`/`gates.yaml`，不调用模型，
也不冒充已复现真实模型运行：

```bash
cd /root/workspace/agent-longrun/acceptance/runs
python3 reproduce_initial.py a /tmp/t15-initial-a
python3 reproduce_initial.py b /tmp/t15-initial-b
python3 reproduce_initial.py c /tmp/t15-initial-c
```

验证初始状态应为 A `5 failed, 25 passed`、B `6 failed, 50 passed`、
C `4 failed, 2 passed`；最终夹具则分别 30/56/6 passed。

## 一键真实模型复跑（T15-F4）

`tools/rerun_real.py` 用当前默认真实模型设置一键重建 A/B/C 初始工作区并调用
`t15_cli.py`；默认开启 `--headless --yes --run --steps 12
--review-mode milestone --reviewer auto`，使用 `deepseek-flash` / `v_lean`。
它会调用真实模型、消耗 API，不修改 `acceptance/runs/` 下的 accepted 夹具：

```bash
cd /root/workspace/agent-longrun
python3 tools/rerun_real.py
python3 tools/rerun_real.py --tasks a c
python3 tools/rerun_real.py --base-dir /tmp/t15-rerun-20261221
python3 tools/rerun_real.py --dry-run --base-dir /tmp/t15-dry-run
```

- 默认生成新的临时目录；指定 `--base-dir` 时目录必须不存在，避免覆盖。
- 每个任务重建到 `<base>/<kind>/ws/`，CLI 输出存 `<base>/<kind>/cli.log`，
  汇总写 `<base>/summary.json`（模型、slot、reviewer、退出码、命令）。
- 任意任务非 0 退出时脚本返回 1；先看 summary 和该任务 cli.log。
- 这是“用当前代码/模型复跑”，默认设置与 accepted 运行一致，但模型结果
  仍可能非确定性；accepted 原始启动命令未单独保存的历史事实不再阻塞。

## 校验与复跑

校验完整夹具：

```bash
cd /root/workspace/agent-longrun/acceptance/runs
sha256sum -c MANIFEST.sha256
```

验证最终源码/测试：

```bash
cd /root/workspace/agent-longrun/acceptance/runs/a
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider tests -q

cd /root/workspace/agent-longrun/acceptance/runs/b
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider tests -q

cd /root/workspace/agent-longrun/acceptance/runs/c
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider tests -q
```

预期分别 `30 passed`、`56 passed`、`6 passed`。`acceptance/real/` 是
QFP 真实 holdout 的源码/测试证据副本；`acceptance/runs/` 是完整运行
产物，两者用途不同，不要互相替代。
