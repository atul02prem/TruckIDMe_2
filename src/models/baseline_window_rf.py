"""RQ2 — expert features vs a generic temporal prior, on identical data.

Computes the nine aggregates per channel that the earlier Random Forest work
used (mean, median, std, min, max, p10, p90, and the mean/std of the absolute
first difference — the "jerkiness" pair that dominated feature importance), then
classifies with a Random Forest under exactly the split used for the embeddings.

Because both sides see the same windows, the same channels and the same split,
the comparison isolates the representation rather than the protocol.

Run from the repo root in the `truckidme` env:
    python -m src.models.baseline_window_rf
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from src.config import DATA_INTERIM, OUT_REPORTS, WINDOW_SECONDS
from src.models.splits import driver_group, split_by_driver

WINDOWS_PATH = DATA_INTERIM / f"windows_{WINDOW_SECONDS}s.npz"
FEATURES_PATH = DATA_INTERIM / f"window_aggregates_{WINDOW_SECONDS}s.npz"
REPORT_PATH = OUT_REPORTS / "baseline_window_rf.md"

AGGREGATE_NAMES = ("mean", "median", "std", "min", "max", "p10", "p90", "dmean", "dstd")
N_ESTIMATORS = 500
SEED = 42


def aggregate_windows(windows: np.ndarray) -> np.ndarray:
    """Nine aggregates per channel per window.

    Args:
        windows: (n_windows, n_channels, n_steps) float array.

    Returns:
        (n_windows, n_channels * 9) feature matrix, channel-major.
    """
    difference = np.abs(np.diff(windows, axis=2))
    parts = [
        windows.mean(axis=2), np.median(windows, axis=2), windows.std(axis=2),
        windows.min(axis=2), windows.max(axis=2),
        np.percentile(windows, 10, axis=2), np.percentile(windows, 90, axis=2),
        difference.mean(axis=2), difference.std(axis=2),
    ]
    return np.concatenate(parts, axis=1).astype(np.float32)


def feature_names(channels: np.ndarray) -> list[str]:
    """Column names matching aggregate_windows output order.

    Args:
        channels: channel labels (SPN strings).

    Returns:
        One name per feature column.
    """
    return [f"{name}_SPN{channel}" for name in AGGREGATE_NAMES for channel in channels]


def top_k_accuracy(probabilities: np.ndarray, classes: np.ndarray,
                   truth: np.ndarray, k: int) -> float:
    """Share of samples whose true label is within the k most probable classes.

    Args:
        probabilities: (n_samples, n_classes) predicted probabilities.
        classes: class labels aligned with the probability columns.
        truth: true label per sample.
        k: how many top predictions to allow.

    Returns:
        Top-k accuracy.
    """
    ranked = classes[np.argsort(-probabilities, axis=1)[:, :k]]
    return float(np.mean([t in row for t, row in zip(truth, ranked)]))


def main() -> None:
    """Train the aggregate-feature Random Forest and report against the floor."""
    bundle = np.load(WINDOWS_PATH, allow_pickle=False)
    windows, drivers, starts = bundle["X"], bundle["driver"], bundle["start_time"]
    channels = bundle["channels"]

    features = aggregate_windows(windows)
    np.savez_compressed(FEATURES_PATH, F=features, driver=drivers, start_time=starts,
                        feature_names=np.asarray(feature_names(channels)))
    print(f"features {features.shape} from windows {windows.shape}")

    train_index, test_index = split_by_driver(drivers, starts)
    forest = RandomForestClassifier(n_estimators=N_ESTIMATORS, random_state=SEED,
                                    n_jobs=-1)
    forest.fit(features[train_index], drivers[train_index])
    probabilities = forest.predict_proba(features[test_index])
    truth = drivers[test_index]

    scores = {k: top_k_accuracy(probabilities, forest.classes_, truth, k)
              for k in (1, 2, 5)}
    floor = 1.0 / len(np.unique(drivers))

    # pooled: one decision per driver from all of their test windows — the
    # question a fleet actually asks, and comparable to the fine-tuning arms
    pooled_correct = 0
    for driver in np.unique(truth):
        total = probabilities[truth == driver].sum(axis=0)
        pooled_correct += int(forest.classes_[total.argmax()] == driver)
    pooled = pooled_correct / len(np.unique(truth))

    predicted = forest.classes_[probabilities.argmax(axis=1)]
    per_group = {}
    for group in sorted({driver_group(d) for d in truth}):
        mask = np.array([driver_group(d) == group for d in truth])
        per_group[group] = float((predicted[mask] == truth[mask]).mean())

    importances = sorted(zip(feature_names(channels), forest.feature_importances_),
                         key=lambda pair: pair[1], reverse=True)[:10]

    lines = [
        f"# RQ2 — expert aggregates + Random Forest ({WINDOW_SECONDS}s windows)",
        "",
        f"Nine aggregates x {len(channels)} channels = {features.shape[1]} features, "
        "on the identical windows and the identical per-driver chronological split "
        "used for the frozen-embedding result, so only the representation differs.",
        "",
        "## Headline",
        "",
        "| Representation | Top-1 | Top-2 | Top-5 | Pooled | vs random |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Expert aggregates + RF | **{scores[1]:.1%}** | {scores[2]:.1%} | "
        f"{scores[5]:.1%} | **{pooled:.1%}** | {scores[1] / floor:.1f}x |",
        "",
        f"- random floor: {floor:.1%} (46 drivers)",
        f"- train windows: {len(train_index)} · test windows: {len(test_index)}",
        f"- forest: {N_ESTIMATORS} trees, seed {SEED}",
        "",
        "## Accuracy by awareness group",
        "",
        "| Group | Top-1 |",
        "|---|---:|",
    ]
    lines += [f"| {group} | {value:.1%} |" for group, value in per_group.items()]
    lines += [
        "",
        "## Top-10 features by importance",
        "",
        "| Feature | Importance |",
        "|---|---:|",
    ]
    lines += [f"| `{name}` | {value:.4f} |" for name, value in importances]
    REPORT_PATH.write_text("\n".join(lines) + "\n")

    print(f"top-1 {scores[1]:.1%} | top-2 {scores[2]:.1%} | top-5 {scores[5]:.1%} | "
          f"pooled {pooled:.1%} (floor {floor:.1%})")
    print("per group:", {g: f"{v:.1%}" for g, v in per_group.items()})
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
