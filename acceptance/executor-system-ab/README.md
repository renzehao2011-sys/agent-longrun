# Executor system A/B：executor_role vs v_lean（2026-12-27）

用户批准调整 `v_lean`/默认 system 后，对比生产 executor 新的角色 system
与旧 `v_lean` 槽。两者使用同样的 4 个固定任务、真实 `deepseek-flash`
executor、同样的 gates/verifier 路径（driver 自身 gates 为空，executor 内
pytest verify 开启）。

## 结果

| 项目 | executor_role | v_lean |
|---|---|---|
| system 字节 | 276 | 686 |
| system 哈希前缀 | `a2cc1f...` | `c506a1...` |
| 4 任务 | 4/4 done | 4/4 done |
| executor calls | 4 | 4 |
| tokens in/out（本地估算） | 1860/553 | 2268/612 |
| errors | 0 | 0 |

两者每个任务都是 1 次 mutate+verify，无协议错误、无重试；新角色 system
实际生效（记录到的 system 长度一致），legacy `slot="v_lean"` 仍可用。

## 边界

- 只有 4 个简单独立任务、每边 n=1，不能证明质量或长期稳定性更优；
- 这次只验证新默认路径能工作、system 更短、`v_lean` 仍可回退；
- 不宣称 T15/T24 整体验收通过。

复算：`script.py`、`result.json`、`run.log`、`ws/`、`MANIFEST.sha256`。
