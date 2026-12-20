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
    args = parser.parse_args(argv)
    summary = CostLedger(pathlib.Path(args.root)).summary()
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    total = summary["total"]
    print(
        f"calls={total['calls']} tokens_in={total['tokens_in']} "
        f"tokens_out={total['tokens_out']} elapsed_ms={total['elapsed_ms']} "
        f"errors={total['errors']}"
    )
    for component, values in summary["by_component"].items():
        print(
            f"  {component}: calls={values['calls']} "
            f"tokens_in={values['tokens_in']} "
            f"tokens_out={values['tokens_out']} "
            f"elapsed_ms={values['elapsed_ms']} errors={values['errors']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
