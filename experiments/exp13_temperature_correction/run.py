"""exp13 — subtract the part of each feature that temperature predicts.

Method, control and decision rules are fixed in README.md.

Run from the repo root (CPU only), after exp12:
    python -u -m experiments.exp13_temperature_correction.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       open_scores)
from experiments.exp09_level_features.run import load_inputs
from experiments.exp11_driver_or_trip.run import (ALPHA, closeness_ranks,
                                                  error_weights,
                                                  load_conditions,
                                                  shuffle_test, wrong_windows)
from experiments.exp12_temperature_channels.run import (CHECK_TOLERANCE,
                                                        HEADLINE_AUROC,
                                                        HIDDEN_DIM,
                                                        N_SHUFFLES)
from experiments.exp12_temperature_channels.run import \
    RESULTS_JSON as EXP12_JSON
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED, test_indices
from src.models.splits import known_unknown_partitions, split_by_driver

WINDOW = 90.0
N_CONTROL = 50
PRIMARY = "Frozen Mantis, all channels"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def correct_features(features: np.ndarray, drivers: np.ndarray,
                     train: np.ndarray, names: np.ndarray,
                     conditions: np.ndarray, columns: np.ndarray
                     ) -> np.ndarray:
    """Subtract the linear effect of trip conditions, leaving one driver out.

    Args:
        features: one row per window.
        drivers: driver id per window.
        train: training positions; only their drivers are used for fitting.
        names: every driver id, aligned with conditions.
        conditions: (drivers, k) trip conditions.
        columns: feature columns to correct; the others are left as they are.

    Returns:
        Corrected copy of features.
    """
    corrected = features.astype(np.float64)
    fitted = np.isin(names, drivers[train])
    means = np.zeros((len(names), len(columns)))
    for i in np.flatnonzero(fitted):
        own = train[drivers[train] == names[i]]
        means[i] = corrected[np.ix_(own, columns)].mean(axis=0)
    for i, name in enumerate(names):
        others = fitted & (np.arange(len(names)) != i)
        centre = conditions[others].mean(axis=0)
        slopes = np.linalg.lstsq(conditions[others] - centre,
                                 means[others] - means[others].mean(axis=0),
                                 rcond=None)[0]
        rows = np.flatnonzero(drivers == name)
        corrected[np.ix_(rows, columns)] -= (conditions[i] - centre) @ slopes
    return corrected


def evaluate(features: np.ndarray, inputs: dict, names: np.ndarray,
             partitions: list, ranks: dict[str, np.ndarray],
             conditions: np.ndarray | None, columns: np.ndarray) -> dict:
    """Correct, then score closed set, trip link and open set.

    Args:
        features: one row per window.
        inputs: output of load_inputs.
        names: sorted driver ids.
        partitions: (enrolled, stranger) driver ids per partition.
        ranks: closeness ranks for "temperature" and "date" (always the real
            ones, also in the control).
        conditions: (drivers, k) conditions to correct for, or None for no
            correction.
        columns: feature columns to correct.

    Returns:
        accuracy, auroc, auroc_sd, and closeness and p for each condition.
    """
    drivers, starts = inputs["driver"], inputs["start_time"]

    def prepared(train: np.ndarray) -> np.ndarray:
        if conditions is None:
            return features
        return correct_features(features, drivers, train, names, conditions,
                                columns)

    train, _ = split_by_driver(drivers, starts)
    true, named, n_test = wrong_windows(prepared(train), drivers, starts,
                                        names, "full")
    out = {"accuracy": 1 - len(true) / n_test}
    weights = error_weights(true, named, len(names))
    for condition, rank in ranks.items():
        out[f"closeness_{condition}"], out[f"p_{condition}"] = shuffle_test(
            weights, rank, N_SHUFFLES, np.random.default_rng(SEED))

    aurocs = []
    for known, unknown in partitions:
        train, inside, outside = test_indices(drivers, starts, known, unknown)
        query = np.concatenate([inside, outside])
        ids, medians = driver_medians(
            open_scores(prepared(train), drivers, train, query),
            drivers[query])
        aurocs.append(roc_auc_score(np.isin(ids, unknown), medians))
    out["auroc"], out["auroc_sd"] = float(np.mean(aurocs)), float(
        np.std(aurocs))
    return out


def verdict(value: float, control: list[float], removed: float) -> str:
    """Apply decision rule 2.

    Args:
        value: score after the real correction.
        control: scores after the shuffled corrections.
        removed: exp12 score with the six channels removed.

    Returns:
        Flagged verdict.
    """
    if value >= np.percentile(control, 5):
        return "🟢 holds"
    return "🔴 collapses" if value <= removed else "🟡 partly trip"


def write_report(results: dict, exp12: dict) -> None:
    """Write results.md, primary arm first.

    Args:
        results: {arm: {"before", "after", "control"}}.
        exp12: exp12 results of frozen Mantis with six channels removed.
    """
    lines = ["# exp13 — subtracting what temperature predicts", "",
             "Closeness: 0.5 means errors are unrelated to the condition; "
             f"lower means they follow it. Control: the same correction with "
             f"shuffled conditions, {N_CONTROL} times, median (5th to 95th "
             "percentile).", ""]
    for arm, r in results.items():
        role = "primary" if arm == PRIMARY else "descriptive"
        lines += [f"## {arm} ({role})", "",
                  "| | Before | After correction | Shuffled control |",
                  "|---|--:|--:|--:|"]
        for key, title, scale, fmt in (
                ("accuracy", "Top-1 accuracy (%)", 100, ".1f"),
                ("auroc", "Driver AUROC", 1, ".3f"),
                ("closeness_temperature", "Closeness, temperature", 1, ".3f"),
                ("closeness_date", "Closeness, date", 1, ".3f")):
            low, mid, high = scale * np.percentile(
                [c[key] for c in r["control"]], [5, 50, 95])
            lines.append(f"| {title} | {scale * r['before'][key]:{fmt}} | "
                         f"{scale * r['after'][key]:{fmt}} | {mid:{fmt}} "
                         f"({low:{fmt}} to {high:{fmt}}) |")
        for condition in ("temperature", "date"):
            lines.append(f"| p, {condition} link | "
                         f"{r['before'][f'p_{condition}']:.4f} | "
                         f"{r['after'][f'p_{condition}']:.4f} | |")
        lines += ["", f"AUROC sd over partitions: before "
                  f"{r['before']['auroc_sd']:.3f}, after "
                  f"{r['after']['auroc_sd']:.3f}.", ""]
        if arm == PRIMARY:
            gone = r["after"]["p_temperature"] >= ALPHA
            lines += ["**Rule 1, did the correction work?** "
                      + ("🟢 link no longer detected." if gone else
                         "🔴 link still significant: partial answer only."),
                      ""]
            for key, title in (("accuracy", "accuracy"), ("auroc", "AUROC")):
                flag = verdict(r["after"][key],
                               [c[key] for c in r["control"]], exp12[key])
                lines += [f"**Rule 2, {title}:** {flag}.", ""]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Run the correction and its shuffled control for every arm."""
    inputs = load_inputs(WINDOW)
    exp12 = json.loads(EXP12_JSON.read_text())
    names = np.unique(inputs["driver"])
    values = load_conditions(names)
    ranks = {c: closeness_ranks(values[c]) for c in ("temperature", "date")}
    # Scaled so temperature and date are comparable in the joint fit.
    scaled = {c: (values[c] - values[c].mean()) / values[c].std()
              for c in ranks}
    temperature = scaled["temperature"][:, None]
    both = np.column_stack([scaled["temperature"], scaled["date"]])
    partitions = known_unknown_partitions(inputs["driver"],
                                          n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    every = np.arange(inputs["E"].shape[1])
    linked = np.isin(inputs["channels"].astype(str), exp12["removed"])
    arms = {PRIMARY: ("E", temperature, every),
            "Frozen Mantis, six exp12 channels only":
                ("E", temperature, every[np.repeat(linked, HIDDEN_DIM)]),
            "Frozen Mantis, temperature and date": ("E", both, every),
            "Channel statistics, all channels":
                ("level", temperature, np.arange(inputs["level"].shape[1]))}

    results = {}
    for arm, (key, conditions, columns) in arms.items():
        rng = np.random.default_rng(SEED)
        score = lambda c: evaluate(inputs[key], inputs, names, partitions,
                                   ranks, c, columns)
        results[arm] = {"before": score(None), "after": score(conditions)}
        print(arm, results[arm], flush=True)
        if arm == PRIMARY and abs(results[arm]["before"]["auroc"]
                                  - HEADLINE_AUROC) > CHECK_TOLERANCE:
            raise ValueError("headline AUROC not reproduced")
        results[arm]["control"] = [
            score(conditions[rng.permutation(len(names))])
            for _ in range(N_CONTROL)]
        print(f"{arm}: control done", flush=True)
        RESULTS_JSON.write_text(json.dumps(results, indent=2))
    write_report(results, exp12["results"]["E"]["removed"])


if __name__ == "__main__":
    main()
