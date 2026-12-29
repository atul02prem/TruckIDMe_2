"""exp10 (add-on) — the cost of a strict gate: what if strangers must be kept out?

`run.py` fixed the threshold to admit 95% of enrolled drivers and asked how many
strangers get in. This asks the reverse: set the threshold so that only 0%, 10%
or 20% of strangers are admitted, and measure how many *enrolled* drivers are
then turned away.

The threshold is placed using the test strangers' own scores, so this is the
**best case** for a strict gate: no real deployment could place it better. If
even this best case turns most enrolled drivers away, the conclusion holds for
any real threshold.

Same configuration and partitions as `run.py` (frozen, block 1, `mean_token`,
90 s, pre-registered scoring, five 36 / 10 partitions, driver level).

Run from the repo root (CPU only):
    python -u -m experiments.exp10_frozen_operating_point.strict_gate
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       open_scores)
from experiments.exp09_level_features.run import load_inputs
from experiments.exp10_frozen_operating_point.run import WINDOW
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED, test_indices
from src.models.splits import known_unknown_partitions

STRANGERS_ADMITTED = (0, 1, 2)          # of the 10 strangers per partition
RESULTS_MD = Path(__file__).parent / "strict_gate.md"


def accepted_mask(known_medians: np.ndarray, unknown_medians: np.ndarray,
                  n_strangers_in: int) -> np.ndarray:
    """Which enrolled drivers are admitted when exactly n strangers get in.

    Args:
        known_medians: test strangeness per enrolled driver.
        unknown_medians: test strangeness per stranger.
        n_strangers_in: how many of the least strange strangers to admit.

    Returns:
        Boolean per enrolled driver, True if at or below the threshold.
    """
    # Best case: the threshold sits just below the (n+1)-th least strange
    # stranger, so exactly n strangers are admitted and as many enrolled
    # drivers as possible get in with them.
    ordered = np.sort(unknown_medians)
    threshold = np.nextafter(ordered[n_strangers_in], -np.inf)
    return known_medians <= threshold


def enrolled_admitted(known_medians: np.ndarray, unknown_medians: np.ndarray,
                      n_strangers_in: int) -> float:
    """Share of enrolled drivers admitted when exactly n strangers get in.

    Args:
        known_medians: test strangeness per enrolled driver.
        unknown_medians: test strangeness per stranger.
        n_strangers_in: how many of the least strange strangers to admit.

    Returns:
        Fraction of enrolled drivers at or below the threshold.
    """
    return float(accepted_mask(known_medians, unknown_medians,
                               n_strangers_in).mean())


def main() -> None:
    """Score each partition and write strict_gate.md."""
    inputs = load_inputs(WINDOW)
    features, drivers, starts = (inputs["E"], inputs["driver"],
                                 inputs["start_time"])
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    results = {n: [] for n in STRANGERS_ADMITTED}
    for index, (known, unknown) in enumerate(partitions, start=1):
        train, known_test, unknown_test = test_indices(drivers, starts, known,
                                                       unknown)
        _, known_medians = driver_medians(
            open_scores(features, drivers, train, known_test),
            drivers[known_test])
        _, unknown_medians = driver_medians(
            open_scores(features, drivers, train, unknown_test),
            drivers[unknown_test])
        for n in STRANGERS_ADMITTED:
            results[n].append(enrolled_admitted(known_medians, unknown_medians, n))
        print(f"partition {index}: enrolled admitted when 0 / 1 / 2 strangers "
              "get in: " + " / ".join(f"{results[n][-1]:.0%}"
                                      for n in STRANGERS_ADMITTED), flush=True)

    lines = [
        "# exp10 add-on — the cost of a strict gate", "",
        "Frozen Mantis-8M, block 1, `mean_token`, 90 s; five 36 / 10 partitions; "
        "driver level. Threshold placed with knowledge of the test strangers' "
        "scores: the **best case** for a strict gate. Mean ± sd over partitions.",
        "",
        "| Strangers admitted | Enrolled drivers admitted | Enrolled drivers turned away |",
        "|--:|--:|--:|"]
    for n in STRANGERS_ADMITTED:
        values = np.array(results[n])
        lines.append(f"| {n} of 10 ({10 * n}%) | {100 * values.mean():.1f}% ± "
                     f"{100 * values.std():.1f} | {100 * (1 - values.mean()):.1f}% |")
    lines += ["", "With 10 strangers per partition, stranger rates move in steps "
              "of 10%. Placing the threshold on test strangers is optimistic, so "
              "real-world costs would be at least this high."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
