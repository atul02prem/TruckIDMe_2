"""exp12 — which channels carry the trip's temperature, and does removing them help?

Rules (removal rule, random control, primary question) are fixed in README.md.

Run from the repo root (CPU only), after QC.verify_drive_dates:
    python -u -m experiments.exp12_temperature_channels.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import false_discovery_control, spearmanr
from sklearn.metrics import roc_auc_score

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       open_scores)
from experiments.exp09_level_features.run import load_inputs
from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  error_weights,
                                                  load_conditions,
                                                  shuffle_test, wrong_windows)
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED, test_indices
from src.models.splits import known_unknown_partitions, split_by_driver

WINDOW = 90.0
HIDDEN_DIM = 256
FALSE_DISCOVERY_RATE = 0.05
N_RANDOM = 50
N_SHUFFLES = 10_000
HEADLINE_AUROC = 0.717
CHECK_TOLERANCE = 0.005
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def channel_correlations(level: np.ndarray, drivers: np.ndarray,
                         train: np.ndarray, names: np.ndarray,
                         temperature: np.ndarray
                         ) -> tuple[np.ndarray, np.ndarray]:
    """Correlate each channel's per-driver mean and sd with temperature.

    Args:
        level: (windows, 100), 50 channel means then 50 channel sds.
        drivers: driver id per window.
        train: training positions; test windows are not used.
        names: driver ids, aligned with temperature.
        temperature: one value per driver.

    Returns:
        (Spearman rho, false-discovery-adjusted p), each (2, 50): means, sds.
    """
    per_driver = np.stack([level[train][drivers[train] == name].mean(axis=0)
                           for name in names])
    tests = [spearmanr(column, temperature) for column in per_driver.T]
    # A channel that never varies has no correlation; treat it as unlinked.
    rho = np.nan_to_num([t.statistic for t in tests], nan=0.0)
    p = np.nan_to_num([t.pvalue for t in tests], nan=1.0)
    return rho.reshape(2, -1), false_discovery_control(p).reshape(2, -1)


def keep_channels(inputs: dict, kept: np.ndarray) -> dict[str, np.ndarray]:
    """Restrict both representations to some channels.

    Args:
        inputs: output of load_inputs.
        kept: channel positions to keep.

    Returns:
        {"E": embedding, "level": channel statistics} with only those channels.
    """
    n_windows, n_channels = len(inputs["E"]), len(inputs["channels"])
    blocks = inputs["E"].reshape(n_windows, n_channels, HIDDEN_DIM)
    statistics = inputs["level"].reshape(n_windows, 2, n_channels)
    return {"E": blocks[:, kept].reshape(n_windows, -1),
            "level": statistics[:, :, kept].reshape(n_windows, -1)}


def driver_auroc(features: np.ndarray, inputs: dict,
                 partitions: list) -> float:
    """Mean driver-level open-set AUROC over the partitions.

    Args:
        features: one row per window.
        inputs: output of load_inputs, for driver ids and start times.
        partitions: (enrolled, stranger) driver ids per partition.

    Returns:
        Mean AUROC, higher meaning strangers are better separated.
    """
    drivers, values = inputs["driver"], []
    for known, unknown in partitions:
        train, inside, outside = test_indices(drivers, inputs["start_time"],
                                              known, unknown)
        query = np.concatenate([inside, outside])
        names, medians = driver_medians(
            open_scores(features, drivers, train, query), drivers[query])
        values.append(roc_auc_score(np.isin(names, unknown), medians))
    return float(np.mean(values))


def evaluate(features: np.ndarray, inputs: dict, names: np.ndarray,
             ranks: np.ndarray, partitions: list) -> dict[str, float]:
    """Accuracy, link to temperature, and open-set AUROC of one feature set.

    Args:
        features: one row per window.
        inputs: output of load_inputs.
        names: sorted driver ids.
        ranks: temperature closeness ranks from exp11.
        partitions: open-set partitions.

    Returns:
        {"accuracy", "closeness", "p", "auroc"}.
    """
    true, named, n_test = wrong_windows(features, inputs["driver"],
                                        inputs["start_time"], names, "full")
    closeness, p = shuffle_test(error_weights(true, named, len(names)), ranks,
                                N_SHUFFLES, np.random.default_rng(SEED))
    return {"accuracy": 1 - len(true) / n_test, "closeness": closeness, "p": p,
            "auroc": driver_auroc(features, inputs, partitions)}


def write_report(channels: list[str], rho: np.ndarray, q: np.ndarray,
                 removed: np.ndarray, results: dict) -> None:
    """Write results.md: the removal outcome first, then every channel.

    Args:
        channels: SPN per channel.
        rho: (2, 50) correlations.
        q: (2, 50) adjusted p-values.
        removed: positions of the removed channels.
        results: {arm: {"all", "removed", "random"}}.
    """
    lines = ["# exp12 — removing the channels that follow temperature", "",
             f"Removed {len(removed)} of {len(channels)} channels: "
             + ", ".join(f"SPN {channels[i]}" for i in removed) + ".", "",
             "Closeness: 0.5 means errors are unrelated to temperature; lower "
             f"means they follow it. Random: {N_RANDOM} removals of the same "
             "number of channels, median (5th to 95th percentile).", ""]
    for arm, label in (("E", "Frozen Mantis (primary)"),
                       ("level", "Channel statistics (descriptive)")):
        r = results[arm]
        lines += [f"## {label}", "",
                  "| | All 50 | Temperature channels removed | Random removed |",
                  "|---|--:|--:|--:|"]
        for key, title, scale, fmt in (
                ("closeness", "Closeness", 1, ".3f"),
                ("accuracy", "Top-1 accuracy (%)", 100, ".1f"),
                ("auroc", "Driver AUROC", 1, ".3f")):
            low, mid, high = scale * np.percentile(
                [x[key] for x in r["random"]], [5, 50, 95])
            lines.append(f"| {title} | {scale * r['all'][key]:{fmt}} | "
                         f"{scale * r['removed'][key]:{fmt}} | {mid:{fmt}} "
                         f"({low:{fmt}} to {high:{fmt}}) |")
        lines.append(f"| p of the link | {r['all']['p']:.4f} | "
                     f"{r['removed']['p']:.4f} | |")
        limit = np.percentile([x["closeness"] for x in r["random"]], 95)
        weaker = r["removed"]["closeness"] > limit
        lines += ["", ("🟢 Link weakened more than by random removal."
                       if weaker else
                       "🔴 Link not weakened more than by random removal."), ""]
    lines += ["## Every channel, strongest link first", "",
              "🔴 removed · 🟢 kept. rho is the Spearman correlation with "
              "outside temperature across 46 drivers.", "",
              "| | SPN | rho, mean | adj. p | rho, sd | adj. p |",
              "|---|--:|--:|--:|--:|--:|"]
    for i in np.argsort(q.min(axis=0), kind="stable"):
        lines.append(f"| {'🔴' if i in removed else '🟢'} | {channels[i]} | "
                     f"{rho[0, i]:+.2f} | {q[0, i]:.4f} | {rho[1, i]:+.2f} | "
                     f"{q[1, i]:.4f} |")
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Select channels by the fixed rule, remove them, compare with random."""
    inputs = load_inputs(WINDOW)
    drivers = inputs["driver"]
    channels = [str(c) for c in inputs["channels"]]
    names = np.unique(drivers)
    temperature = load_conditions(names)["temperature"]
    ranks = closeness_ranks(temperature)
    train, _ = split_by_driver(drivers, inputs["start_time"])
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)

    rho, q = channel_correlations(inputs["level"], drivers, train, names,
                                  temperature)
    removed = np.flatnonzero(q.min(axis=0) < FALSE_DISCOVERY_RATE)
    print(f"removed {len(removed)}: {[channels[i] for i in removed]}",
          flush=True)
    if not 0 < len(removed) < len(channels):
        raise RuntimeError("the rule removed no channel, or all of them")

    everything = np.arange(len(channels))
    rng = np.random.default_rng(SEED)
    draws = [np.sort(rng.choice(len(channels), len(channels) - len(removed),
                                replace=False)) for _ in range(N_RANDOM)]
    subsets = ([("all", everything), ("removed",
                                      np.setdiff1d(everything, removed))]
               + [("random", kept) for kept in draws])
    results = {arm: {"random": []} for arm in ("E", "level")}
    for step, (kind, kept) in enumerate(subsets):
        for arm, features in keep_channels(inputs, kept).items():
            scores = evaluate(features, inputs, names, ranks, partitions)
            if kind == "random":
                results[arm]["random"].append(scores)
            else:
                results[arm][kind] = scores
                print(kind, arm, scores, flush=True)
        if step == 0 and abs(results["E"]["all"]["auroc"]
                             - HEADLINE_AUROC) > CHECK_TOLERANCE:
            raise ValueError("headline AUROC not reproduced")
        if step % 10 == 0:
            print(f"{step + 1} of {len(subsets)} subsets", flush=True)

    RESULTS_JSON.write_text(json.dumps(
        {"removed": [channels[i] for i in removed], "results": results},
        indent=2))
    write_report(channels, rho, q, removed, results)


if __name__ == "__main__":
    main()
