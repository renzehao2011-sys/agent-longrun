"""Print T15 model-call cost summaries from cost.jsonl."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from cost_ledger import CostLedger


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="t15-costs")
    parser.add_argument("--root", required=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--run-id")
    parser.add_argument("--warn-tokens", type=int)
    parser.add_argument("--max-tokens", type=int)
    args = parser.parse_args(argv)
    summary = CostLedger(pathlib.Path(args.root)).summary(args.run_id)
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return _threshold_exit(args, summary)
    total = summary["total"]
    print(
        f"calls={total['calls']} tokens_in={total['tokens_in']} "
        f"tokens_out={total['tokens_out']} "
        f"weighted_tokens={total['weighted_tokens']} "
        f"reference_weighted_tokens={total['reference_weighted_tokens']} "
        f"elapsed_ms={total['elapsed_ms']} "
        f"errors={total['errors']}"
    )
    for component, values in summary["by_component"].items():
        print(
            f"  {component}: calls={values['calls']} "
            f"tokens_in={values['tokens_in']} "
            f"tokens_out={values['tokens_out']} "
            f"weighted_tokens={values['weighted_tokens']} "
            f"reference_weighted_tokens={values['reference_weighted_tokens']} "
            f"elapsed_ms={values['elapsed_ms']} errors={values['errors']}"
        )
    for key, values in summary["by_stage"].items():
        print(
            f"  stage {key}: calls={values['calls']} "
            f"tokens_in={values['tokens_in']} "
            f"tokens_out={values['tokens_out']} "
            f"weighted_tokens={values['weighted_tokens']} "
            f"reference_weighted_tokens={values['reference_weighted_tokens']} "
            f"elapsed_ms={values['elapsed_ms']} errors={values['errors']}"
        )
    return _threshold_exit(args, summary)


def _threshold_exit(args, summary: dict) -> int:
    tokens = int(summary["total"]["tokens_out"])
    if args.max_tokens is not None and tokens >= args.max_tokens:
        print(f"COST EXCEEDED: tokens_out={tokens} >= {args.max_tokens}",
              file=sys.stderr)
        return 2
    if args.warn_tokens is not None and tokens >= args.warn_tokens:
        print(f"COST WARNING: tokens_out={tokens} >= {args.warn_tokens}",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
