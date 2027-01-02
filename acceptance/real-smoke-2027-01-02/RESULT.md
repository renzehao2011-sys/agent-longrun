# Real-model smoke & reviewer calibration (2027-01-02)

- Model: `deepseek-flash` via `/root/.config/pap/.env` (values not recorded).
- No secrets or raw prompts are stored here.

## T15 CLI smoke

Workspace: `/tmp/pap-real-smoke-20270102-b` (temporary, not committed).

Command (summary):

```bash
python3 t15_cli.py "改 src/a.py 的 f 返回 2" \
  --root /tmp/pap-real-smoke-20270102-b \
  --manifest manifest.yaml --test tests/test_a.py \
  --run --max-steps 1 --headless --no-review --yes --model deepseek-flash
```

Observed:

- run 1 (fresh workspace `/tmp/pap-real-smoke-20270102`): planner output
  rejected by `key_nodes 没有覆盖全部 plan.done_when` after retries; no step
  executed.
- run 2 (`/tmp/pap-real-smoke-20270102-b`): `prepare: ready` (K1/T1
  persisted), `step T1: ok events=2 [mutate,verify] calls=1 verify=PASS(1.000)`,
  final `src/a.py` has `def f(): return 2`; `--run` then stopped at
  `needs_replan — all current tasks done; short planner needed`.

## Reviewer calibration calls

All four reviewer adapters returned parseable structured output with real
model calls:

1. ASK questioner (`workflow.questioner.propose_ambiguity`): returned 3
   questions with fields `goal`, `requirement`, `acceptance`.
2. Decision reviewer (`decision_reviewer`): returned `{"D1": "A"}` for a
   two-option blocking decision.
3. Replan reviewer (`replan_reviewer`):
   - incomplete task (missing acceptance evidence and `T1` dependency) returned
     `{"approved": false, ...}`;
   - corrected task with test acceptance + `hard_deps=["T1"]` returned
     `{"approved": true, ...}`.
4. HITL risk reviewer (`hitl_risk_reviewer`):
   - placeholder content hash / missing scope returned `ask_human` (R2);
   - complete scope/evidence/content hash payload returned `allow` for R1
     file.write with conditions.

These are calibration/smoke observations, not an assertion that the default
model outputs are deterministic; offline tests remain stub-based.
