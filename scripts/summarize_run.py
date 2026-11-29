"""Turn dbt's target/run_results.json into a Markdown summary.

In GitHub Actions the output is appended to $GITHUB_STEP_SUMMARY, so every
pipeline run shows a readable table of models built and tests passed/failed.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "target" / "run_results.json"


def main() -> int:
    if not RESULTS.exists():
        print("No dbt run_results.json found: the dbt step did not run.")
        return 0
    data = json.loads(RESULTS.read_text(encoding="utf-8"))
    results = data.get("results", [])

    counts = Counter()
    failures = []
    for r in results:
        kind = r["unique_id"].split(".")[0]          # model, test, seed
        status = r["status"]                         # success, pass, fail, error, warn
        counts[(kind, status)] += 1
        if status in ("fail", "error"):
            failures.append((kind, r["unique_id"].split(".")[2], status, r.get("message") or ""))

    elapsed = data.get("elapsed_time", 0)
    print("## dbt build results\n")
    print("| Resource | Passed | Failed |")
    print("|---|---:|---:|")
    for kind, label in (("seed", "Seeds"), ("model", "Models"), ("test", "Data tests")):
        ok = counts[(kind, "success")] + counts[(kind, "pass")]
        bad = counts[(kind, "fail")] + counts[(kind, "error")]
        if ok or bad:
            print(f"| {label} | {ok} | {bad} |")
    print(f"\nRun time: {elapsed:.1f} s\n")

    if failures:
        print("### Failures\n")
        for kind, name, status, msg in failures:
            print(f"- **{name}** ({kind}, {status}): {msg}")
    else:
        print("All models built and all data tests passed. ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
