"""exp09 — EXPLORATORY test-split scores for all three representations.

## Why this exists, and why it is labelled exploratory

The pre-registered rule (`run.py`) said: score test only if `plus_level` beats
`plain` on inner validation by >= 2pp at >= 3 of 4 windows. It did not (0 of 4),
so `run.py --step test` refuses, and the decision stands: `plain` stays.

This script scores test anyway, by explicit request, to see how the inner
pattern (`level_only` > `plain` at every window) holds on the held-out period.
Nothing here can change a decision:

- `level_only` was a diagnostic, never a candidate.
- Every representation is scored at every window, so no cell is picked.
- The report carries an EXPLORATORY banner, as exp07 did for its two
  unselected LDA variants.

Leakage caveat carried into the report: `level_only`'s strongest features are
engine and aftertreatment state (DPF pressure, NOx, turbo, EGR), which under one
drive per driver can track the day as much as the driver (`DECISIONS.md` C1).
The family breakdown that would test this has not run.

## Protocol — identical to the headline numbers (exp06 `rescore_frozen`)

- Closed set: 46-way, all drivers enrolled, test period, LDA + centroid (all
  three read-outs reported).
- Open set: five 36 / 10 partitions (seeds 42–46), test period, pre-registered
  scoring (D12), driver AUROC.
- Check: `plain` at 90 s must reproduce the headline 44.9% / 0.717.

## Command

```bash
python -u -m experiments.exp09_level_features.test_exploratory
```
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from experiments.exp06_encoder_readout.rescore_frozen import (score_closed46,
                                                             score_partitions)
from experiments.exp09_level_features.run import (build_representation,
                                                  CELL_DIR, load_inputs,
                                                  REPRESENTATIONS, WINDOWS)

HEADLINE_CHECK = {"lda_centroid": 0.449, "driver_auroc": 0.717}   # 90 s, plain
CHECK_TOLERANCE = 0.0005                                           # rounding only
RESULTS_PATH = Path(__file__).resolve().parent / "test_exploratory.md"


def score_cell(inputs: dict, name: str) -> dict:
    """Closed and open set on test for one representation at one window.

    Args:
        inputs: output of `load_inputs`.
        name: one of REPRESENTATIONS.

    Returns:
        {"closed46": {...}, "partitions": [...], "features": int}.
    """
    data = {"E": build_representation(inputs, name), "driver": inputs["driver"],
            "start_time": inputs["start_time"]}
    return {"closed46": score_closed46(data),
            "partitions": score_partitions(data),
            "features": int(data["E"].shape[1])}


def run_all() -> dict:
    """Score every representation at every window, caching one file per cell.

    Returns:
        {(window, representation): cell}.
    """
    CELL_DIR.mkdir(exist_ok=True)
    cells = {}
    for window in WINDOWS:
        inputs = load_inputs(window)
        for name in REPRESENTATIONS:
            path = CELL_DIR / f"test_exploratory_{window:g}s_{name}.json"
            if path.exists():
                cells[(window, name)] = json.loads(path.read_text())
                continue
            clock = time.perf_counter()
            cell = score_cell(inputs, name)
            path.write_text(json.dumps(cell, indent=2))
            cells[(window, name)] = cell
            auroc = np.mean([r["driver_auroc"] for r in cell["partitions"]])
            print(f"{window:>5g}s {name:<11} | test 46-way LDA "
                  f"{cell['closed46']['lda_centroid'] * 100:5.1f}% | test "
                  f"driver AUROC {auroc:.3f} | "
                  f"{(time.perf_counter() - clock) / 60:.1f} min", flush=True)
    return cells


def check_headline(cells: dict) -> tuple[bool, str]:
    """Confirm plain at 90 s reproduces the headline frozen numbers.

    Args:
        cells: output of `run_all`.

    Returns:
        (passed, one-line description).
    """
    cell = cells[(90.0, "plain")]
    lda = cell["closed46"]["lda_centroid"]
    auroc = float(np.mean([r["driver_auroc"] for r in cell["partitions"]]))
    passed = (abs(lda - HEADLINE_CHECK["lda_centroid"]) <= CHECK_TOLERANCE
              and abs(auroc - HEADLINE_CHECK["driver_auroc"]) <= CHECK_TOLERANCE)
    text = (f"`plain` at 90 s: {lda * 100:.1f}% / {auroc:.3f}, headline "
            f"{HEADLINE_CHECK['lda_centroid'] * 100:.1f}% / "
            f"{HEADLINE_CHECK['driver_auroc']:.3f}")
    return passed, text


def flag_gap(gap_pp: float) -> str:
    """Flag a level_only − plain closed-set gap.

    Args:
        gap_pp: difference in percentage points.

    Returns:
        🔴 if level_only is ahead by >= 2pp (needs the leakage audit), 🟡 within
        2pp, 🟢 if the embedding is ahead by >= 2pp.
    """
    if gap_pp >= 2.0:
        return "🔴"
    return "🟡" if gap_pp > -2.0 else "🟢"


def write_report(cells: dict) -> None:
    """Write test_exploratory.md: banner, check, gaps first, then tables.

    Args:
        cells: output of `run_all`.
    """
    passed, check_text = check_headline(cells)
    lines = [
        "# exp09 — EXPLORATORY test scores, level features",
        "",
        "> **⚠️ EXPLORATORY — not pre-registered.** The inner rule was not met "
        "(`results.md`), so `plain` stays and nothing here changes a decision. "
        "`level_only` was a diagnostic, never a candidate. Every cell is "
        "reported; none is selected. Its strongest features are engine and "
        "aftertreatment state, not yet audited for the one-drive-per-driver "
        "confound (`DECISIONS.md` C1).",
        "",
        f"**Reproduction check:** {'🟢 passed' if passed else '🔴 FAILED'} — "
        f"{check_text}.",
        "",
        "## `level_only` − `plain`, 46-way closed set (violations first)",
        "",
        "🔴 level ahead by ≥ 2pp (would need the leakage audit) · 🟡 within "
        "2pp · 🟢 embedding ahead by ≥ 2pp",
        "",
        "| Flag | Window | `plain` | `level_only` | gap |",
        "|:--:|--:|--:|--:|--:|",
    ]
    gaps = []
    for window in WINDOWS:
        plain = cells[(window, "plain")]["closed46"]["lda_centroid"] * 100
        level = cells[(window, "level_only")]["closed46"]["lda_centroid"] * 100
        gaps.append((level - plain, window, plain, level))
    for gap, window, plain, level in sorted(gaps, reverse=True):
        lines.append(f"| {flag_gap(gap)} | {window:g} s | {plain:.1f}% | "
                     f"{level:.1f}% | {gap:+.1f}pp |")

    lines += ["", "## Closed set, 46-way, test, LDA + centroid", "",
              "| Representation | features | "
              + " | ".join(f"{w:g} s" for w in WINDOWS) + " |",
              "|---|--:|" + "--:|" * len(WINDOWS)]
    for name in REPRESENTATIONS:
        texts = [f"{cells[(w, name)]['closed46']['lda_centroid'] * 100:.1f}%"
                 for w in WINDOWS]
        lines.append(f"| `{name}` | {cells[(WINDOWS[0], name)]['features']:,} | "
                     + " | ".join(texts) + " |")

    lines += ["", "## Open set, test, driver AUROC, mean ± sd over 5 partitions",
              "", "| Representation | " + " | ".join(f"{w:g} s" for w in WINDOWS)
              + " |", "|---|" + "--:|" * len(WINDOWS)]
    for name in REPRESENTATIONS:
        texts = []
        for w in WINDOWS:
            values = [r["driver_auroc"] for r in cells[(w, name)]["partitions"]]
            texts.append(f"{np.mean(values):.3f} ± {np.std(values):.3f}")
        lines.append(f"| `{name}` | " + " | ".join(texts) + " |")

    lines += ["", "## Closed set, 46-way, test, all three read-outs", "",
              "| Representation | Window | probe | LDA | forest |",
              "|---|--:|--:|--:|--:|"]
    for name in REPRESENTATIONS:
        for w in WINDOWS:
            c = cells[(w, name)]["closed46"]
            lines.append(f"| `{name}` | {w:g} s | {c['linear_probe'] * 100:.1f}% | "
                         f"{c['lda_centroid'] * 100:.1f}% | "
                         f"{c['random_forest'] * 100:.1f}% |")

    lines += ["", "## Limitations", "",
              "- Exploratory: these numbers are descriptive and may not be used "
              "to choose a representation.",
              "- One drive per driver: level features can track the day's "
              "traffic, load and aftertreatment state (C1). The family "
              "breakdown has not run.",
              "- Driver AUROC rests on 46 drivers per partition; sd across "
              "partitions is shown."]
    RESULTS_PATH.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_PATH} | reproduction check passed: {passed}")


def main() -> None:
    """Score all cells and write the exploratory report."""
    write_report(run_all())


if __name__ == "__main__":
    main()
