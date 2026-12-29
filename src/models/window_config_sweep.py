"""Find the window length and channel count that actually carry identity.

Both the frozen encoder (11.6%) and expert aggregates (12.1%) scored alike on
8 channels of 51 s windows, which says the limit is the *data setup*, not the
representation. This stage sweeps window length and channel set with a Random
Forest as a cheap probe, scoring on an inner validation split so the test
windows stay unseen.

It also reports **pooled** accuracy: one decision per driver, by summing class
probabilities over all of that driver's validation windows. That is the
deployment question — identify the driver from a stretch of driving, not from
one isolated window.

Run from the repo root in the `truckidme` env:
    python -m src.models.window_config_sweep
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier

from src.config import (AUDITED_CHANNEL_SPNS, BEHAVIOURAL_8_SPNS,
                        DATA_PROCESSED, OUT_REPORTS)
from src.features.build_windows import audited_channel_spns, build_dataset
from src.models.baseline_window_rf import aggregate_windows, top_k_accuracy
from src.models.splits import split_by_driver

import pandas as pd


REPORT_PATH = OUT_REPORTS / "window_config_sweep.md"
WINDOW_LENGTHS = (51.0, 120.0, 180.0)
N_ESTIMATORS = 300
SEED = 42


def pooled_accuracy(probabilities: np.ndarray, classes: np.ndarray,
                    truth: np.ndarray) -> float:
    """Accuracy when every window of a driver votes on one decision.

    Args:
        probabilities: (n_windows, n_classes) predicted probabilities.
        classes: class labels aligned with the columns.
        truth: true driver per window.

    Returns:
        Share of drivers identified correctly from their pooled windows.
    """
    correct = 0
    drivers = np.unique(truth)
    for driver in drivers:
        total = probabilities[truth == driver].sum(axis=0)
        correct += int(classes[total.argmax()] == driver)
    return correct / len(drivers)


def evaluate(channel_spns: tuple[int, ...], window_seconds: float) -> dict:
    """Build one configuration and score it on the inner validation split.

    Args:
        channel_spns: channels to include.
        window_seconds: window length.

    Returns:
        A row of results for the report.
    """
    tensor, drivers, starts, counts = build_dataset(channel_spns, window_seconds,
                                                    verbose=False)
    features = aggregate_windows(tensor)

    outer_train, _ = split_by_driver(drivers, starts)          # test never touched
    inner_train, inner_val = split_by_driver(drivers[outer_train], starts[outer_train])
    train_index, val_index = outer_train[inner_train], outer_train[inner_val]

    forest = RandomForestClassifier(n_estimators=N_ESTIMATORS, random_state=SEED,
                                    n_jobs=-1)
    forest.fit(features[train_index], drivers[train_index])
    probabilities = forest.predict_proba(features[val_index])
    truth = drivers[val_index]

    return {
        "n_channels": len(channel_spns),
        "window_s": window_seconds,
        "n_windows": len(tensor),
        "windows_per_driver": float(np.mean(list(counts.values()))),
        "n_features": features.shape[1],
        "val_top1": top_k_accuracy(probabilities, forest.classes_, truth, 1),
        "val_top5": top_k_accuracy(probabilities, forest.classes_, truth, 5),
        "val_pooled": pooled_accuracy(probabilities, forest.classes_, truth),
    }


def main() -> None:
    """Sweep window length x channel set and write the comparison."""
    # Named explicitly rather than via MVP_CHANNEL_SPNS: that symbol tracks the
    # *current* choice, so referencing it here once silently turned both arms of
    # the comparison into the same channel set (DECISIONS.md B6).
    header = pd.read_csv(sorted(DATA_PROCESSED.glob("G*_Subject*.csv"))[0],
                         nrows=0).columns.tolist()
    audited = audited_channel_spns(header)
    channel_sets = {
        f"{len(BEHAVIOURAL_8_SPNS)} behavioural": tuple(BEHAVIOURAL_8_SPNS),
        f"{len(audited)} audited": audited,
    }

    rows = []
    for set_name, spns in channel_sets.items():
        for window_seconds in WINDOW_LENGTHS:
            result = evaluate(spns, window_seconds)
            result["channels"] = set_name
            rows.append(result)
            print(f"  {set_name:>14} | {window_seconds:5.0f}s | "
                  f"win {result['n_windows']:>5} | feat {result['n_features']:>4} | "
                  f"top-1 {result['val_top1']:6.1%} | top-5 {result['val_top5']:6.1%} | "
                  f"pooled {result['val_pooled']:6.1%}")

    best = max(rows, key=lambda r: r["val_top1"])
    lines = [
        "# Window length x channel count sweep (Random Forest probe)",
        "",
        "Scored on an **inner validation split of the training windows**, so the "
        "reported test windows stay unseen. Nine aggregates per channel, 46-way, "
        "random floor 2.2%. `pooled` = one decision per driver from all of their "
        "validation windows (the deployment question).",
        "",
        "| Channels | Window | Windows | Features | Val top-1 | Val top-5 | Val pooled |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        mark = " ✅" if row is best else ""
        lines.append(
            f"| {row['channels']}{mark} | {row['window_s']:.0f}s | {row['n_windows']} | "
            f"{row['n_features']} | **{row['val_top1']:.1%}** | {row['val_top5']:.1%} | "
            f"{row['val_pooled']:.1%} |")
    lines += [
        "",
        "## Reading this",
        "",
        f"- best single-window configuration: **{best['channels']}, "
        f"{best['window_s']:.0f}s** at {best['val_top1']:.1%} top-1 "
        f"({best['val_top1'] / (1 / 46):.1f}x random)",
        f"- pooling a driver's windows lifts accuracy to **{best['val_pooled']:.1%}** "
        "in that configuration — the same model, asked the realistic question",
        "- windows per driver shrink as the window grows, so long windows trade "
        "sample count against information per sample",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print(f"\nbest: {best['channels']} @ {best['window_s']:.0f}s "
          f"({best['val_top1']:.1%} top-1, {best['val_pooled']:.1%} pooled)")
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
