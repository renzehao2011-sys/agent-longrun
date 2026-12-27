# Executor system：从 v_lean 槽到角色提示词（2026-12-27）

用户批准调整 `v_lean`/默认 system 后，生产 executor 的默认 system 改为
**角色作用域的 `executor_role`**；`v_lean` 槽及其 686B 冻结字节继续保留，
可通过显式 `slot="v_lean"` 复现和做对照，不删除历史证据。

## v_lean 原来解决什么

- 给 executor 一个固定 system 前缀：公共 control law（能 verify 就别问、
  没 verify 不许自称完成、输出只留路径/哈希/数字/断言）＋精简槽说明。
- 不携带 ENVELOPE/TOOLS/context_pack，信封格式由 user 侧 `PROTOCOL_HINT`
  补；固定前缀也为 prompt cache 提供可复现字节。

## 其他替代方案

1. **角色作用域 system（本次采用）**：executor 只保留当前任务与输出协议
   的角色边界；格式/验证交给已有 HINT、协议 parser、verifier、gates。
2. **无 system，全部放 user HINT**：最省固定前缀，但失去角色边界，且每次
   任务都要重复 system 语义；本次不做。
3. **结构化输出 / 工具调用 / JSON schema**：由提供方约束格式，理论上比
   natural-language HINT 更硬；需要改 `core.llm` 和协议/parser，本轮不引入。
4. **动态槽选择**：按任务选 v_simple/v_project/v_rich/v_agent；目前只有一个
   executor 角色，且会增加测试分支，暂不采用。
5. **更多代码执行约束**：把可机检规则继续下沉到 parser/worker/gates（已经是
   当前方向）；本次 role prompt 不再重复描述具体格式规则。

## 当前实现

- 新增 `core.system.build_executor_system()`：276 bytes，sha256
  `a2cc1f72afc2cd00537f27364c2d7300cddc3d378030c9372bce7e56262ec87c`；
  只包含角色边界，不含 CONTROL LAW / ENVELOPE / TOOLS 段。
- `core.executor.make_step_executor` 默认 `slot="executor_role"`；显式
  `slot="v_lean"` 仍使用冻结的 686B legacy system。
- `t15_runtime.build_t15_runtime` / `t15_cli --slot` 的默认值改为
  `executor_role`；`golden/run.py` 的 assemble 记录同步。
- `v_lean` 的 686B 字节、sha256 和 `build_system("v_lean")` 未改动；
  legacy 对照仍可复现。

## 真实 A/B

证据：[acceptance/executor-system-ab/README.md](../acceptance/executor-system-ab/README.md)。
4 个固定小任务，真实 `deepseek-flash` executor，两种 system 各 1 轮：
两者 4/4 done、每次任务 1 次调用；`executor_role` system 276B，
`v_lean` 686B；本地估算 tokens_in 1860 vs 2268。样本很小，不宣称质量更优，
只验证角色 system 路径可工作且不改变任务完成。

## 边界

- 这是默认 system 的工程设计变更，不是 T15/T24 验收结论；仍不宣称整体
  长程验收通过。
- 若后续需要对比更多模型/任务或切换结构化输出，应另做受控 A/B；
  `v_lean` 保留可回退。

## 后续 system 策略对照（2026-12-27）

又比较了 6 个金标×2 repeats 的四组：role（当前）、v_lean、无 system 且
role 文本放 user hint、无 system 仅 `PROTOCOL_HINT`。48 次全部通过；
无 system 仅 HINT 总 tokens 最低，role 低于 v_lean。样本仍小，默认保留
role；详见 [acceptance/system-strategy-ab/](../acceptance/system-strategy-ab/README.md)。
tool calling、动态槽、更多代码约束不在该实验中，已拆 TODO。
