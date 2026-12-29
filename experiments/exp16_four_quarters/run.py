"""exp16 — the headline configuration tested on each quarter of every drive.

Rules are fixed in README.md. Scoring is exp15's, with a quarter splitter.

Run from the repo root (CPU only):
    python -u -m experiments.exp16_four_quarters.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp09_level_features.run import load_inputs
from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  load_conditions)
from experiments.exp15_reverse_split.run import (N_BOOTSTRAP, WINDOW,
                                                 closed_set, open_set)
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_unknown_partitions

QUARTERS = ("Q1", "Q2", "Q3", "Q4")
GAP_WINDOWS = 1
PARTITIONS_NEEDED = 4
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def split_quarter(starts: np.ndarray,
                  quarter: str) -> tuple[np.ndarray, np.ndarray]:
    """Test on one quarter of a driver's windows, train on the rest.

    Args:
        starts: window start times of one driver.
        quarter: "Q1" to "Q4".

    Returns:
        (train positions, test positions) into starts, with GAP_WINDOWS
        windows dropped on each side of the test quarter.
    """
    order = np.argsort(starts)
    edges = np.linspace(0, len(order), 5).round().astype(int)
    k = QUARTERS.index(quarter)
    first, last = edges[k], edges[k + 1]
    test = order[first:last]
    train = np.concatenate([order[:max(first - GAP_WINDOWS, 0)],
                            order[last + GAP_WINDOWS:]])
    return train, test


def accuracy_interval(closed: dict) -> tuple[float, float]:
    """95% interval of accuracy from resampling drivers.

    Args:
        closed: closed-set result with per-driver correct and total counts.

    Returns:
        (lower, upper).
    """
    correct, total = np.array(closed["correct"]), np.array(closed["total"])
    picks = np.random.default_rng(SEED).integers(
        len(total), size=(N_BOOTSTRAP, len(total)))
    samples = correct[picks].sum(axis=1) / total[picks].sum(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return float(low), float(high)


def reading(aurocs: dict[str, np.ndarray]) -> str:
    """Apply the pre-registered reading to driver AUROC per partition.

    Args:
        aurocs: quarter -> AUROC per partition.

    Returns:
        Flagged sentence.
    """
    means = {q: values.mean() for q, values in aurocs.items()}
    others = [q for q in QUARTERS if q != "Q1"]
    start_special = (min(means, key=means.get) == "Q1" and all(
        (aurocs["Q1"] < aurocs[q]).sum() >= PARTITIONS_NEEDED for q in others))
    middle_better = min(means["Q2"], means["Q3"]) > max(means["Q1"],
                                                         means["Q4"])
    if start_special:
        return "🔴 The start of the drive is special (rule met)."
    if middle_better:
        return ("🔴 Predicting beyond the training period is hard "
                "(rule met).")
    return "🟡 Neither rule met: no conclusion."


def write_report(results: dict) -> None:
    """Write results.md, frozen Mantis first.

    Args:
        results: {arm: {quarter: {"closed", "open"}}}.
    """
    lines = ["# exp16 — test on each quarter of the drive", "",
             "Train on the other three quarters (one window gap on each side "
             "of the test quarter). Configuration unchanged.", ""]
    for arm, by_quarter in results.items():
        aurocs = {q: np.array(by_quarter[q]["open"]["auroc"])
                  for q in QUARTERS}
        role = "decides" if arm == "Frozen Mantis" else "descriptive"
        lines += [f"## {arm} ({role})", "",
                  "| Test quarter | Top-1 (95% over drivers) | Driver AUROC | "
                  "AUROC per partition | Strict gate admitted | Trip link, "
                  "temperature |", "|---|--:|--:|---|--:|--:|"]
        for q in QUARTERS:
            c, o = by_quarter[q]["closed"], by_quarter[q]["open"]
            low, high = accuracy_interval(c)
            lines.append(
                f"| {q} | {c['accuracy']:.1%} ({low:.1%} to {high:.1%}) | "
                f"{aurocs[q].mean():.3f} ± {aurocs[q].std():.3f} | "
                + ", ".join(f"{v:.2f}" for v in aurocs[q])
                + f" | {np.mean(o['admitted']):.1%} | "
                f"{c['closeness_temperature']:.3f} "
                f"(p={c['p_temperature']:.4f}) |")
        lines += ["", f"**Reading:** {reading(aurocs)}" if role == "decides"
                  else f"Same rule, for comparison only: {reading(aurocs)}",
                  ""]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score both arms on all four quarters."""
    inputs = load_inputs(WINDOW)
    names = np.unique(inputs["driver"])
    conditions = load_conditions(names)
    ranks = {c: closeness_ranks(conditions[c]) for c in ("temperature",
                                                          "date")}
    partitions = known_unknown_partitions(inputs["driver"],
                                          n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    results = {}
    for arm, key in (("Frozen Mantis", "E"), ("Channel statistics",
                                               "level")):
        results[arm] = {}
        for quarter in QUARTERS:
            results[arm][quarter] = {
                "closed": closed_set(inputs[key], inputs, names, ranks,
                                     quarter, split_quarter),
                "open": open_set(inputs[key], inputs, partitions, quarter,
                                 split_quarter)}
            print(arm, quarter,
                  f"top-1 {results[arm][quarter]['closed']['accuracy']:.3f}",
                  "AUROC "
                  f"{np.mean(results[arm][quarter]['open']['auroc']):.3f}",
                  flush=True)
        RESULTS_JSON.write_text(json.dumps(results, indent=2))
    write_report(results)


if __name__ == "__main__":
    main()
