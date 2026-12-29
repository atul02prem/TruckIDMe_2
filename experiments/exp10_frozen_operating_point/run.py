"""exp10 — operating points ("gate" metrics) for the frozen headline configuration.

AUROC says how well strangers are *ranked* above enrolled drivers. A deployed
system needs a *threshold*: drivers scoring above it are turned away. This
measures what happens at such a threshold for the frozen headline
(block 1, `mean_token`, 90 s, pre-registered open-set scoring), on the same five
36 / 10 partitions as the headline 0.717.

Two ways to set the threshold, both admitting ~95% of enrolled drivers:

* **honest** — fixed on inner validation (enrolled drivers' inner-validation
  windows, scored by a model fitted on inner-train windows). Test data is not
  seen, as in deployment.
* **test-calibrated** — the 95th percentile of enrolled drivers' *test* scores.
  This is how exp08 round 3 measured the fine-tuned arm (82% of strangers
  accepted), so it is reported for a like-for-like comparison. It is optimistic.

Everything is at driver level: a driver's strangeness is the median of their
windows' scores, as in the headline AUROC.

Run from the repo root (CPU only, nothing is re-embedded):
    python -u -m experiments.exp10_frozen_operating_point.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       open_scores,
                                                       operating_points)
from experiments.exp09_level_features.run import load_inputs
from src.models.open_set import (N_PARTITIONS, N_UNKNOWN, SEED, inner_indices,
                                 test_indices)
from src.models.splits import known_unknown_partitions

WINDOW = 90.0
ENROLLED_ACCEPT = 95            # percent of enrolled drivers the threshold admits
HEADLINE_AUROC = 0.717          # exp08, frozen block 1, 90 s
CHECK_TOLERANCE = 0.005
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def honest_threshold(features: np.ndarray, drivers: np.ndarray,
                     starts: np.ndarray, known: np.ndarray,
                     unknown: np.ndarray) -> float:
    """Threshold set on inner validation only.

    Args:
        features: frozen embeddings, one row per window.
        drivers: driver id per window.
        starts: window start time per window.
        known: enrolled driver ids for this partition.
        unknown: stranger ids for this partition.

    Returns:
        Strangeness value below which ENROLLED_ACCEPT % of enrolled drivers'
        inner-validation medians fall.
    """
    inner_train, inner_val, _ = inner_indices(drivers, starts, known, unknown)
    scores = open_scores(features, drivers, inner_train, inner_val)
    _, medians = driver_medians(scores, drivers[inner_val])
    return float(np.percentile(medians, ENROLLED_ACCEPT))


def accept_rates(known_medians: np.ndarray, unknown_medians: np.ndarray,
                 threshold: float) -> dict:
    """Share of enrolled drivers and of strangers a threshold admits.

    Args:
        known_medians: test strangeness per enrolled driver.
        unknown_medians: test strangeness per stranger.
        threshold: drivers at or below it are admitted.

    Returns:
        {'enrolled_accepted', 'strangers_accepted'} as fractions.
    """
    return {"enrolled_accepted": float((known_medians <= threshold).mean()),
            "strangers_accepted": float((unknown_medians <= threshold).mean())}


def score_partition(features: np.ndarray, drivers: np.ndarray,
                    starts: np.ndarray, known: np.ndarray,
                    unknown: np.ndarray) -> dict:
    """All gate metrics for one partition.

    Args:
        features: frozen embeddings.
        drivers: driver id per window.
        starts: window start time per window.
        known: enrolled driver ids.
        unknown: stranger ids.

    Returns:
        AUROC, AUPR, EER, and accept rates under both thresholds.
    """
    train, known_test, unknown_test = test_indices(drivers, starts, known,
                                                   unknown)
    _, known_medians = driver_medians(
        open_scores(features, drivers, train, known_test), drivers[known_test])
    _, unknown_medians = driver_medians(
        open_scores(features, drivers, train, unknown_test),
        drivers[unknown_test])
    ranking = operating_points(known_medians, unknown_medians)
    honest = accept_rates(known_medians, unknown_medians,
                          honest_threshold(features, drivers, starts, known,
                                           unknown))
    calibrated = accept_rates(known_medians, unknown_medians,
                              float(np.percentile(known_medians,
                                                  ENROLLED_ACCEPT)))
    return {"auroc": ranking["auroc"], "aupr": ranking["aupr"],
            "eer": ranking["eer"], "honest": honest,
            "test_calibrated": calibrated}


def summarise(rows: list[dict]) -> dict:
    """Mean and standard deviation over partitions.

    Args:
        rows: one dict per partition from score_partition.

    Returns:
        {metric: (mean, sd)} with nested keys flattened as 'honest.strangers_accepted'.
    """
    keys = ["auroc", "aupr", "eer"]
    out = {k: (float(np.mean([r[k] for r in rows])),
               float(np.std([r[k] for r in rows]))) for k in keys}
    for mode in ("honest", "test_calibrated"):
        for rate in ("enrolled_accepted", "strangers_accepted"):
            values = [r[mode][rate] for r in rows]
            out[f"{mode}.{rate}"] = (float(np.mean(values)),
                                     float(np.std(values)))
    return out


def write_report(rows: list[dict], summary: dict) -> None:
    """Write results.md and results.json.

    Args:
        rows: per-partition results.
        summary: output of summarise.
    """
    auroc = summary["auroc"][0]
    check = abs(auroc - HEADLINE_AUROC) <= CHECK_TOLERANCE
    pct = lambda key: (f"{100 * summary[key][0]:.1f}% ± "
                       f"{100 * summary[key][1]:.1f}")
    lines = [
        "# exp10 — gate metrics for the frozen headline configuration", "",
        "Frozen Mantis-8M, block 1, `mean_token`, 90 s, pre-registered open-set "
        "scoring; five 36 / 10 partitions; driver level (median over a "
        "driver's test windows). Mean ± sd over partitions.", "",
        f"**Reproduction check:** {'🟢 passed' if check else '🔴 FAILED'} — "
        f"driver AUROC {auroc:.3f} vs headline {HEADLINE_AUROC:.3f}.", "",
        "| Metric | Value | Chance |",
        "|---|--:|--:|",
        f"| Driver AUROC | {auroc:.3f} ± {summary['auroc'][1]:.3f} | 0.500 |",
        f"| Driver AUPR | {summary['aupr'][0]:.3f} ± {summary['aupr'][1]:.3f} "
        f"| {N_UNKNOWN / 46:.3f} |",
        f"| Equal error rate | {summary['eer'][0]:.3f} ± {summary['eer'][1]:.3f} "
        "| 0.500 |", "",
        f"| Threshold set to admit {ENROLLED_ACCEPT}% of enrolled drivers | "
        "Enrolled admitted (test) | Strangers admitted (test) |",
        "|---|--:|--:|",
        f"| Honest: fixed on inner validation | {pct('honest.enrolled_accepted')} "
        f"| {pct('honest.strangers_accepted')} |",
        f"| Test-calibrated (as exp08 round 3) | "
        f"{pct('test_calibrated.enrolled_accepted')} | "
        f"{pct('test_calibrated.strangers_accepted')} |", "",
        "For comparison, the fine-tuned arm (exp08 round 3, test-calibrated): "
        "82% of strangers admitted, EER 0.34.", "",
        "## Caveats", "",
        "- 36 enrolled drivers per partition: the 95th percentile is roughly the "
        "second-highest driver, so thresholds are noisy.",
        "- The honest threshold comes from a model fitted on inner-train windows; "
        "the test scores from one fitted on all training windows, so the scale "
        "can shift slightly between them. The enrolled admitted rate shows how "
        "far it moved.",
        "- One drive per driver: a stranger can look unfamiliar because their "
        "day was different, so these are upper bounds.",
    ]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    RESULTS_JSON.write_text(json.dumps({"partitions": rows, "summary": summary},
                                       indent=2))


def main() -> None:
    """Score all partitions and write the report."""
    inputs = load_inputs(WINDOW)
    features, drivers, starts = (inputs["E"], inputs["driver"],
                                 inputs["start_time"])
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    rows = []
    for index, (known, unknown) in enumerate(partitions, start=1):
        rows.append(score_partition(features, drivers, starts, known, unknown))
        print(f"partition {index}: AUROC {rows[-1]['auroc']:.3f} | strangers "
              f"admitted honest {rows[-1]['honest']['strangers_accepted']:.0%}, "
              f"test-calibrated "
              f"{rows[-1]['test_calibrated']['strangers_accepted']:.0%}",
              flush=True)
    summary = summarise(rows)
    write_report(rows, summary)
    print(f"wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
