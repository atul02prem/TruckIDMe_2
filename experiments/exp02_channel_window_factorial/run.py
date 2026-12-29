"""Factorial sweep: channel set x window length x model, built from processed_data.

Answers two questions in one run, and shows whether they interact:

1. **What did the 49-SPN exclusion decision cost?** Arm A is the 62-channel audited
   set that produced every published number here; arm B removes the 9 signals
   `signal_exclusion_decisions.md` adds. A -> B is the SOP's before/after.

2. **Which window length?** 512 resample points are fixed, so window length *is*
   the grid rate: 30 s gives 17.07 Hz, 120 s gives 4.27 Hz. Shorter windows trade
   context for temporal detail, and the 50 Hz behavioural channels (pedal, torque)
   lose 92% of their samples at 120 s.

Arm C is the conservative floor: only signals a human physically actuates. Its
number is the one no reviewer can attack as a trip artifact.

**One tensor build per window length.** Windows are built once with arm A's 62
channels and the smaller arms take column subsets, so every arm is scored on
*identical windows* and the only variable is which channels the model sees.

The cost of that choice, recorded because it matters: `build_driver_windows` drops
a window if ANY requested channel has under MIN_SAMPLES_PER_WINDOW samples. Built
standalone, arm C would survive more windows than arm A, because it asks 11
channels to be present rather than 62. Subsetting holds the windows fixed, which
is what isolates the channel variable, but it means arm C is scored on arm A's
window set rather than the larger one it could use in deployment. The standalone
count is reported alongside as a diagnostic.

Run from the repo root in the `truckidme` env:
    python -m experiments.exp02_channel_window_factorial.run
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import (HistGradientBoostingClassifier,
                              RandomForestClassifier)

from src.config import (AUDITED_CHANNEL_SPNS, DATA_PROCESSED, EXCLUDE_DRIVERS,
                        MIN_SAMPLES_PER_WINDOW, RESIZE_STEPS)
from src.features.build_windows import (build_driver_windows,
                                        filename_to_driver_id,
                                        resolve_channels)
from src.models.baseline_window_rf import (AGGREGATE_NAMES, aggregate_windows,
                                           feature_names, top_k_accuracy)
from src.models.splits import split_by_driver
from src.qc.dataqc import null_report

EXPERIMENT_DIR = Path(__file__).resolve().parent
RESULTS_PATH = EXPERIMENT_DIR / "results.md"
QC_DIR = EXPERIMENT_DIR / "qc"

SEED = 42
N_ESTIMATORS = 500

WINDOW_LENGTHS: tuple[float, ...] = (30.0, 40.0, 51.2, 120.0)

# The 9 signals signal_exclusion_decisions.md adds to EXCLUDE_SPNS. Named here
# rather than imported, so this experiment keeps scoring arm A after config.py is
# updated -- the control must stay reproducible once the decision is applied.
NEWLY_EXCLUDED: tuple[int, ...] = (515, 2978, 3229, 3230, 3231, 3232, 3239, 4154, 5015)

# Signals a human physically actuates. Everything else on the bus is a consequence
# of driving (engine speed, fuel rate, load) or of the vehicle's state.
DRIVER_ACTUATED: tuple[int, ...] = (
    91,     # Accelerator Pedal Position 1
    117,    # Brake Primary Pressure
    118,    # Brake Secondary Pressure
    512,    # Driver's Demand Engine - Percent Torque
    523,    # Transmission Current Gear
    524,    # Transmission Selected Gear
    574,    # Transmission Shift In Process
    1087,   # Service Brake Circuit 1 Air Pressure
    1088,   # Service Brake Circuit 2 Air Pressure
    2945,   # Active Shift Console Indicator
    7319,   # Cruise Control Speed
)


def channel_sets() -> dict[str, tuple[int, ...]]:
    """The three arms, as SPN tuples nested A superset B superset C.

    Returns:
        Arm label to its SPNs, sorted.

    Raises:
        ValueError: if an arm is not a subset of the audited set, which would
            mean it cannot be scored by subsetting arm A's tensor.
    """
    audited = tuple(sorted(AUDITED_CHANNEL_SPNS))
    arms = {
        "A_audited": audited,
        "B_decision": tuple(s for s in audited if s not in NEWLY_EXCLUDED),
        "C_actuated": tuple(sorted(DRIVER_ACTUATED)),
    }
    for label, spns in arms.items():
        stray = sorted(set(spns) - set(audited))
        if stray:
            raise ValueError(f"{label}: SPNs absent from the audited set: {stray}")
    return arms


def driver_files() -> list[Path]:
    """Processed CSVs for the usable drivers.

    Returns:
        Sorted paths, one per driver not in EXCLUDE_DRIVERS.
    """
    files = sorted(DATA_PROCESSED.glob("G*_Subject*.csv"))
    return [f for f in files if filename_to_driver_id(f.stem) not in EXCLUDE_DRIVERS]


def build_tensor(files: list[Path], channel_spns: tuple[int, ...],
                 window_seconds: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build the window tensor for every driver at one window length.

    Args:
        files: processed CSVs, one per driver.
        channel_spns: channels to stack, in this order.
        window_seconds: window length; with RESIZE_STEPS fixed this sets the grid rate.

    Returns:
        (windows, drivers, starts) with windows shaped
        (n_windows, len(channel_spns), RESIZE_STEPS).
    """
    blocks, labels, starts = [], [], []
    for path in files:
        tensor, start_times = build_driver_windows(path, channel_spns, window_seconds)
        if not len(tensor):
            continue
        blocks.append(tensor)
        labels.append(np.full(len(tensor), filename_to_driver_id(path.stem)))
        starts.append(start_times)
    if not blocks:
        empty = np.empty((0, len(channel_spns), RESIZE_STEPS), np.float32)
        return empty, np.empty(0, dtype=object), np.empty(0)
    return (np.concatenate(blocks), np.concatenate(labels), np.concatenate(starts))


def per_channel_counts(path: Path, channel_spns: tuple[int, ...],
                       window_seconds: float) -> np.ndarray:
    """Samples each channel contributes to each window, from timestamps alone.

    Reads only the time columns, so every arm's viable-window count comes from
    one pass instead of rebuilding a tensor per arm. Mirrors the windowing in
    `build_driver_windows`: windows are anchored at the driver's canloggerTime
    minimum and the trailing partial window is dropped.

    Args:
        path: processed CSV for one driver.
        channel_spns: channels to count, in this order.
        window_seconds: window length.

    Returns:
        (n_windows, len(channel_spns)) integer sample counts.
    """
    header = pd.read_csv(path, nrows=0).columns.tolist()
    channels = resolve_channels(header, channel_spns)
    time_cols = [channels[spn][1] for spn in channel_spns]
    frame = pd.read_csv(path, usecols=sorted({"canloggerTime", *time_cols}))

    clock = frame["canloggerTime"].dropna()
    t0, t1 = float(clock.min()), float(clock.max())
    n_windows = int((t1 - t0) // window_seconds)
    if n_windows < 1:
        return np.zeros((0, len(channel_spns)), dtype=int)

    counts = np.zeros((n_windows, len(channel_spns)), dtype=int)
    for index, col in enumerate(time_cols):
        times = frame[col].dropna().to_numpy(dtype=float)
        slot = ((times - t0) // window_seconds).astype(np.int64)
        inside = (slot >= 0) & (slot < n_windows)
        counts[:, index] = np.bincount(slot[inside], minlength=n_windows)
    return counts


def viable_windows(counts: list[np.ndarray], columns: list[int]) -> int:
    """Windows in which every channel of one arm meets the sample minimum.

    Args:
        counts: per-driver (n_windows, n_superset_channels) count arrays.
        columns: this arm's column positions within the superset.

    Returns:
        Total viable window count across drivers.
    """
    return int(sum(
        int((block[:, columns].min(axis=1) >= MIN_SAMPLES_PER_WINDOW).sum())
        for block in counts if len(block)))


def binding_channel(counts: list[np.ndarray], superset: tuple[int, ...]) -> tuple[int, int]:
    """The channel that disqualifies the most windows on its own.

    Args:
        counts: per-driver count arrays over the superset.
        superset: the superset's SPNs, aligned with the count columns.

    Returns:
        (spn, windows_it_disqualifies).
    """
    stacked = np.concatenate([b for b in counts if len(b)])
    short = (stacked < MIN_SAMPLES_PER_WINDOW).sum(axis=0)
    worst = int(np.argmax(short))
    return superset[worst], int(short[worst])


def make_models() -> dict[str, object]:
    """The two model families the dimensionality-change SOP requires.

    Returns:
        Model label to an unfitted estimator, seeds pinned.
    """
    return {
        "random_forest": RandomForestClassifier(
            n_estimators=N_ESTIMATORS, random_state=SEED, n_jobs=-1),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            random_state=SEED),
    }


def pooled_accuracy(probabilities: np.ndarray, classes: np.ndarray,
                    drivers: np.ndarray) -> float:
    """Accuracy when all of a driver's test windows vote once, the deployment question.

    Args:
        probabilities: (n_windows, n_classes) predicted probabilities.
        classes: class labels aligned with the probability columns.
        drivers: true driver per test window.

    Returns:
        Share of drivers whose summed probability peaks at their own label.
    """
    correct = 0
    unique = np.unique(drivers)
    for driver in unique:
        total = probabilities[drivers == driver].sum(axis=0)
        correct += int(classes[int(np.argmax(total))] == driver)
    return correct / len(unique)


def score_cell(features: np.ndarray, drivers: np.ndarray, starts: np.ndarray,
               label: str, model) -> dict:
    """Fit one model on one arm and score it.

    Args:
        features: (n_windows, n_features) aggregate matrix.
        drivers: driver per window.
        starts: window start time per window.
        label: model label, recorded in the result.
        model: unfitted estimator.

    Returns:
        Metrics plus the shapes they were computed on.
    """
    train, test = split_by_driver(drivers, starts)
    model.fit(features[train], drivers[train])
    probabilities = model.predict_proba(features[test])
    return {
        "model": label,
        "n_train": int(len(train)),
        "n_test": int(len(test)),
        "top1": top_k_accuracy(probabilities, model.classes_, drivers[test], 1),
        "top5": top_k_accuracy(probabilities, model.classes_, drivers[test], 5),
        "pooled": pooled_accuracy(probabilities, model.classes_, drivers[test]),
    }


def run_window(files: list[Path], arms: dict[str, tuple[int, ...]],
               window_seconds: float, qc_done: set[str]) -> list[dict]:
    """Score every arm and model at one window length, from one tensor build.

    Args:
        files: processed CSVs, one per driver.
        arms: arm label to SPNs, all subsets of arms['A_audited'].
        window_seconds: window length.
        qc_done: stage labels already null-reported, mutated in place.

    Returns:
        One result dict per (arm, model) cell.
    """
    superset = arms["A_audited"]
    started = time.time()
    windows, drivers, starts = build_tensor(files, superset, window_seconds)
    print(f"  tensor {windows.shape} in {time.time() - started:.0f}s "
          f"({len(np.unique(drivers))} drivers)")
    if not len(windows):
        return []

    counts = [per_channel_counts(path, superset, window_seconds) for path in files]
    binding_spn, binding_n = binding_channel(counts, superset)
    print(f"  binding channel: SPN {binding_spn} disqualifies {binding_n} windows")

    position = {spn: index for index, spn in enumerate(superset)}
    rows = []
    for arm, spns in arms.items():
        columns = [position[spn] for spn in spns]
        features = aggregate_windows(windows[:, columns, :])

        stage = f"features_{arm}_{window_seconds:g}s"
        if arm not in qc_done:          # one null report per arm, at its first window
            null_report(
                pd.DataFrame(features,
                             columns=feature_names(np.asarray([str(s) for s in spns]))),
                stage=stage, out_dir=QC_DIR)
            qc_done.add(arm)

        standalone = viable_windows(counts, columns)
        for label, model in make_models().items():
            result = score_cell(features, drivers, starts, label, model)
            result.update({
                "window_seconds": window_seconds,
                "grid_hz": RESIZE_STEPS / window_seconds,
                "arm": arm,
                "n_channels": len(spns),
                "n_features": features.shape[1],
                "n_windows": int(len(windows)),
                "standalone_windows": standalone,
                "binding_spn": binding_spn,
            })
            rows.append(result)
            print(f"    {arm:<12} {label:<24} top1={result['top1']:.3f} "
                  f"pooled={result['pooled']:.3f}")
    return rows


def flag(top1: float, control: float) -> str:
    """Severity marker for an arm's top-1 against the control cell.

    Args:
        top1: this cell's top-1 accuracy.
        control: the control cell's top-1 at the same window.

    Returns:
        '🔴' if it loses more than 10 points, '🟡' more than 3, else '🟢'.
    """
    drop = control - top1
    if drop > 0.10:
        return "🔴"
    if drop > 0.03:
        return "🟡"
    return "🟢"


def build_report(table: pd.DataFrame, chance: float) -> str:
    """Render the factorial as markdown.

    Args:
        table: one row per (window, arm, model) cell.
        chance: random-guess accuracy, 1 / n_drivers.

    Returns:
        The report as markdown.
    """
    lines = [
        "# Channel set x window length x model — factorial",
        "",
        f"46-way driver identification, random floor **{chance:.1%}**. Built from "
        "`data/processed_data/` by this experiment, not from pipeline state.",
        "",
        "512 resample points are fixed, so **window length sets the grid rate**. "
        "Every arm at a given window is scored on *identical windows* — only the "
        "channels the model sees differ.",
        "",
        "| Arm | Channels | What it is |",
        "|---|--:|---|",
        f"| A_audited | {int(table[table.arm == 'A_audited'].n_channels.iloc[0])} | "
        "the set behind every published number here — the control |",
        f"| B_decision | {int(table[table.arm == 'B_decision'].n_channels.iloc[0])} | "
        "arm A minus the 9 exclusions this project added |",
        f"| C_actuated | {int(table[table.arm == 'C_actuated'].n_channels.iloc[0])} | "
        "only signals a human physically actuates — the defensible floor |",
        "",
        "## All cells",
        "",
        "| Flag | Window | Grid | Arm | Model | Features | Top-1 | Top-5 | Pooled |",
        "|---|--:|--:|---|---|--:|--:|--:|--:|",
    ]
    for window in sorted(table.window_seconds.unique()):
        block = table[table.window_seconds == window]
        for model in sorted(block.model.unique()):
            cells = block[block.model == model]
            control = cells[cells.arm == "A_audited"].top1.max()
            for row in cells.sort_values("arm").itertuples(index=False):
                lines.append(
                    f"| {flag(row.top1, control)} | {row.window_seconds:g}s | "
                    f"{row.grid_hz:.2f} Hz | {row.arm} | {row.model} | "
                    f"{row.n_features} | **{row.top1:.1%}** | {row.top5:.1%} | "
                    f"{row.pooled:.1%} |")
    lines += [
        "",
        "## Window-count diagnostic",
        "",
        "A window is dropped if any requested channel has fewer than "
        f"{MIN_SAMPLES_PER_WINDOW} samples in it, so a smaller arm would survive "
        "more windows built on its own. Scored here on arm A's windows to hold "
        "that constant; the standalone count is what the arm would have in "
        "deployment.",
        "",
        "| Window | Arm | Scored on | Standalone | Ratio |",
        "|--:|---|--:|--:|--:|",
    ]
    seen = set()
    for row in table.sort_values(["window_seconds", "arm"]).itertuples(index=False):
        key = (row.window_seconds, row.arm)
        if key in seen:
            continue
        seen.add(key)
        ratio = row.standalone_windows / row.n_windows if row.n_windows else float("nan")
        lines.append(f"| {row.window_seconds:g}s | {row.arm} | {row.n_windows} | "
                     f"{row.standalone_windows} | {ratio:.2f}x |")
    return "\n".join(lines) + "\n"


def main() -> None:
    """Run the factorial and write results.md."""
    QC_DIR.mkdir(parents=True, exist_ok=True)
    files = driver_files()
    arms = channel_sets()
    print(f"drivers: {len(files)} | arms: "
          + ", ".join(f"{k}={len(v)}ch" for k, v in arms.items()))

    rows, qc_done = [], set()
    for window_seconds in WINDOW_LENGTHS:
        print(f"\nwindow {window_seconds:g}s "
              f"({RESIZE_STEPS / window_seconds:.2f} Hz grid)")
        rows.extend(run_window(files, arms, window_seconds, qc_done))

    table = pd.DataFrame(rows)
    table.to_csv(EXPERIMENT_DIR / "cells.csv", index=False)
    RESULTS_PATH.write_text(build_report(table, 1 / len(files)))

    best = table.loc[table.top1.idxmax()]
    print(f"\nbest cell: {best.arm} @ {best.window_seconds:g}s "
          f"({best.model}) top1={best.top1:.1%} pooled={best.pooled:.1%}")
    print(f"results -> {RESULTS_PATH}")


if __name__ == "__main__":
    main()
