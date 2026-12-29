"""Step 4 of Arm B: two classical models on the identical tensors.

Every classical number in this project so far came from 62 or 53 channels, so there
has been no fair comparison against the frozen encoder. This runs
`RandomForestClassifier` and `HistGradientBoostingClassifier` on the **same
50-channel tensors** that `embed.py` fed to Mantis, with the same chronological
split, so the only thing that differs between the two representations is the
representation.

Nine aggregates per channel (`baseline_window_rf.AGGREGATE_NAMES`): mean, median,
std, min, max, p10, p90, and the mean and std of the absolute step-to-step
difference. 50 x 9 = 450 features, against 12,800 for the concatenated embedding.

**The same leakage check is applied to both representations.** eta-squared per
feature against driver, trip phase and awareness group, so the comparison is not
only "which scores higher" but "does either one encode drive progression rather
than identity". The embedding analysis found driver beating phase 3-4x; if the
aggregates behave the same way, the difference between the representations is
purely discriminative power rather than one of them being contaminated.

No PCA here, deliberately. Trees split on individual features and do not depend on
Euclidean distances, so they are untroubled by the dimensionality that degrades
nearest-centroid. 450 features against roughly 675 training windows is a regime
trees handle without reduction.

Run from the repo root in the `truckidme` env:
    /home/ap9107/anaconda3/envs/truckidme/bin/python \\
        -m experiments.exp03_arm_b_mantis.classical_baseline
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from sklearn.ensemble import (HistGradientBoostingClassifier,
                              RandomForestClassifier)

from src.config import DATA_INTERIM
from src.models.baseline_window_rf import aggregate_windows, top_k_accuracy
from src.models.embedding_separability import trip_phase
from src.models.splits import driver_group, eta_squared, split_by_driver

EXPERIMENT_DIR = Path(__file__).resolve().parent
REPORT_PATH = EXPERIMENT_DIR / "classical_baseline.md"

WINDOW_LENGTHS: tuple[float, ...] = (30.0, 51.2, 90.0, 120.0)
N_ESTIMATORS = 500
SEED = 42


def tensor_path(window_seconds: float) -> Path:
    """Where `build_tensors.py` saved one window length's tensor.

    Args:
        window_seconds: window length.

    Returns:
        Path to the Arm B window tensor.
    """
    return DATA_INTERIM / f"windows_armB_{window_seconds:g}s.npz"


def make_models() -> dict[str, object]:
    """The two classical families, seeds pinned.

    Returns:
        Model label to an unfitted estimator.
    """
    return {
        "random_forest": RandomForestClassifier(
            n_estimators=N_ESTIMATORS, random_state=SEED, n_jobs=-1),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            random_state=SEED),
    }


def pooled_accuracy(probabilities: np.ndarray, classes: np.ndarray,
                    drivers: np.ndarray) -> float:
    """Accuracy when all of a driver's test windows vote once.

    This is the deployment question: you identify a driver from a trip, not from a
    single two-minute window.

    Args:
        probabilities: (n_windows, n_classes) predicted probabilities.
        classes: class labels aligned with the probability columns.
        drivers: true driver per test window.

    Returns:
        Share of drivers whose summed probability peaks at their own label.
    """
    unique = np.unique(drivers)
    correct = sum(
        int(classes[int(np.argmax(probabilities[drivers == driver].sum(axis=0)))]
            == driver)
        for driver in unique)
    return correct / len(unique)


def label_separability(features: np.ndarray, drivers: np.ndarray,
                       phase: np.ndarray, train_index: np.ndarray) -> dict:
    """Eta-squared per feature against driver, trip phase and awareness group.

    The same check `analyse_embeddings.py` applies to the embeddings, so the two
    representations can be compared on contamination as well as on accuracy.

    Args:
        features: the aggregate matrix, full array.
        drivers: driver per window.
        phase: trip-phase bin per window.
        train_index: training positions.

    Returns:
        Mean and max eta-squared per label, and how many features exceed 0.10.
    """
    groups = np.array([driver_group(d) for d in drivers])
    out = {}
    for name, labels in (("driver", drivers), ("phase", phase), ("group", groups)):
        values = eta_squared(features[train_index], labels[train_index])
        out[f"eta_{name}_mean"] = float(np.nanmean(values))
        out[f"eta_{name}_max"] = float(np.nanmax(values))
        out[f"eta_{name}_over_10pct"] = int(np.nansum(values > 0.10))
    return out


def evaluate(window_seconds: float) -> list[dict]:
    """Score both models at one window length.

    Args:
        window_seconds: window length.

    Returns:
        One record per model, carrying metrics and separability figures.
    """
    bundle = np.load(tensor_path(window_seconds), allow_pickle=False)
    windows, drivers = bundle["X"], bundle["driver"]
    starts = bundle["start_time"]

    features = aggregate_windows(windows)
    train_index, test_index = split_by_driver(drivers, starts)
    phase = trip_phase(drivers, starts)
    separability = label_separability(features, drivers, phase, train_index)

    rows = []
    for label, model in make_models().items():
        model.fit(features[train_index], drivers[train_index])
        probabilities = model.predict_proba(features[test_index])
        row = {
            "window_seconds": window_seconds,
            "grid_hz": windows.shape[2] / window_seconds,
            "model": label,
            "channels": int(windows.shape[1]),
            "features": int(features.shape[1]),
            "windows": int(len(windows)),
            "n_train": int(len(train_index)),
            "n_test": int(len(test_index)),
            "top1": top_k_accuracy(probabilities, model.classes_,
                                   drivers[test_index], 1),
            "top2": top_k_accuracy(probabilities, model.classes_,
                                   drivers[test_index], 2),
            "top5": top_k_accuracy(probabilities, model.classes_,
                                   drivers[test_index], 5),
            "pooled": pooled_accuracy(probabilities, model.classes_,
                                      drivers[test_index]),
        }
        row.update(separability)
        rows.append(row)
    return rows


def build_report(rows: list[dict], chance: float) -> str:
    """Render the classical baseline.

    Args:
        rows: one record per (window, model).
        chance: random-guess accuracy.

    Returns:
        Markdown report.
    """
    first = rows[0]
    lines = [
        "# Arm B classical baseline — two models on the identical tensors",
        "",
        f"**{first['channels']} channels × 9 aggregates = {first['features']} "
        f"features**, {first['windows']} windows at the longest setting, "
        f"{len(set(r['window_seconds'] for r in rows))} window lengths, random "
        f"floor {chance:.2%}.",
        "",
        "Same tensors `embed.py` fed to Mantis, same chronological split per driver "
        "(70% train / 5% discarded gap / 25% test), seeds pinned. The only thing "
        "differing from the frozen-encoder result is the representation: 450 "
        "aggregate features against 12,800 embedding features.",
        "",
        "No PCA. Trees split on individual features rather than Euclidean "
        "distances, so the dimensionality that degrades nearest-centroid does not "
        "apply to them.",
        "",
        "## Accuracy",
        "",
        "`pooled` is one decision per driver from all of their test windows — the "
        "deployment question, since you identify someone from a trip rather than "
        "from a single window.",
        "",
        "| Window | Grid | Model | Top-1 | Top-2 | Top-5 | Pooled |",
        "|--:|--:|---|--:|--:|--:|--:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['window_seconds']:g}s | {row['grid_hz']:.2f} Hz "
            f"| {row['model']} | **{row['top1']:.1%}** | {row['top2']:.1%} "
            f"| {row['top5']:.1%} | {row['pooled']:.1%} |")

    lines += [
        "",
        "## The same leakage check applied to this representation",
        "",
        "η² per feature against three competing labels, on the training windows. "
        "`analyse_embeddings.py` applies the identical check to the embeddings, so "
        "the two representations are comparable on contamination as well as on "
        "accuracy. **Driver should exceed phase**; if phase wins, the features "
        "encode drive progression rather than identity.",
        "",
        "| Window | η² driver (mean / max) | η² phase (mean / max) | "
        "η² group (mean / max) | features > 0.10: driver / phase |",
        "|--:|--:|--:|--:|--:|",
    ]
    seen = set()
    for row in rows:
        if row["window_seconds"] in seen:
            continue
        seen.add(row["window_seconds"])
        lines.append(
            f"| {row['window_seconds']:g}s "
            f"| {row['eta_driver_mean']:.4f} / {row['eta_driver_max']:.3f} "
            f"| {row['eta_phase_mean']:.4f} / {row['eta_phase_max']:.3f} "
            f"| {row['eta_group_mean']:.4f} / {row['eta_group_max']:.3f} "
            f"| {row['eta_driver_over_10pct']} / {row['eta_phase_over_10pct']} |")
    lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    """Score both classical models at every window length."""
    missing = [w for w in WINDOW_LENGTHS if not tensor_path(w).exists()]
    if missing:
        raise FileNotFoundError(
            f"run build_tensors.py first; missing: "
            f"{', '.join(f'{w:g}s' for w in missing)}")

    rows = []
    for window_seconds in WINDOW_LENGTHS:
        for row in evaluate(window_seconds):
            rows.append(row)
            print(f"  {row['window_seconds']:>6g}s  {row['model']:<24} "
                  f"top1={row['top1']:.1%}  top5={row['top5']:.1%}  "
                  f"pooled={row['pooled']:.1%}")

    drivers = len(np.unique(np.load(tensor_path(WINDOW_LENGTHS[0]),
                                    allow_pickle=False)["driver"]))
    REPORT_PATH.write_text(build_report(rows, 1 / drivers))

    best = max(rows, key=lambda r: r["top1"])
    print(f"\nbest: {best['model']} @ {best['window_seconds']:g}s  "
          f"top1={best['top1']:.1%}  pooled={best['pooled']:.1%}")
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
