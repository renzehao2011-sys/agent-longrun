# 发布清单

> 适用范围：agent-longrun 每次版本发布。已有 tag 只读，不移动、不重建、不复用。
> 本次发布：**v1.2**（2027-01-02）；上一个已发布基线 **v1.1**（tag `v1.1`，2027-01-01）
> 保持不动；旧 tag（含 v1.0）不移动、不重建。

## 1. 离线门禁与 CI

- [ ] 仓库根 `./run.sh` 通过。它只跑离线测试和文档链接检查，不调用真实模型/QFP/长任务。
- [ ] 文档链接检查通过：`python3 tools/check_links.py`（默认覆盖 README.md、README.en.md、CHANGELOG.md、docs/、notebooks/）。
- [ ] `.github/workflows/ci.yml` 在 push/PR 上为绿：Python 3.12，`python -m pip install -r requirements.txt`，运行 `./run.sh`；工作流中不得出现真实模型密钥或真实调用。
- [ ] README / README.en.md / Notebook 的“当前离线门禁”数字与本次 `./run.sh` 实际输出一致；历史 CHANGELOG/证据中的旧数字不追改。
- [ ] acceptance/ 下的真实模型证据、MANIFEST 与复跑脚本不进入离线门禁。
- [ ] 证据 MANIFEST 只列已入库文件；不得引用 `.gitignore` 忽略的 `app.db` 等本机运行产物，干净检出必须可复算。

## 2. 版本号与发行内容

- [ ] CHANGELOG.md 新增对应版本条目，写明变更、证据入口和仍需人工确认/未宣称的边界。
- [ ] README.md / README.en.md 的当前版本、tag、离线门禁数字一致。
- [ ] Notebook（如有更新）仍是只读介绍，不引入真实模型输出。
- [ ] 默认值未被无证据改动：executor_role/text、reviewer auto、historian 8/2、max_turns=12。
- [ ] accepted A/B/C 夹具、T20 expected、legacy v_lean 686B、O4 审查正本保持不动。
- [ ] error-dataset 合并（如涉及）已有独立审查 + 人工审批记录；不在本仓改写权威错误集。

## 3. 证据与 known variance

- [ ] 相关证据已固定在 acceptance/<name>/，入口可在 docs/EVIDENCE_SUMMARY_2026-12-27.md 追溯。
- [ ] 证据包的 MANIFEST/校验命令可复算；失败尝试保留，不用成功结果覆盖现场。
- [ ] 明确记录 known variance 与未宣称边界（T20 随机波动、T24 有限样本、T15 后置项、独立 O4 尚未实现等）。
- [ ] 不把 `auto` reviewer 写成独立进程/真实工具型 subagent；不把验收结论外推到未验证项目。

## 4. tag 与推送（需用户确认）

- [ ] **接入主线（合并 main）前先对 wip 分支做一次整体 review**（用户 2027-01-02 要求）：记录审查范围、结论与未解决项；未完成 review 不合并。
- [ ] 确认发布 commit：`git status --short` 干净，`git rev-parse HEAD` 与预期一致。
- [ ] 只创建新版本 tag；禁止 `git tag -f` 或删除/重建已有 tag：
      `git tag -a vX.Y -m "vX.Y"`。
- [ ] 推送 main 与新 tag：`git push origin main`、`git push origin vX.Y`。
- [ ] 核对 tag 指向：`git rev-parse vX.Y^{commit}`；确认 tag 指向发布 commit。
- [ ] 确认 GitHub Actions 的 CI 为绿，且工作流没有调用真实模型。

## 5. 发布后

- [ ] 在 GitHub 核对 README、tag/release、CI 状态一致。
- [ ] 在 docs/TODO.md 更新状态与 handoff 注释（记录证据、决策、坑和下一步约束）。
- [ ] 任何与清单不一致的例外写明原因和后续修复项。

## 6. 禁止项（护栏）

- 不移动/重建已有 tag；不把真实模型实验加入离线门禁；不改 accepted A/B/C 夹具；不按模型输出改 T20 expected。
- 不提交或改动 `/root/workspace/agent-pap/concurrency.json` 等无关脏文件。
- 不把“计划/待做”写成“已完成”；未验证项保留明确边界。

## 7. 机器可读发布门禁（REL-GATE-1）

- [ ] 复制 [release_gate.template.json](../release_gate.template.json)，按本版本真实证据填写 `version` 与 7 项。
- [ ] 7 项 ID 必须齐全：`feature_completeness`、`core_path`、`regression_tests`、`architecture_consistency`、`error_dataset`、`documentation`、`release_status`。
- [ ] 每项写 `status`（`done` / `not_run` / `blocked`）、非空 `reason`、`evidence` 列表；`done` 至少有 1 条证据，未运行/阻塞写明原因与缺口。
- [ ] 运行 `python3 release_gate.py --manifest <release-gate.json>`；只有 exit 0 且 `overall == "done"`、`passed == true` 才可继续发布。
- [ ] CI 发布门禁 `.github/workflows/release-gate.yml` 在 `v*` tag push 和手动 `workflow_dispatch` 时运行；默认读取根目录 `release-gate.json`（也可在手动触发时指定 manifest 路径），缺失或未通过会阻断。
- [ ] `not_run` 不等于通过；存在强制项 `not_run`/`blocked` 时不得发布；工具输出 JSON 附入发布证据。
