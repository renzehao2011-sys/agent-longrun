# T9 真实多轮 questioner→clarify→planner→executor 验收（2026-12-31）

## 设置

两个小仓库（`Counter.reset()` 返回值语义未定；`tests/test_a.py` 断言返回 None）
均使用真实 `deepseek-flash` 的 questioner / clarify / executor；单个场景用真实
initial planner，多轮场景为稳定触发第二次澄清，initial planner 与
short planner 使用受控脚本，但 questioner、clarify、executor 仍是真实模型。

## 结果 1：单轮澄清 + 真实 planner 执行

- `prepare=ready`；questioner 提出 1 个问题（字段
  `Counter.reset.return_value`），clarify 按默认值写 `A1`（source=ASSUME）。
- planner 生成 T1 且 `requirement_refs=["A1"]`；executor 1 call 完成，
  最终源码 `reset()` 返回 None，`tests/test_a.py` 通过。
- REQUIREMENTS.md / ASK_QUEUE.md 均生成。3 calls、weighted 151,424。

## 结果 2：执行期 short planner gaps 触发第二轮澄清

- 初始 round 的真实 questioner 提出 `reset_return` 问题 → `A1`；T1 完成。
- T1 完成后 short planner 第一次返回 gaps：
  `Counter.snapshot()` 的返回格式（dict 还是 list）未定。
- driver 在 replan 中再次调用真实 questioner；它提出 `snapshot_return`
  问题，clarify 写 `A2`（source=ASSUME，默认 dict），并保留 A1 不覆盖。
- short planner 第二次返回 T2（`requirement_refs=["A2"]`，done_when D2）；
  driver 的 `replan.clarified` 与 T2 完成均成功，最终 `Counter.snapshot()`
  是类方法并返回 `{"n": self.n}`，`tests/test_snapshot.py` 通过。
- 真实 questioner 2 次、executor 2 个任务共 6 calls、weighted 175,692；
  REQUIREMENTS 同时含 A1/A2，T1 refs A1、T2 refs A2。

## 判断与边界

- 验证了 T9 的真实初始澄清和**执行期再次澄清**：questioner→clarify→
  REQUIREMENTS→planner/short_planner 引用→executor 执行，前后需求不丢失、
  不覆盖；A2 的新答案确实传到了 executor（T2 的 requirement_refs + 真实
  返回 dict 的测试）。
- 多轮场景的 initial/short planner 为受控脚本（为稳定制造 gap，避免模型
  随机不报 gap）；questioner/clarify/executor 是真实模型。场景是自造小仓库，
  不等于真实项目长程验收；T20/T24/T15/R2 仍按 TODO 处理。
- 证据：`result.json`、`run.log`、`script.py`、`ws/single`、`ws/multi`。
