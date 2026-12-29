"""exp15 — the headline configuration with the time split reversed.

Rules are fixed in README.md.

Run from the repo root (CPU only):
    python -u -m experiments.exp15_reverse_split.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       lda_predictions,
                                                       open_scores)
from experiments.exp09_level_features.run import load_inputs
from experiments.exp10_frozen_operating_point.strict_gate import accepted_mask
from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  error_weights,
                                                  load_conditions,
                                                  shuffle_test)
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import TEST_START, TRAIN_END, known_unknown_partitions

WINDOW = 90.0
DIRECTIONS = ("forward", "reverse")
N_SHUFFLES = 10_000
N_BOOTSTRAP = 10_000
# Forward split of frozen Mantis, as reported (exact PCA; exp10 strict gate).
EXPECTED = {"accuracy": 0.4345, "auroc": 0.717, "admitted": 0.300}
CHECK_TOLERANCE = 0.005
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def split_one_driver(starts: np.ndarray,
                     direction: str) -> tuple[np.ndarray, np.ndarray]:
    """Train and test positions for one driver's windows.

    The reverse split is the mirror image of the forward one, so both use the
    same numbers of training and test windows.

    Args:
        starts: window start times of one driver.
        direction: "forward" (train early, test late) or "reverse".

    Returns:
        (train positions, test positions) into starts.
    """
    order = np.argsort(starts)
    n = len(order)
    n_train, n_test = int(TRAIN_END * n), n - int(TEST_START * n)
    if direction == "forward":
        return order[:n_train], order[n - n_test:]
    return order[n - n_train:], order[:n_test]


def split_drivers(drivers: np.ndarray, starts: np.ndarray, chosen: np.ndarray,
                  direction: str, splitter=split_one_driver
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Apply the split to every chosen driver.

    Args:
        drivers: driver id per window.
        starts: window start time per window.
        chosen: driver ids to include.
        direction: name of the split, passed to splitter.
        splitter: maps (one driver's start times, direction) to (train, test)
            positions; exp16 passes its own.

    Returns:
        (train index, test index) into the full window arrays.
    """
    train, test = [], []
    for driver in chosen:
        positions = np.flatnonzero(drivers == driver)
        local_train, local_test = splitter(starts[positions], direction)
        train.append(positions[local_train])
        test.append(positions[local_test])
    return np.concatenate(train), np.concatenate(test)


def closed_set(features: np.ndarray, inputs: dict, names: np.ndarray,
               ranks: dict[str, np.ndarray], direction: str,
               splitter=split_one_driver) -> dict:
    """46-way accuracy, per-driver counts and the trip link.

    Args:
        features: one row per window.
        inputs: output of load_inputs.
        names: sorted driver ids.
        ranks: exp11 closeness ranks per condition.
        direction: name of the split.
        splitter: see split_drivers.

    Returns:
        accuracy, per-driver correct and total counts, closeness and p.
    """
    drivers, starts = inputs["driver"], inputs["start_time"]
    train, test = split_drivers(drivers, starts, names, direction, splitter)
    predicted = lda_predictions(features, drivers, train, test,
                                svd_solver="full")
    actual = drivers[test]
    correct = predicted == actual
    wrong = ~correct
    weights = error_weights(np.searchsorted(names, actual[wrong]),
                            np.searchsorted(names, predicted[wrong]),
                            len(names))
    out = {"accuracy": float(correct.mean()),
           "correct": [int(correct[actual == n].sum()) for n in names],
           "total": [int((actual == n).sum()) for n in names]}
    for condition, rank in ranks.items():
        closeness, p = shuffle_test(weights, rank, N_SHUFFLES,
                                    np.random.default_rng(SEED))
        out[f"closeness_{condition}"], out[f"p_{condition}"] = closeness, p
    return out


def open_set(features: np.ndarray, inputs: dict, partitions: list,
             direction: str, splitter=split_one_driver) -> dict:
    """Driver AUROC and strict-gate admission per partition.

    Args:
        features: one row per window.
        inputs: output of load_inputs.
        partitions: (enrolled, stranger) driver ids per partition.
        direction: name of the split.
        splitter: see split_drivers.

    Returns:
        Per-partition lists "auroc" and "admitted".
    """
    drivers, starts = inputs["driver"], inputs["start_time"]
    aurocs, admitted = [], []
    for known, unknown in partitions:
        train, inside = split_drivers(drivers, starts, known, direction,
                                      splitter)
        _, outside = split_drivers(drivers, starts, unknown, direction,
                                   splitter)
        query = np.concatenate([inside, outside])
        ids, medians = driver_medians(
            open_scores(features, drivers, train, query), drivers[query])
        stranger = np.isin(ids, unknown)
        aurocs.append(float(roc_auc_score(stranger, medians)))
        admitted.append(float(accepted_mask(medians[~stranger],
                                            medians[stranger], 0).mean()))
    return {"auroc": aurocs, "admitted": admitted}


def accuracy_difference(forward: dict, reverse: dict) -> tuple[float, float,
                                                               float]:
    """Reverse minus forward accuracy, with a 95% interval over drivers.

    Args:
        forward: closed-set result, forward split.
        reverse: closed-set result, reverse split.

    Returns:
        (difference, lower, upper).
    """
    counts = {d: (np.array(r["correct"]), np.array(r["total"]))
              for d, r in (("forward", forward), ("reverse", reverse))}
    picks = np.random.default_rng(SEED).integers(
        len(forward["total"]), size=(N_BOOTSTRAP, len(forward["total"])))

    def pooled(direction: str, rows) -> np.ndarray:
        correct, total = counts[direction]
        return correct[rows].sum(axis=-1) / total[rows].sum(axis=-1)

    every = np.arange(len(forward["total"]))
    samples = pooled("reverse", picks) - pooled("forward", picks)
    low, high = np.percentile(samples, [2.5, 97.5])
    return (float(pooled("reverse", every) - pooled("forward", every)),
            float(low), float(high))


def check_forward(result: dict) -> None:
    """Stop unless the forward split reproduces the reported headline.

    Args:
        result: frozen Mantis, forward split.

    Raises:
        ValueError: if any reported value is not reproduced.
    """
    found = {"accuracy": result["closed"]["accuracy"],
             "auroc": np.mean(result["open"]["auroc"]),
             "admitted": np.mean(result["open"]["admitted"])}
    for key, value in found.items():
        if abs(value - EXPECTED[key]) > CHECK_TOLERANCE:
            raise ValueError(f"forward {key}: {value:.4f}, "
                             f"expected {EXPECTED[key]}")


def write_report(results: dict) -> None:
    """Write results.md, frozen Mantis first.

    Args:
        results: {arm: {direction: {"closed", "open"}}}.
    """
    lines = ["# exp15 — forward against reverse time split", "",
             "Forward: train on the first 70% of each drive, test on the last "
             "25%. Reverse: train on the last 70%, test on the first 25%. "
             "Configuration unchanged.", ""]
    for arm, by_direction in results.items():
        f, r = by_direction["forward"], by_direction["reverse"]
        gap, low, high = accuracy_difference(f["closed"], r["closed"])
        auroc_gaps = np.subtract(r["open"]["auroc"], f["open"]["auroc"])
        flag = "🟢" if low > 0 else "🔴" if high < 0 else "🟡"
        lines += [f"## {arm}", "",
                  "| | Forward | Reverse | Reverse − forward |",
                  "|---|--:|--:|--:|",
                  f"| Top-1 accuracy | {f['closed']['accuracy']:.1%} | "
                  f"{r['closed']['accuracy']:.1%} | {flag} {100 * gap:+.1f} "
                  f"points (95%: {100 * low:+.1f} to {100 * high:+.1f}) |",
                  f"| Driver AUROC | {np.mean(f['open']['auroc']):.3f} ± "
                  f"{np.std(f['open']['auroc']):.3f} | "
                  f"{np.mean(r['open']['auroc']):.3f} ± "
                  f"{np.std(r['open']['auroc']):.3f} | "
                  f"{auroc_gaps.mean():+.3f} (per partition: "
                  + ", ".join(f"{g:+.2f}" for g in auroc_gaps) + ") |",
                  f"| Enrolled admitted, strict gate (best case) | "
                  f"{np.mean(f['open']['admitted']):.1%} | "
                  f"{np.mean(r['open']['admitted']):.1%} | |"]
        for condition in ("temperature", "date"):
            lines.append(
                f"| Trip link, {condition} (0.5 = none) | "
                f"{f['closed'][f'closeness_{condition}']:.3f} "
                f"(p={f['closed'][f'p_{condition}']:.4f}) | "
                f"{r['closed'][f'closeness_{condition}']:.3f} "
                f"(p={r['closed'][f'p_{condition}']:.4f}) | |")
        lines.append("")
    lines += ["🟢 reverse better · 🔴 reverse worse · 🟡 no clear "
              "difference (accuracy, interval over drivers)."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score both arms in both directions."""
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
        for direction in DIRECTIONS:
            results[arm][direction] = {
                "closed": closed_set(inputs[key], inputs, names, ranks,
                                     direction),
                "open": open_set(inputs[key], inputs, partitions, direction)}
            print(arm, direction,
                  f"top-1 {results[arm][direction]['closed']['accuracy']:.3f}",
                  f"AUROC {np.mean(results[arm][direction]['open']['auroc']):.3f}",
                  flush=True)
            if arm == "Frozen Mantis" and direction == "forward":
                check_forward(results[arm][direction])
        RESULTS_JSON.write_text(json.dumps(results, indent=2))
    write_report(results)


if __name__ == "__main__":
    main()
