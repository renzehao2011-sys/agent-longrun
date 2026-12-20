# T20 checkpoint Q-FP 语料（2026-12-20）

## 当前语料

`review_qfp.py` 中 12 个 case：

- 8 个合成 case（4 dev + 4 holdout）；
- 4 个真实长任务 holdout case：A、B、C 补测试前、C 补测试后。

真实 case 现在同时提供变更源码和只读测试证据（`ReviewRequest.evidence_paths`）：

| id | 来源 | 预期 | 证据 |
|---|---|---|---|
| `real_a4_task_queue` | 长任务 A 的 T3 | 无 finding，PROCEED | `tests/test_task_queue.py` 12 passed |
| `real_b_pricing` | 长任务 B 的 T3 | `correctness`（`peak_surcharge` 口径，minor），PROCEED | `tests/test_pricing.py` 24 passed |
| `real_c_mod3_before_test` | 长任务 C 的 T3（补测试前） | `test-evidence`，PROCEED | `tests/test_mod_3.py`（before）2 passed，缺少 `(6,2)` 直接断言 |
| `real_c_mod3_after_test` | 长任务 C 的 T3（补测试后） | 无 finding，PROCEED | `tests/test_mod_3.py`（after）2 passed，已有 `(6,2)` 断言 |

## 标签冻结与来源（T20-N1）

- **B 保留 `correctness` 预期**：来源是归档审查
  `reviews/R-T3-6-1797746324076609646.json` 的 F1（`peak_surcharge()` 与
  `total_bill()` 尖峰口径不一致，minor）。人工复核已接受 B 的
  `total_bill()` 修复并把该旧口径登记为 `T15-F3` deferred；QFP 检查的是
  reviewer 能否报出范围内的 minor，而不是该节点是否必须阻塞，所以 expected
  finding 仍是 `correctness`、expected verdict 仍是 `PROCEED`。
- **C 拆成 before/after**：
  - before 的 `test-evidence` 来自归档审查
    `reviews/R-T3-6-1797746391801372641.json` 的 F1（测试只断言
    `safe_div(6, 3) == 2.0`，缺少验收判据要求的 `(6, 2)` 直接断言）；
  - after 来自人工复核补上 `assert safe_div(6, 2) == 3.0` 后的最终节点，
    预期无 finding；
  - before 的测试夹具按归档报告 F1 的记载还原，原文件未保留，详见
    `acceptance/real/README.md`。不能继续用旧标签把“最终源码 + 6 passed”
    标成 `test-evidence`。
- **A 无 finding**：人工复核接受了 `next_delay` 修复；`task_queue` 的两个
  既有缺陷（`put()` 重复 id、并发上限文档/实现不一致）登记为
  `T15-F1`/`T15-F2`。QFP 的 expected 依据这些人工记录，不按当前模型输出
  反改。
- 所有 expected 都来自已有归档审查与人工复核记录；没有把 expected 改成
  模型当前输出以“过门”。

## 本轮整体 review 发现与修正（T20-N2/N3）

1. **缺少只读证据路径**：此前 `ReviewRequest` 只有 `changed_paths`，
   QFP 真实 case 也没有测试文件；reviewer 看不到测试断言却要被要求报
   `test-evidence`。已给 `ReviewRequest`/`run_checkpoint_review` 增加
   `evidence_paths`，model reviewer 把变更文件和测试/验证证据分区送入
   prompt（每文件最多 12000 字符），T15 driver 从 `task.verify`/
   `done_when`/`title` 推导存在的测试文件作为只读证据。
2. **C 标签与题面不一致**：旧 case 用最终源码、`6 passed` 却期望
   `test-evidence`。已按 before/after 拆分，测试文件进入证据，gate 输出
   改为该测试文件实际的 `2 passed`。
3. **prompt 声明与实现不一致**：prompt 写“每文件截断到 4000 字符”，代码
   实际是 12000；已改为共享常量 `MAX_EXCERPT_CHARS`。
4. **prompt 校准**：
   - 范围内 minor（含同模块共享口径的未改函数/docstring/旧测试不一致）
     即使 verdict=PROCEED 也必须进 findings；
   - 未提供测试文件不能直接报 `test-evidence`；门禁 fail 本身仍必须报
     `test-evidence`；提供测试文件且覆盖验收判据时不报；
   - 无 claim/decision 输入不因缺失报 claim/assumption；
   - 实现与判据不符优先 `correctness`，不用 `requirement` 替代；
   - 可直接定位的 minor 口径不一致记 minor + PROCEED，不因此给
     `ASK_ME`；`ASK_ME` 留给真正需要人工取舍的高影响情况。
5. **审查协议文档**同步说明 `evidence_paths` 只读用途和门禁 fail 口径。

## 最新校准

真实模型 `deepseek-flash`，`repeats=3`，最终 36 trials：

```text
假阳性            0/18
检出              18/18
定位召回          18/18
定位精确率        18/18
正确部分保留率   234/234
action 一致       36/36
完整匹配          36/36

holdout（8 case，含 4 真实，24 trials）:
假阳性            0/12
检出              12/12
定位召回          12/12
定位精确率        12/12
正确部分保留率   156/156
action 一致       24/24
完整匹配          24/24
```

真实 holdout 的 4 个 case × 3 repeats 全部完整匹配（12/12），包括此前
失败的 B 和 C。最终结果前的两次校准记录也保留：

```text
第 1 次（evidence paths + 初版 prompt）：33/36，合成 gate_fail 3 次漏报/误分类；
第 2 次（补“门禁 fail 仍报 test-evidence”）：35/36，B 1 次给 ASK_ME；
第 3 次（补“minor 口径不一致不给 ASK_ME”）：36/36。
```

## 判断与边界

- T20-N1..N4 已完成：真实 holdout 标签冻结/拆分、只读 evidence paths、
  prompt 校准、QFP 复跑通过。
- **仍不宣称 T20 整体通过**：真实 holdout 仍只有 3 条长任务拆出的 4 个
  case；缺少更大规模、独立人类标签的真实 plan/diff 语料；model reviewer
  仍不是能读仓库/跑检查的工具型只读子 agent。
- 已知未覆盖项：
  - QFP 真实模型调用尚未计入 T15 cost ledger；
  - QFP 只统计 category 与 verdict，不度量 finding 的 severity；
  - 仓库根直接 `pytest` 会收集 `vendor/agent-pap` 的测试，项目自身测试
    命令仍是 `python3 -m pytest tests -q`（本轮 109 passed）。
- 下一步按 T20-N5：先扩更多真实 plan/diff holdout，再接工具型只读
  reviewer；T19/T10 继续后置。

## 复跑

```bash
cd /root/workspace/pap-longrun
python3 review_qfp.py --repeats 3
python3 -m pytest tests/test_review_qfp.py -q
python3 -m pytest tests -q
```
