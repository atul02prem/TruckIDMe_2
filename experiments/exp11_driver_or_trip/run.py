"""exp11 — are drivers with similar trip conditions confused more often?

Every driver drove once, so driver and trip are confounded. If the model partly
reads the trip, its wrong names should fall on drivers whose trips were similar
(outside temperature, time of day, calendar date). Rules are fixed in README.md.

Run from the repo root (CPU only), after QC.verify_drive_dates:
    python -u -m experiments.exp11_driver_or_trip.run
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp09_level_features.run import load_inputs
from src.config import OUT_REPORTS
from src.models.splits import split_by_driver

WINDOW = 90.0
SEED = 42                       # also the headline's PCA seed
# label -> (key in load_inputs, PCA solver, top-1 it must reproduce)
ARMS = {"Frozen Mantis": ("E", "auto", 0.449),
        "Channel statistics": ("level", "auto", 0.488),
        "Frozen Mantis, exact PCA": ("E", "full", 0.435)}
CHECK_TOLERANCE = 0.005
PRIMARY = ("Frozen Mantis", "temperature")
ALPHA = 0.05
N_SHUFFLES = 10_000
PLANTED_SHARES = (0.0, 0.1, 0.2, 0.3)
N_PLANTED_REPEATS = 200
N_PLANTED_SHUFFLES = 500
N_SIMILAR = 5                   # planted errors go to one of the 5 closest trips
CONDITIONS_CSV = OUT_REPORTS / "drive_dates.csv"
RESULTS_MD = Path(__file__).parent / "results.md"


def load_conditions(names: np.ndarray) -> dict[str, np.ndarray]:
    """Load one value per driver for each trip condition.

    Args:
        names: driver ids, in the order to return.

    Returns:
        {condition: value per driver}.

    Raises:
        ValueError: if a driver is missing, has a null, or failed the date QC.
    """
    table = pd.read_csv(CONDITIONS_CSV).set_index("driver").reindex(names)
    columns = ["ambient_median_c", "start_hour", "date", "flag"]
    if table[columns].isna().any().any() or (table["flag"] != "🟢").any():
        raise ValueError("conditions incomplete or flagged: see drive_dates.md")
    days = (pd.to_datetime(table["date"]) - pd.Timestamp("2024-01-01")).dt.days
    return {"temperature": table["ambient_median_c"].to_numpy(dtype=float),
            "time of day": table["start_hour"].to_numpy(dtype=float),
            "date": days.to_numpy(dtype=float)}


def closeness_ranks(values: np.ndarray) -> np.ndarray:
    """Rank every other driver by how similar their trip was.

    Args:
        values: one condition value per driver.

    Returns:
        (n, n) matrix. Row a holds 0 for the most similar trip to a's and 1 for
        the least similar; ties share their average rank. Diagonal is 0.
    """
    n = len(values)
    ranks = np.zeros((n, n))
    for a in range(n):
        others = np.arange(n) != a
        gaps = np.abs(values[others] - values[a])
        ranks[a, others] = (rankdata(gaps) - 1) / (n - 2)
    return ranks


def error_weights(true: np.ndarray, named: np.ndarray, n: int) -> np.ndarray:
    """Share of each driver's wrong windows given to each other driver.

    Args:
        true: true driver position per wrong window.
        named: wrongly named driver position per wrong window.
        n: number of drivers.

    Returns:
        (n, n) matrix summing to 1, with every driver who has at least one
        error counting equally.
    """
    counts = np.zeros((n, n))
    np.add.at(counts, (true, named), 1)
    totals = counts.sum(axis=1)
    has_errors = totals > 0
    counts[has_errors] /= totals[has_errors, None]
    return counts / has_errors.sum()


def shuffle_test(weights: np.ndarray, ranks: np.ndarray, n_shuffles: int,
                 rng: np.random.Generator) -> tuple[float, float]:
    """Compare the real closeness of errors with shuffled trip conditions.

    Whole drivers are shuffled, not windows: windows of one driver are not
    independent, and a driver who attracts many errors stays one who does.

    Args:
        weights: output of error_weights.
        ranks: output of closeness_ranks.
        n_shuffles: number of shuffles.
        rng: random generator.

    Returns:
        (mean closeness rank of the errors, one-sided p-value). About 0.5 means
        no link; lower means errors fall on similar trips.
    """
    observed = float((weights * ranks).sum())
    shuffled = np.empty(n_shuffles)
    for i in range(n_shuffles):
        order = rng.permutation(len(ranks))
        shuffled[i] = (weights * ranks[np.ix_(order, order)]).sum()
    as_extreme = int((shuffled <= observed + 1e-12).sum())
    return observed, (1 + as_extreme) / (1 + n_shuffles)


def detection_rate(true: np.ndarray, named: np.ndarray, ranks: np.ndarray,
                   share: float, rng: np.random.Generator) -> float:
    """How often the test notices a trip effect of a known size.

    Conditions are shuffled first, which removes any real link. Then `share` of
    the errors are redirected to a driver with one of the most similar trips.

    Args:
        true: true driver position per wrong window.
        named: wrongly named driver position per wrong window.
        ranks: output of closeness_ranks.
        share: share of errors to redirect.
        rng: random generator.

    Returns:
        Share of repeats with p < ALPHA. At share 0 this is the false-alarm
        rate and should be near ALPHA.
    """
    n = len(ranks)
    detected = 0
    for _ in range(N_PLANTED_REPEATS):
        order = rng.permutation(n)
        fake = ranks[np.ix_(order, order)]
        masked = fake + 2 * np.eye(n)      # never redirect a window to itself
        similar = np.argsort(masked, axis=1)[:, :N_SIMILAR]
        redirect = rng.random(len(true)) < share
        choice = similar[true, rng.integers(N_SIMILAR, size=len(true))]
        weights = error_weights(true, np.where(redirect, choice, named), n)
        detected += shuffle_test(weights, fake, N_PLANTED_SHUFFLES,
                                 rng)[1] < ALPHA
    return detected / N_PLANTED_REPEATS


def wrong_windows(features: np.ndarray, drivers: np.ndarray,
                  starts: np.ndarray, names: np.ndarray, solver: str,
                  expected: float | None = None) -> tuple[np.ndarray, np.ndarray, int]:
    """Closed-set predictions on test, reduced to the wrongly named windows.

    Args:
        features: one row per window.
        drivers: driver id per window.
        starts: window start time per window.
        names: sorted driver ids.
        solver: PCA solver, "auto" or "full".
        expected: top-1 accuracy to reproduce, or None to skip the check.

    Returns:
        (true position, named position, number of test windows).

    Raises:
        ValueError: if the reported accuracy is not reproduced.
    """
    train, test = split_by_driver(drivers, starts)
    predicted = lda_predictions(features, drivers, train, test,
                                pca_seed=SEED, svd_solver=solver)
    actual = drivers[test]
    accuracy = float((predicted == actual).mean())
    if expected is not None and abs(accuracy - expected) > CHECK_TOLERANCE:
        raise ValueError(f"top-1 {accuracy:.3f}, expected {expected:.3f}")
    wrong = predicted != actual
    return (np.searchsorted(names, actual[wrong]),
            np.searchsorted(names, predicted[wrong]), len(test))


def write_report(rows: list[dict], power: dict[float, float],
                 sizes: dict[str, str]) -> None:
    """Write results.md, primary test first.

    Args:
        rows: one dict per (arm, condition) with closeness and p.
        power: detection rate per planted share, primary test.
        sizes: "wrong / test windows" per arm label.
    """
    ordered = sorted(rows, key=lambda r: not r["primary"])
    lines = [
        "# exp11 — driver or trip?", "",
        "Do wrong names fall on drivers with similar trips? Closeness is 0 for "
        "the most similar trip and 1 for the least; **about 0.5 means no "
        "link**, lower means the model confuses similar trips.", "",
        "Wrong / test windows: "
        + "; ".join(f"{k} {v}" for k, v in sizes.items()) + ".", "",
        "🔴 errors follow the trip (p < 0.05) · 🟡 not detected, which is "
        "**not** proof of absence", "",
        "| | Test | Features | Condition | Closeness | p |",
        "|---|---|---|---|--:|--:|"]
    for r in ordered:
        mark = "🔴" if r["p"] < ALPHA else "🟡"
        role = "**primary**" if r["primary"] else "descriptive"
        lines.append(f"| {mark} | {role} | {r['arm']} | {r['condition']} | "
                     f"{r['closeness']:.3f} | {r['p']:.4f} |")
    lines += ["", "Only the primary row decides. The other p-values are not "
              "corrected for multiple testing.", "",
              "## Could the primary test have noticed an effect?", "",
              f"Planted effect: a share of errors redirected to one of the "
              f"{N_SIMILAR} most similar trips. The 0% row is the false-alarm "
              "rate.", "",
              "| Errors redirected | Detected |", "|--:|--:|"]
    lines += [f"| {s:.0%} | {d:.0%} |" for s, d in power.items()]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Run every arm and condition, then the planted-effect check."""
    inputs = load_inputs(WINDOW)
    drivers, starts = inputs["driver"], inputs["start_time"]
    names = np.unique(drivers)
    ranks = {c: closeness_ranks(v) for c, v in load_conditions(names).items()}
    rng = np.random.default_rng(SEED)

    rows, sizes, power = [], {}, {}
    for label, (key, solver, expected) in ARMS.items():
        true, named, n_test = wrong_windows(inputs[key], drivers, starts,
                                            names, solver, expected)
        sizes[label] = f"{len(true)} / {n_test}"
        weights = error_weights(true, named, len(names))
        for condition, rank in ranks.items():
            closeness, p = shuffle_test(weights, rank, N_SHUFFLES, rng)
            rows.append({"arm": label, "condition": condition, "p": p,
                         "closeness": closeness,
                         "primary": (label, condition) == PRIMARY})
            print(f"{label}, {condition}: {closeness:.3f}, p={p:.4f}",
                  flush=True)
        if label == PRIMARY[0]:
            power = {s: detection_rate(true, named, ranks[PRIMARY[1]], s, rng)
                     for s in PLANTED_SHARES}
    write_report(rows, power, sizes)


if __name__ == "__main__":
    main()
