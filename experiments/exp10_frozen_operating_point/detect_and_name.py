"""exp10 (add-on) — open-set identification end to end, at the strictest gate.

Open-set identification has two stages: detect whether a driver is enrolled,
then name which enrolled driver it is. `strict_gate.py` measured detection
alone; the closed-set read-out measured naming alone. This script asks both at
once: with the gate set so that **no stranger** is admitted, what share of
enrolled drivers is admitted *and* named correctly?

Unit of decision: the driver, as for the open set. Strangeness is the median
window score (pre-registered recipe); the name is the majority vote of the
driver's test windows under the closed-set read-out (PCA-200, LDA, nearest
driver mean), trained on the 36 enrolled drivers only.

The threshold is placed with knowledge of the test strangers' scores, so this
is the **best case** for the strict gate.

Same configuration and partitions as `run.py` (frozen, block 1, `mean_token`,
90 s, five 36 / 10 partitions).

Run from the repo root (CPU only):
    python -u -m experiments.exp10_frozen_operating_point.detect_and_name
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       lda_predictions,
                                                       open_scores)
from experiments.exp09_level_features.run import load_inputs
from experiments.exp10_frozen_operating_point.run import WINDOW
from experiments.exp10_frozen_operating_point.strict_gate import accepted_mask
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED, test_indices
from src.models.splits import known_unknown_partitions

STRANGERS_ADMITTED = 0                  # strictest gate: keep every stranger out
RESULTS_MD = Path(__file__).parent / "detect_and_name.md"


def driver_votes(predicted: np.ndarray, ids: np.ndarray,
                 names: np.ndarray) -> np.ndarray:
    """Majority-vote name per driver from their window predictions.

    Args:
        predicted: predicted driver id per test window.
        ids: true driver id per test window.
        names: driver ids in the order to return (as from driver_medians).

    Returns:
        Voted driver id per driver, aligned with `names`. Ties go to the
        alphabetically first id.
    """
    votes = []
    for name in names:
        labels, counts = np.unique(predicted[ids == name], return_counts=True)
        votes.append(labels[counts.argmax()])
    return np.array(votes)


def score_partition(features: np.ndarray, drivers: np.ndarray,
                    starts: np.ndarray, known: np.ndarray,
                    unknown: np.ndarray) -> dict[str, float]:
    """Detection, naming and both together for one partition.

    Args:
        features: all window embeddings.
        drivers: driver id per window.
        starts: window start time per window.
        known: enrolled driver ids.
        unknown: stranger driver ids.

    Returns:
        {"accepted", "named", "accepted_and_named"} as fractions of the
        enrolled drivers.
    """
    train, known_test, unknown_test = test_indices(drivers, starts, known,
                                                   unknown)
    names, known_medians = driver_medians(
        open_scores(features, drivers, train, known_test), drivers[known_test])
    _, unknown_medians = driver_medians(
        open_scores(features, drivers, train, unknown_test),
        drivers[unknown_test])

    accepted = accepted_mask(known_medians, unknown_medians,
                             STRANGERS_ADMITTED)
    predicted = lda_predictions(features, drivers, train, known_test)
    named = driver_votes(predicted, drivers[known_test], names) == names
    return {"accepted": float(accepted.mean()),
            "named": float(named.mean()),
            "accepted_and_named": float((accepted & named).mean())}


def write_report(results: list[dict[str, float]]) -> None:
    """Write detect_and_name.md with mean ± sd over partitions.

    Args:
        results: one dict per partition from score_partition.
    """
    rows = [("Admitted (detection only)", "accepted"),
            ("Named correctly (naming only, driver vote)", "named"),
            ("Admitted **and** named correctly", "accepted_and_named")]
    lines = [
        "# exp10 add-on — open-set identification at the strictest gate", "",
        "Frozen Mantis-8M, block 1, `mean_token`, 90 s; five 36 / 10 "
        "partitions; driver level. Gate set so that 0 of 10 strangers are "
        "admitted, using the test strangers' scores: the **best case**. "
        "Names by majority vote of the closed-set read-out over each "
        "driver's test windows. Mean ± sd over partitions, as a share of the "
        "36 enrolled drivers.", "",
        "| Stage | Enrolled drivers | Per partition |", "|---|--:|---|"]
    for label, key in rows:
        values = np.array([r[key] for r in results])
        per = " / ".join(f"{v:.0%}" for v in values)
        lines.append(f"| {label} | {100 * values.mean():.1f}% ± "
                     f"{100 * values.std():.1f} | {per} |")
    lines += ["", "Strangers admitted: 0% by construction. If detection and "
              "naming were independent, the combined rate would equal the "
              "product of the first two rows; a higher value means the "
              "drivers the gate admits are also the ones it names correctly."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score each partition and write detect_and_name.md."""
    inputs = load_inputs(WINDOW)
    features, drivers, starts = (inputs["E"], inputs["driver"],
                                 inputs["start_time"])
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    results = []
    for index, (known, unknown) in enumerate(partitions, start=1):
        results.append(score_partition(features, drivers, starts, known,
                                       unknown))
        r = results[-1]
        print(f"partition {index}: admitted {r['accepted']:.0%}, named "
              f"{r['named']:.0%}, both {r['accepted_and_named']:.0%}",
              flush=True)
    write_report(results)


if __name__ == "__main__":
    main()
