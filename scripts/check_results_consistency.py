"""Check that RESULTS.md still matches the stage reports it summarises.

Re-running a stage changes its report but not the synthesis, so a stale number
can sit in RESULTS.md unnoticed. This extracts the headline figures from each
report and verifies every one appears in RESULTS.md.

Run from the repo root:
    python scripts/check_results_consistency.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "RESULTS.md"
REPORTS = ROOT / "outputs" / "reports"

# report -> regex capturing the figures that must appear in RESULTS.md
CHECKS = {
    "baseline_window_rf.md": r"\| Expert aggregates \+ RF \| \*\*([\d.]+%)\*\*.*?\| \*\*([\d.]+%)\*\*",
    "embedding_separability.md": r"\| Nearest centroid \| \*\*([\d.]+%)\*\*",
    "finetune_results.md": r"end to end.*?\| \*\*([\d.]+%)\*\*",
    "channel_ablation.md": r"minus 5 watch-listed channels \| \d+ \| \d+ \| \*\*([\d.]+%)\*\*",
}


def main() -> int:
    """Compare report headlines against the synthesis."""
    if not RESULTS.exists():
        print("RESULTS.md missing")
        return 1
    synthesis = RESULTS.read_text()
    problems = []

    for report_name, pattern in CHECKS.items():
        report = REPORTS / report_name
        if not report.exists():
            problems.append(f"{report_name}: report missing")
            continue
        match = re.search(pattern, report.read_text(), re.S)
        if match is None:
            problems.append(f"{report_name}: headline pattern not found — report format changed?")
            continue
        for value in match.groups():
            status = "ok " if value in synthesis else "MISSING"
            print(f"  {status} {report_name}: {value}")
            if value not in synthesis:
                problems.append(f"{report_name}: {value} is not in RESULTS.md")

    if problems:
        print("\nINCONSISTENT:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("\nRESULTS.md matches every stage report checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
