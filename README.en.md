# agent-longrun

**A long-running agent engineering project for planning, executing, reviewing, and reworking toward a sustained goal.**

[简体中文](./README.md) ｜ English

![Version](https://img.shields.io/badge/version-v1.2-2563eb)
![Offline gate](https://img.shields.io/badge/offline%20gate-534%20passed-16a34a)
![Python](https://img.shields.io/badge/python-3.12-3776ab)
![License](https://img.shields.io/badge/license-MIT-0f766e)
[![Notebook](https://img.shields.io/badge/notebook-v1.1%20overview-8b5cf6)](./notebooks/agent-longrun-v1-overview.ipynb)

> **agent-longrun** is an experimental engineering project for long-horizon software tasks:
> clarify requirements and acceptance criteria first, build a recoverable plan, execute in a
> constrained workspace, pass gates and checkpoint reviews, and then use evidence to decide
> whether to continue, finish, rework, or hand control to a human.
>
> It does not treat “looks like code in one answer” as completion. **Traceable plan state,
> execution results, review records, and cost** matter as much as the code itself.

## v1.2 at a Glance

| Item | Status |
|---|---|
| Release | **v1.2**, 2027-01-02, tag `v1.2` |
| Offline gate | **534 passed** (`./run.sh`, no real model calls; includes document-link checks) |
| Scope | Planning P0/P1/P2 loop: key nodes/windows/ASK/decision production, GATE-2 O4+HITL approval and irreversible protection, T22 controlled recovery, REL-GATE-1 release gate |
| Real-model validation | `deepseek-flash` small T15 smoke and ASK/decision/replan/HITL risk reviewer calibration; evidence in [real-smoke-2027-01-02](./acceptance/real-smoke-2027-01-02/RESULT.md); v1.1 two-project real evidence retained |
| Default stack | Unchanged: `core/` own core, text, reviewer `auto`, historian `8/2`, `max_turns=12`, WINDOW-1 prompt caps 3/40/12000 |
| Position | **Not a general one-click agent**; optional enhancements and non-claims are below / in [TODO.md](./docs/TODO.md) |

> [!NOTE]
> v1.2 adds the planning loop and release gate on top of v1.1; real-model
> experiments still do not enter the offline gate. See
> [docs/RELEASE_NOTES_v1.2.md](./docs/RELEASE_NOTES_v1.2.md).

## v1.1 at a Glance

| Item | Status |
|---|---|
| Release | **v1.1**, 2027-01-01, tag `v1.1` |
| Offline gate | **534 passed** (`./run.sh`, no real model calls; includes document-link checks) |
| Scope | Core optimizations: T15-R6/R7, opt-in independent O4 reviewer, P2 real evidence, run tools/summary/OBS-RECEIPT; later candidate experiments are not part of this release |
| Real-project acceptance | **T15 / official R2 accepted**: agent-longrun `d70e62a` 4/4 done, 4/4 O4 PROCEED, 41 tests; agent-pap `eb61947` 6/6 done after review-driven rework, latest O4 all PROCEED, 54 tests; user-confirmed 2027-01-01 |
| Review baseline | **T20 21-case** baseline closed: auto 62/63, model 61/63; false positives 0/36, action 63/63 |
| Default stack | self-owned `core/`, `executor_role` / text, reviewer `auto`, planner/reviewer `json_object`, historian `8/2`, `max_turns=12` |
| Positioning | **not a general one-click agent**; see [Boundaries and non-claims](#boundaries-and-non-claims) |

> [!NOTE]
> v1.1 results come from fixed, reviewable real-model evidence in this repository.
> Real-model experiments are not part of the offline gate; the offline gate runs only
> this repository’s tests and document-link checks (currently 534 passed).

## Why This Project

Long-horizon tasks often fail for reasons other than a single bad code edit:

- execution starts before requirements are clear;
- the initial plan lacks acceptance criteria, or the goal quietly drifts;
- plans change without approval records, or cannot be recovered after a crash;
- tests pass while the code violates the task contract;
- a review appears to pass, but the patch bypasses a gate or writes outside scope;
- cost, calls, and failure causes are hard to trace.

agent-longrun addresses these risks with **structured state, explicit gates, and auditable evidence**:

- **Clarify before planning**: questioner → clarify → `REQUIREMENTS.md`; no execution with missing answers.
- **Visible goal drift**: compare NOW with approved `done_when` at each step: WARN / REVISE / HUMAN.
- **Constrained execution**: only declared paths are writable; tests are read-only by default; pre/post source snapshots are kept.
- **Review separate from execution**: checkpoint review emits findings, preserves, and verdicts, and can trigger rework or rollback.
- **Recoverable state**: plan state, events, decisions, review queue, cost ledger, and context archive are persisted.
- **Claims with boundaries**: every capability distinguishes “verified”, “evidence exists but still varies”, and “not yet claimed”.

## Core Loop

```mermaid
flowchart LR
  A[Task / Goal] --> B[T9 requirement clarification]
  B --> C[T15 initial plan + user confirmation]
  C --> D[T15 sliding-window execution]
  D --> E[core executor<br/>limited writes / runner / verify]
  E --> F[O3 gates]
  F --> G[O4 checkpoint review]
  G -->|PROCEED| H[continue / complete]
  G -->|ASK_ME / REVISE| I[human handling / rework]
  I --> C
  D -.-> J[T7 ContextArchive<br/>pressure / historian]
```

The main decision chain of one `run_step`:

1. **Goal-drift check**: T19 checks whether the current task still maps to approved `done_when`.
2. **Requirement check**: if a task references an unanswered `A<n>` requirement, execution-phase clarify runs first.
3. **Constrained execution**: the executor works within declared paths through runner/verify and records turns, actions, and pre/post snapshots.
4. **O3 gates**: gates run for the task scope/file scope.
5. **O4 review**: model/auto reviewer receives read-only evidence and returns findings and a verdict.
6. **State transition**: on success, evidence is recorded and work continues; otherwise the item goes to the review queue, rework, or human handling.

T7 spans the execution phase: observations enter ContextArchive, pressure reclaims old entries, historian compresses old entries, and the archive persists across steps.

## Architecture

| Layer | Main modules | Responsibility |
|---|---|---|
| Execution core | `core/` | three-section protocol, system construction, LLM/cost wrapper, workspace worker, multi-turn runner/verify, executor, context bridge |
| Requirements & context | `workflow/` | T9 questioner/clarify/requirements; T7 ContextArchive, pressure, historian, context policy |
| Planning & orchestration | `plan_state.py`, `planning_loop.py`, `planner_adapter.py`, `t15_driver.py`, `t15_runtime.py` | plan.md, DAG/readiness, initial multi-round planning, sliding-window short replan, driver and runtime wiring |
| Review & quality | `checkpoint_review.py`, `reviewer_adapter.py`, `review_queue.py`, `review_qfp.py`, `tool_reviewer_adapter.py` | checkpoint review source of truth, model/auto reviewer, review queue, QFP corpus and metrics |
| Goal & human control | `goal_drift.py`, `decision_gate.py`, `decision_store.py`, `human_queue.py`, `ask_queue.py`, `t15_human.py` | T19 goal drift, O6 decisions, human escalation, human review/decision/ASK entry points |
| Recovery & audit | `t15_driver.py`, `cost_ledger.py`, `operation_log.py`, `error_registry.py` | pre/post snapshots, rollback, review-only recovery, cost, operation log, error candidates |
| Evidence & tooling | `tests/`, `golden/`, `acceptance/`, `tools/` | offline tests, golden cases, real-model evidence, rerun tools |

## Key Capabilities

| Capability | What is implemented | Boundary |
|---|---|---|
| **T9 requirement clarification** | questioner → clarify → `REQUIREMENTS.md` / `ASK_QUEUE.md`; requirement refs checked before execution; short-planner gaps can trigger another clarification round | Real multi-round acceptance uses a small synthetic repo with scripted planner(s); not a naturally triggered real-project trajectory |
| **T15 sliding-window planning + driver** | initial planning, user confirmation, DAG, budget, acceptance criteria, short replan, plan events, crash recovery, human entry points | T15-R6/R7 handled (O4 triggers narrowed to marked_done/milestone; O6 milestone/budget wired); T22 minimal controlled full-auto is opt-in on the wip branch (off by default); T10/T26 remain deferred |
| **T7 context stack** | observation archive, pressure/reclaim, historian compression, archive persistence across steps, cost accounting | Default 8/2 remains; more real projects/pressure windows need long-term calibration |
| **O3/O4 review** | scope gates, checkpoint review source of truth, findings/verdict, review queue, auto/model reviewer, experimental independent-process read-only reviewer, human entry points | Independent reviewer is opt-in; T20 21-case 61/63 and two real-project rechecks recorded, default switch not done |
| **T19 goal drift** | exact NOW/done_when mapping; WARN / REVISE / HUMAN; approval and reproject | Natural trigger frequency in real projects still needs long-term observation |
| **O6 decisions & human queue** | DecisionGate, progress (step/artifact/milestone/budget), review queue, ASK/Decision human handling, requirement backfill | Does not replace human approval; high-risk changes are not auto-approved |
| **Recovery & rollback** | pre/post source snapshots, review REVERT rollback, recovery from plan + events after kill -9 | Not a full filesystem snapshot; complex merges still need humans |
| **Cost & evidence** | `cost.jsonl` by component/stage; real-model evidence separated from the offline gate | Real-model results do not enter the offline gate |

## v1.1 Highlights

v1.1 adds T15-R6/R7 wiring, an opt-in independent read-only O4 reviewer,
fresh T24/T9/T19 real evidence, run tools/summary, and run receipts on top of
v1.0. Default runtime settings are unchanged.

| Validation | Result | Evidence |
|---|---|---|
| **T15 full runtime, two projects** | agent-longrun `d70e62a`: 4/4 done, 4/4 O4 PROCEED, 41 tests; agent-pap `eb61947`: 6/6 done after T4/T5/T3 review-driven rework, latest O4 all PROCEED, 54 tests; T15/R2 user-accepted 2027-01-01 | [t15-fullruntime](./acceptance/t15-fullruntime-2026-12-31/README.md) |
| **T20 21-case baseline** | auto 62/63 (98.4%), model 61/63 (96.8%) exact match; false positives 0/36, action 63/63; closed at false-positive 0, action 100%, exact match ≥90%, with known variance retained | [t20-21case](./acceptance/t20-21case-2026-12-31/README.md) |
| **T9 real multi-round** | single-round questioner→clarify→planner→executor completed; after T1, a short-planner gap triggered a second real questioner round; A1/A2 both preserved and referenced by T1/T2 | [t9-multiturn](./acceptance/t9-multiturn-2026-12-31/README.md) |
| **T19 three levels** | WARN continues; 3 unmapped steps block at REVISE then recover; two approved done_when changes after REVISE enter HUMAN and reproject; real full-runtime runs had 0 drift false positives | [t19-goal-drift](./acceptance/t19-goal-drift-2026-12-31/README.md) |
| **T24 threshold repeats** | agent-longrun 4 tasks, four thresholds × 3: 8/2 3/3 and lowest mean cost; 4/2 3/3 but costlier; 16/4 and 2/1 each 2/3; agent-pap 6 tasks both 6/6 for 8/2 vs 4/2, 8/2 cheaper | [t24-real-repeats](./acceptance/t24-real-repeats-2026-12-31/README.md) / [agent-pap threshold](./acceptance/t24-agent-pap-threshold-2026-12-31/README.md) |
| **T15 recovery edge fixes** | unique active task without `now` now resumes automatically; source history records only actually changed paths, avoiding false rollback conflicts from unrelated later changes | 4 regression tests; `core/executor.py`, `t15_driver.py`, `goal_drift.py` |
| **T15-R6/R7** | O4 triggers narrowed to `marked_done` / `milestone`; DecisionGate milestone/budget triggers wired; controlled evidence checked in | [v11-t15-r6-r7](./acceptance/v11-t15-r6-r7-2027-01-01/README.md) |
| **Independent read-only O4 reviewer (opt-in)** | Separate process, snapshot isolation, no credentials, fail-closed on errors/timeouts/invalid reports; T20 21-case 61/63, false positives 0/36; two real-project rechecks PROCEED, default remains `auto` | [v11-o4-indep](./acceptance/v11-o4-indep-2027-01-01/README.md) / [recheck](./acceptance/v11-o4-indep-recheck-2027-01-01/README.md) |
| **P2 real evidence** | T24 new real task set and threshold traces; T9 natural two-round clarification; T19 WARN→REVISE→HUMAN→reproject chain | [T24](./acceptance/t24-real-newtasks-2027-01-01/README.md) / [T9](./acceptance/t9-natural-2027-01-01/README.md) / [T19](./acceptance/t19-natural-2027-01-01/README.md) |
| **Run tools and receipts** | `run_real_project` default dry-run, explicit `--real`; `run_summary`; `run.receipt.json` with terminal status/changes/trace; real rerun 4/4 done, 20 calls, weighted 4,359,509 | [v11-run-tool-real](./acceptance/v11-run-tool-real-2027-01-01/README.md) |

## v1.2 Highlights

- **Planning P0/P1/P2**: persisted `KeyNode`/`current_key_node`/`Task.key_node_id`; key-node milestone full gate → O4; `ShortPlan.key_node_id` and `big_step=K<n>: title`; ASK-1/2 question metadata, structured gaps, total question budget; WINDOW-1/2 projection, 3/40/12000 prompt caps, replan reviewer/scope audit/streak limits; DECISION-1 planner+executor decisions, requirement/test basis, conflict fail-closed.
- **GATE-2 / T22 / HITL**: irreversible O4 review and shared `irreversible.py`; pre-execution HITL authorization, off/shadow/ask/auto/full, content_sha256 binding, resume/interactive approval; T22 stop-only routing for human_review_needed/review_blocked/review_failed and HITL/review_queue handoff visibility.
- **Release gate**: `release_gate.py` 7-item done/not_run/blocked checks, `release-gate.json`, RELEASE_CHECKLIST and `.github/workflows/release-gate.yml`.
- **Real-model small smoke**: T15 prepare→executor→pytest (`f` returns 2) and ASK/decision/replan/HITL risk reviewer calibration; blocking/non-blocking findings from two pre-merge read-only reviews were fixed.

## More Verification and Evidence

Full index: [docs/EVIDENCE_SUMMARY_2026-12-27.md](./docs/EVIDENCE_SUMMARY_2026-12-27.md) and [docs/EXPERIMENT_DECISIONS_2026-12-29.md](./docs/EXPERIMENT_DECISIONS_2026-12-29.md). Selected evidence:

- **A/B/C three runs**: each run A 30 / B 56 / C 6 tests passed; 9/9 O4 PROCEED across three runs;
- **T15-LONG-AC1..AC5**: 6-task, 8-task multi-big-step, human review/rollback/restart, 10-task real planner, and real O4 every-step + gates + SIGKILL recovery;
- **T24-T7**: base (8 steps / 16 observations / 2 historian compressions), pressure probe, and 12-task long2;
- **T20/tool suite**: auto/model QFP re-check, tool-reviewer capability suite, real reviewer output-budget retry;
- **Structured output / system / tool-calling / report-layer pilots**: multiple real A/B/C pilots with recorded results and boundaries;
- **golden**: g01×3 real run passed (p1/P3=1.00); evidence in [`acceptance/t31d_validation/golden-g01/`](./acceptance/t31d_validation/golden-g01/);
- **error-dataset**: currently 68 entries (ERR-062–068 merged on 2026-12-31 after independent review and human approval); runtime only writes candidates—merging requires approval.

> [!IMPORTANT]
> Real-model validation uses `deepseek-flash` with `executor_role` by default. The
> legacy 686B `v_lean` remains as a reproducible control. A smoke test on a small task
> does not imply every real project passes reliably.

## Quick Start

```bash
python3 -m pip install -r requirements.txt
./run.sh                    # offline tests, no real model calls; currently 534 passed
```

The offline gate covers code tests and document-link checks only; it does not call a real model, QFP, or long tasks.

### Running with Real Models

```bash
# Rebuild the A/B/C initial workspaces and print commands without calling the model
python3 tools/rerun_real.py --dry-run

# Real call; provide AGENT_LONGRUN_BASE_URL / AGENT_LONGRUN_API_KEY
# in the env file (legacy PAP_BASE_URL / PAP_API_KEY is also accepted)
python3 tools/rerun_real.py --tasks a b c --env-file /root/.config/pap/.env
```

Generic project rerun (snapshot workspace rebuild + frozen-test overlays):

```bash
# dry-run is the default: rebuild the workspace and print the command only
python3 tools/run_real_project.py \
  --workspace /tmp/run --source-repo /root/workspace/pap-longrun \
  --snapshot d70e62a \
  --task-file acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/task.txt \
  --gates acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/gates.yaml \
  --copy-file tests/test_core_worker.py=tests/test_core_worker.py \
  --path core/worker.py --max-steps 8

# add --real to the previous command for an explicit real-model run

# one-page summary for a run or evidence directory
python3 tools/run_summary.py acceptance/t15-fullruntime-2026-12-31/agent-longrun-four
python3 tools/run_summary.py /tmp/run --json

# real runs write run.receipt.json; backfill is idempotent
python3 tools/run_receipt.py /tmp/run --json
```

`t15_runtime.load_env_file()` reads `/root/.config/pap/.env` by default; override it
with `AGENT_LONGRUN_ENV_FILE` / `PAP_ENV_FILE`. For single-task options:

```bash
python3 t15_cli.py --help
```

A workspace stores persistent state such as `plan.md`, `plan.events.jsonl`,
`REQUIREMENTS.md`, `ASK_QUEUE.md`, `drift.state.json`, `run.log.md`, and
`cost.jsonl`. Review reports, plan history, and context archives live in `reviews/`,
`plan.history/`, and `context.archive.json`. These artifacts make runs replayable and
auditable and preserve failure context.

### Defaults

| Setting | Default |
|---|---|
| Executor system | `executor_role` (legacy `v_lean` 686B retained) |
| Executor protocol | text three-section envelope; `json_object` for planner/reviewer |
| Reviewer | `auto` (model judging; normal requests share the model prompt path and prefetch evidence deterministically when needed) |
| Planner/reviewer output | `json_object` |
| Historian thresholds | `8/2` (min entries / keep entries) |
| Max turns per task | `max_turns=12` |
| Offline gate | `./run.sh`, no real model calls |
| Accepted fixtures | accepted A/B/C task data stays unchanged |

## Repository Layout

```text
core/                own execution core: protocol/system/llm/worker/runner/executor/context_bridge
workflow/            T9 questioner/clarify/requirements + T7 context/pressure/historian
plan_state.py        plan.md state, DAG, budget, approval, and events
planning_loop.py     initial multi-round planning and gap checks
planner_adapter.py   planner/short-planner model adapters
t15_driver.py        T15 driver: execution, recovery, review, rollback, human entry points
t15_runtime.py       real runtime wiring, cost, and model integration
checkpoint_review.py O4 checkpoint review source of truth
reviewer_adapter.py  model reviewer adapter
review_qfp.py        T20 QFP corpus and metrics
goal_drift.py        T19 goal drift
decision_*.py        O6 decision queue and triggers
t15_human.py         human review/decision/ASK entry points
tests/               offline tests
golden/              golden tasks
acceptance/          real-model evidence and fixed workspaces
tools/               rerun, statistics, and helper tools
docs/                design, protocols, evidence indexes, TODO, and historical audits
```

## Design Principles

1. **Own the core**: default runtime depends only on this repo’s `core/`, `workflow/`, and local data; it does not import `pap`/`agent_pap`.
2. **Clarify before planning**: do not execute with missing information; answers are written to `REQUIREMENTS.md` / `ASK_QUEUE.md`.
3. **Structured state first**: goal drift, plan revisions, and human approval use explicit state and event records, never “the model says it is done”.
4. **Separate execution and review**: O4 review source of truth, review queue, and human entry points remain intact; review is not replaced by self-assessment.
5. **Constrained write scope**: the executor edits only declared paths; tests are read-only by default; rollback does not overwrite later unrelated changes.
6. **Reviewable evidence**: real-model results are fixed under `acceptance/`; unverified boundaries are stated explicitly.
7. **Errors are not auto-merged**: runtime produces candidates only; merging requires independent review and human approval.

## Boundaries and Non-Claims

- v1.2 is released, but it is still **not a general one-click agent**.
- The v1.1 core-optimization scope and historical evidence are retained; v1.2 adds planning P2, controlled full-auto, pre-execution/approval/interactive HITL, and the release gate.
- v1.2 T22 controlled full-auto remains off by default; it handles 8 stops (5 recoverable + human_review_needed/review_blocked/review_failed stop-only) via handoff → independent no-tool reviewer → main-process validation → existing PlanStore/approval/DecisionQueue APIs. Pre-execution HITL authorization and ask/auto/full/resume/interactive modes are wired; real-model evidence is small smoke/calibration only.
- v1.2 completed planning P0/P1 and P2 `PLAN-NODE-4`, `PLAN-AMBIG-1/2`, `PLAN-WINDOW-1/2`, `PLAN-ASK-1/2`, `PLAN-DECISION-1`, `PLAN-GATE-2`, and REL-GATE-1: key nodes/runtime log, window/replan reviewer, structured ASK gaps/budget, planner+executor decisions/basis, O4/HITL approval/irreversible protection, T22 stop routing. Real-model evidence is small smoke/calibration only; more O4/HITL automatic actions and ASK model-side quality remain optional enhancements.
- **Confirmed**: T15/official R2 full-runtime results on two real projects (user-confirmed 2027-01-01), T20 21-case baseline (known variance), T9 real multi-round, T19 three levels, T24 default 8/2 real-threshold evidence.
- **Not yet claimed**: other T15 deferred items (full T22 scope / T10 / T26, etc.); default switch for the opt-in independent-process O4 reviewer (T20 61/63 and two real-project rechecks recorded; `auto` remains default); broader real-project/pressure-window long-term calibration for T24; T20 100% stability.
- T9 is currently a two-round real acceptance on a small synthetic repo with scripted multi-round planner(s); it is not a naturally triggered real-project trajectory. Historian default 8/2 has real repeat samples but still needs long-term monitoring.
- O4 `auto` is a model + deterministic prefetch combination, not an independent process or a complete tool-using subagent.
- T20 auto/model results contain model variance; the 21-case baseline is closed but not guaranteed to reproduce 100% every time.
- T24 has multiple real samples but remains a limited set of projects/tasks; 8/2 remains the default and will be monitored long-term.
- The old-backend three real long tasks in `docs/T15_ACCEPTANCE.md` are historical evidence; the new-core acceptance is the 2026-12-31 full runtime.
- T15-F1/F2/F3 remain deferred; accepted A/B/C fixture task data is unchanged; legacy `v_lean` 686B is retained; the default executor system is `executor_role`.

## Version and Related Repositories

- Current version: **v1.2** (2027-01-02, tag `v1.2`); full release history: [CHANGELOG.md](./CHANGELOG.md); this release: [RELEASE_NOTES_v1.2.md](./docs/RELEASE_NOTES_v1.2.md).
- This repo: `core/`, `workflow/`, and long-horizon orchestration.
- [agent-pap](https://github.com/renzehao2011-sys/agent-pap): historical protocol core/optimization research, frozen as external reference and not a runtime dependency.
- [error-dataset](https://github.com/renzehao2011-sys/error-dataset): source error records; merges require independent review and human approval.

## Documentation Map

| Document | Contents |
|---|---|
| [CHANGELOG.md](./CHANGELOG.md) | release notes for v0.9 through v1.2 |
| [docs/RELEASE_NOTES_v1.2.md](./docs/RELEASE_NOTES_v1.2.md) | v1.2 release notes |
| [notebooks/agent-longrun-v1-overview.ipynb](./notebooks/agent-longrun-v1-overview.ipynb) | project overview Notebook (read-only, rendered by GitHub) |
| [docs/DESIGN.md](./docs/DESIGN.md) | workflow design |
| [docs/T31D_CORE.md](./docs/T31D_CORE.md) | own-core design |
| [docs/CONTRACT.md](./docs/CONTRACT.md) | interface contract |
| [docs/CHECKPOINT_REVIEW_PROTOCOL.md](./docs/CHECKPOINT_REVIEW_PROTOCOL.md) | O4 checkpoint-review protocol |
| [docs/GOAL_DRIFT_PROTOCOL.md](./docs/GOAL_DRIFT_PROTOCOL.md) | T19 goal-drift protocol |
| [docs/T15_ACCEPTANCE.md](./docs/T15_ACCEPTANCE.md) | T15 acceptance record (including 2027-01-01 human approval) |
| [docs/T20_CHECKPOINT_QFP.md](./docs/T20_CHECKPOINT_QFP.md) | T20 21-case baseline, label provenance, known variance |
| [docs/EVIDENCE_SUMMARY_2026-12-27.md](./docs/EVIDENCE_SUMMARY_2026-12-27.md) | master T15/T24 evidence index |
| [docs/EXPERIMENT_DECISIONS_2026-12-29.md](./docs/EXPERIMENT_DECISIONS_2026-12-29.md) | experiment conclusions and default behavior index |
| [docs/TODO.md](./docs/TODO.md) | TODO, decisions, and handoff notes |
| [docs/TTL_D13_DECISION.md](./docs/TTL_D13_DECISION.md) | D13/TTL decision |
| [docs/RELEASE_CHECKLIST.md](./docs/RELEASE_CHECKLIST.md) | pre-release checks for offline gate, version, tags, and evidence |
| [docs/DEERFLOW_REFERENCE.md](./docs/DEERFLOW_REFERENCE.md) | DeerFlow 2.0 reference notes (mechanisms and boundaries) |
| [docs/INDEPENDENT_O4_REVIEWER.md](./docs/INDEPENDENT_O4_REVIEWER.md) | independent-process read-only O4 reviewer design and boundaries |
| [docs/T22_HITL.md](./docs/T22_HITL.md) | HITL risk grading, exact authorization, and shadow auditing |
| [docs/T22_FULLAUTO.md](./docs/T22_FULLAUTO.md) | T22 minimal controlled full-auto: stop recovery, handoff, independent no-tool review, and safety fuses |
| [docs/KEY_NODE_PLANNING.md](./docs/KEY_NODE_PLANNING.md) | Key-node / mid-planning unification design and P0/P1 implementation record |
| [docs/AMBIGUITY_DECISION_MAP.md](./docs/AMBIGUITY_DECISION_MAP.md) | Ambiguity, decision, stop-state and approval boundary map |
| [docs/AMBIGUITY_META_DEFINITION.md](./docs/AMBIGUITY_META_DEFINITION.md) | Ambiguity meta-definition, unknown/authority/anomaly splits and three views |

## License

MIT © 2026 renzehao2011-sys
