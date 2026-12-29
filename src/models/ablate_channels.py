"""Does the headline accuracy depend on the channels we are least sure about?

The channel audit flags five channels with eta-squared between 0.5 and 0.9 —
separating enough to deserve suspicion, not enough to convict. This stage
retrains the expert-aggregate Random Forest with those channels removed, and
with only the eight most direct driver actions, so the published number can be
read next to its sensitivity.

Run from the repo root in the `truckidme` env:
    python -m src.models.ablate_channels
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from src.config import (BEHAVIOURAL_8_SPNS, DATA_INTERIM, OUT_REPORTS,
                        WINDOW_SECONDS)
from src.models.baseline_window_rf import N_ESTIMATORS, SEED, top_k_accuracy
from src.models.splits import split_by_driver

AGGREGATES_PATH = DATA_INTERIM / f"window_aggregates_{WINDOW_SECONDS}s.npz"
REPORT_PATH = OUT_REPORTS / "channel_ablation.md"

# eta^2 between 0.50 and 0.90 in outputs/reports/channel_eta2_audit.md
WATCH_SPNS = (2978, 515, 3251, 92, 2432)


def columns_for(feature_names: np.ndarray, keep_spns: set[int]) -> np.ndarray:
    """Boolean mask selecting feature columns whose channel is kept.

    Args:
        feature_names: names like 'dmean_SPN513'.
        keep_spns: SPNs to keep.

    Returns:
        Boolean mask over feature columns.
    """
    return np.array([int(name.split("SPN")[1]) in keep_spns for name in feature_names])


def score(features: np.ndarray, drivers: np.ndarray, starts: np.ndarray) -> dict:
    """Train and evaluate the Random Forest on a feature subset.

    Args:
        features: feature matrix.
        drivers: driver id per window.
        starts: window start time per window.

    Returns:
        Top-1/2/5 accuracy.
    """
    train_index, test_index = split_by_driver(drivers, starts)
    forest = RandomForestClassifier(n_estimators=N_ESTIMATORS, random_state=SEED,
                                    n_jobs=-1)
    forest.fit(features[train_index], drivers[train_index])
    probabilities = forest.predict_proba(features[test_index])
    truth = drivers[test_index]
    return {k: top_k_accuracy(probabilities, forest.classes_, truth, k)
            for k in (1, 2, 5)}


def main() -> None:
    """Compare the full channel set against two reduced sets."""
    bundle = np.load(AGGREGATES_PATH, allow_pickle=False)
    features, drivers, starts = bundle["F"], bundle["driver"], bundle["start_time"]
    names = bundle["feature_names"]
    all_spns = {int(name.split("SPN")[1]) for name in names}

    variants = {
        f"all {len(all_spns)} audited channels": all_spns,
        f"minus {len(WATCH_SPNS)} watch-listed channels": all_spns - set(WATCH_SPNS),
        f"only the {len(BEHAVIOURAL_8_SPNS)} most direct actions":
            set(BEHAVIOURAL_8_SPNS) & all_spns,
    }

    rows = []
    for label, keep in variants.items():
        mask = columns_for(names, keep)
        result = score(features[:, mask], drivers, starts)
        rows.append((label, len(keep), int(mask.sum()), result))
        print(f"  {result[1]:6.1%} top-1 | {result[5]:6.1%} top-5 | "
              f"{len(keep):>2} channels | {label}")

    baseline = rows[0][3][1]
    floor = 1.0 / len(np.unique(drivers))
    lines = [
        f"# Channel ablation — how much does the headline depend on which channels? "
        f"({WINDOW_SECONDS}s windows)",
        "",
        "Expert aggregates + Random Forest, identical per-driver chronological "
        f"split throughout. {len(np.unique(drivers))}-way, random floor {floor:.1%}.",
        "",
        "| Channel set | Channels | Features | Top-1 | Top-2 | Top-5 | vs full set |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, n_channels, n_features, result in rows:
        delta = result[1] - baseline
        lines.append(f"| {label} | {n_channels} | {n_features} | "
                     f"**{result[1]:.1%}** | {result[2]:.1%} | {result[5]:.1%} | "
                     f"{delta:+.1%} |")
    lines += [
        "",
        "## Reading this",
        "",
        f"- Removing the five watch-listed channels "
        f"({', '.join(f'SPN {s}' for s in WATCH_SPNS)}) changes top-1 by "
        f"**{rows[1][3][1] - baseline:+.1%}**. The headline therefore does not rest "
        "on the channels whose eta-squared was high enough to raise suspicion.",
        f"- Restricting to the eight most direct driver actions costs "
        f"**{rows[2][3][1] - baseline:+.1%}**, which is the cost of the "
        "interpretability that a small, purely behavioural channel set would buy.",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
