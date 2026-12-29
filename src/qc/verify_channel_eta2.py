"""Leakage gate at the window level: eta-squared per CAN channel.

The project's rule is that a signal separating drivers almost perfectly is a
*suspect*, and physics decides whether that separation can be behavioural. The
earlier audit ran on sector aggregates; this re-runs it on exactly the windows
the models consume, so nothing slips in through the new window length or the
wider channel set.

Run from the repo root in the `truckidme` env:
    python -m src.qc.verify_channel_eta2
"""

import numpy as np

from src.config import DATA_INTERIM, OUT_REPORTS, WINDOW_SECONDS
from src.models.splits import eta_squared, split_by_driver

WINDOWS_PATH = DATA_INTERIM / f"windows_{WINDOW_SECONDS}s.npz"
REPORT_PATH = OUT_REPORTS / "channel_eta2_audit.md"

SUSPECT = 0.90      # a channel above this separates drivers almost perfectly
WATCH = 0.50        # worth naming in the report


def channel_statistics(windows: np.ndarray) -> dict[str, np.ndarray]:
    """Per-window summaries of each channel, as the aggregates see them.

    Args:
        windows: (n_windows, n_channels, n_steps).

    Returns:
        {'mean': ..., 'std': ..., 'jerk': ...} each (n_windows, n_channels).
    """
    return {
        "mean": windows.mean(axis=2),
        "std": windows.std(axis=2),
        "jerk": np.abs(np.diff(windows, axis=2)).mean(axis=2),
    }


def main() -> None:
    """Compute per-channel eta-squared against driver and trip phase."""
    bundle = np.load(WINDOWS_PATH, allow_pickle=False)
    windows, drivers, starts = bundle["X"], bundle["driver"], bundle["start_time"]
    channels = [str(c) for c in bundle["channels"]]

    train_index, _ = split_by_driver(drivers, starts)     # audit on training data only
    statistics = channel_statistics(windows[train_index])
    labels = drivers[train_index]

    scores = {name: eta_squared(values, labels) for name, values in statistics.items()}
    worst = np.max(np.stack(list(scores.values())), axis=0)

    suspects = [(channels[i], worst[i]) for i in np.argsort(-worst)
                if worst[i] >= SUSPECT]
    watch = [(channels[i], worst[i]) for i in np.argsort(-worst)
             if WATCH <= worst[i] < SUSPECT]

    lines = [
        f"# Channel leakage audit — eta-squared per CAN channel ({WINDOW_SECONDS}s windows)",
        "",
        f"Computed on the {len(train_index)} training windows only, across "
        f"{len(channels)} audited channels. For each channel the window mean, "
        "standard deviation and mean absolute first difference are tested against "
        "driver identity; the table reports the worst (highest) of the three. "
        f"eta-squared >= {SUSPECT} means a channel separates drivers almost "
        "perfectly, which demands a physical explanation.",
        "",
        "## Violations" if suspects else "## Violations — none",
        "",
    ]
    if suspects:
        lines += ["| Flag | SPN | worst eta^2 |", "|---|---|---:|"]
        lines += [f"| 🔴 | {spn} | {value:.3f} |" for spn, value in suspects]
        lines += ["", "Each of these needs a physics verdict before it stays in the "
                      "channel set: can a driver's actions plausibly produce that "
                      "separation, or is it vehicle/session state?"]
    else:
        lines += [f"No channel reaches eta-squared {SUSPECT}. The highest is "
                  f"**{channels[int(np.argmax(worst))]}** at **{worst.max():.3f}**."]
    lines += ["", "## Channels worth watching (0.50 – 0.90)", ""]
    if watch:
        lines += ["| Flag | SPN | worst eta^2 |", "|---|---|---:|"]
        lines += [f"| 🟡 | {spn} | {value:.3f} |" for spn, value in watch]
    else:
        lines += ["None."]

    order = np.argsort(-worst)
    lines += [
        "",
        "## All channels, most separating first",
        "",
        "| SPN | eta^2 (mean) | eta^2 (std) | eta^2 (jerk) | worst |",
        "|---|---:|---:|---:|---:|",
    ]
    lines += [f"| {channels[i]} | {scores['mean'][i]:.3f} | {scores['std'][i]:.3f} | "
              f"{scores['jerk'][i]:.3f} | **{worst[i]:.3f}** |" for i in order]
    lines += [
        "",
        "## Reading this",
        "",
        "High eta-squared is not by itself proof of leakage: with one drive per "
        "driver, a genuinely behavioural channel and a session artifact both "
        "separate drivers. The gate is for channels separating them *so* well "
        "that behaviour is an implausible explanation. See `DECISIONS.md` C1.",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print(f"channels audited: {len(channels)} | max eta^2 {worst.max():.3f} "
          f"({channels[int(np.argmax(worst))]}) | suspects >= {SUSPECT}: {len(suspects)}")
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
