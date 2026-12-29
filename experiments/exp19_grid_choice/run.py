"""exp19 — Stage 1: current input method (A) against the 10 Hz grid (B).

Rule and settings are fixed in README.md. Inner folds only.

Run from the repo root:
    python -u -m experiments.exp19_grid_choice.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp17_grid_10hz.build import (BIN_SECONDS, GRID_DIR,
                                               driver_files, grid_channels,
                                               read_native)
from experiments.exp18_gap_check.run import (BLOCK, MANTIS_STEPS, TOKEN,
                                             WINDOW_BINS)
from src.config import DATA_INTERIM, MIN_SAMPLES_PER_WINDOW
from src.features.build_windows import filename_to_driver_id, resample_window
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.time_folds import adopt, inner_scores

WINDOW_SECONDS = WINDOW_BINS * BIN_SECONDS
CACHE_DIR = DATA_INTERIM / "exp19"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def windows_a(path: Path, channels: tuple[int, ...],
              window_bins: int = WINDOW_BINS, steps: int = MANTIS_STEPS
              ) -> tuple[list[np.ndarray], list[int]]:
    """Option A: native samples of each window interpolated to 512 points.

    Args:
        path: processed CSV of one driver.
        channels: SPNs in grid order.
        window_bins: window length in 100 ms bins (exp20 varies it).
        steps: points per window (exp21 varies it).

    Returns:
        (windows of shape (channels, 512), window positions) for the windows
        every channel can fill.
    """
    native, start, end = read_native(path, channels)
    window_seconds = window_bins * BIN_SECONDS
    n_windows = int((end - start) // BIN_SECONDS) // window_bins
    windows, positions = [], []
    for k in range(n_windows):
        lo = start + k * window_seconds
        hi = lo + window_seconds
        stack = []
        for spn in channels:
            times, values = native[spn]
            inside = (times >= lo) & (times < hi)
            if inside.sum() < MIN_SAMPLES_PER_WINDOW:
                break
            stack.append(resample_window(times[inside], values[inside], lo,
                                         hi, steps))
        if len(stack) == len(channels):
            windows.append(np.stack(stack))
            positions.append(k)
    return windows, positions


def windows_b(driver: str, positions: list[int],
              window_bins: int = WINDOW_BINS, steps: int = MANTIS_STEPS
              ) -> list[np.ndarray]:
    """Option B: grid windows of 896 bins interpolated to 512 points.

    Args:
        driver: driver id.
        positions: window positions to build.
        window_bins: window length in 100 ms bins (exp27 varies it).
        steps: points per window (exp27 varies it).

    Returns:
        Windows of shape (channels, steps).
    """
    grid = np.load(GRID_DIR / f"{driver}.npz")["X"]
    old, new = np.linspace(0, 1, window_bins), np.linspace(0, 1, steps)
    return [np.stack([np.interp(new, old, grid[k * window_bins:(k + 1)
                                               * window_bins, c])
                      for c in range(grid.shape[1])]) for k in positions]


def build_inputs() -> dict[str, np.ndarray]:
    """Both options on the same windows.

    Returns:
        {"A", "B": (windows, channels, 512), "driver", "position"}.

    Raises:
        ValueError: if a window holds a non-finite value.
    """
    channels = grid_channels()
    out = {"A": [], "B": [], "driver": [], "position": []}
    for path in driver_files():
        driver = filename_to_driver_id(path.stem)
        a, positions = windows_a(path, channels)
        out["A"] += a
        out["B"] += windows_b(driver, positions)
        out["driver"] += [driver] * len(positions)
        out["position"] += positions
        print(f"{driver}: {len(positions)} windows", flush=True)
    result = {k: np.asarray(v, dtype=np.float32 if k in "AB" else None)
              for k, v in out.items()}
    for option in "AB":
        if not np.isfinite(result[option]).all():
            raise ValueError(f"option {option}: non-finite value")
    return result


def embeddings() -> dict[str, np.ndarray]:
    """Frozen Mantis embeddings of both options, cached.

    Returns:
        {"A", "B": embeddings, "driver", "position"}.
    """
    path = CACHE_DIR / "embeddings.npz"
    if not path.exists():
        inputs = build_inputs()
        model = load_encoder(pick_device(), token=TOKEN, layer=BLOCK)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, A=embed(model, inputs["A"]), B=embed(model, inputs["B"]),
                 driver=inputs["driver"], position=inputs["position"])
    saved = np.load(path)
    return {k: saved[k] for k in ("A", "B", "driver", "position")}


def accuracy_scorer(features: np.ndarray, drivers: np.ndarray):
    """Closed-set accuracy for given training and test rows.

    Args:
        features: one row per window.
        drivers: driver id per window.

    Returns:
        Function (train rows, test rows) -> top-1 accuracy.
    """
    def score(train: np.ndarray, test: np.ndarray) -> float:
        predicted = lda_predictions(features, drivers, train, test,
                                    svd_solver="full")
        return float((predicted == drivers[test]).mean())
    return score


def write_report(scores: dict[str, np.ndarray], adopted: bool,
                 n_windows: int) -> None:
    """Write results.md.

    Args:
        scores: option -> inner-fold accuracies.
        adopted: outcome of the rule.
        n_windows: windows used.
    """
    gain = scores["B"] - scores["A"]
    lines = ["# exp19 — Stage 1 results", "",
             f"{n_windows} windows of 89.6 s, the same for both options; 46 "
             "drivers, 49 channels; frozen Mantis block 1; inner folds only.",
             "", "| Option | Inner accuracy, mean (range over 12 folds) |",
             "|---|--:|"]
    for option, label in (("A", "A — current (native → 512)"),
                          ("B", "B — 10 Hz grid → 512")):
        s = scores[option]
        lines.append(f"| {label} | {s.mean():.1%} ({s.min():.1%} to "
                     f"{s.max():.1%}) |")
    lines += ["", f"B − A: **{100 * gain.mean():+.1f} points**, B higher in "
              f"**{(gain > 0).sum()} of 12** folds.", "",
              "Per fold (B − A, points): " + ", ".join(
                  f"{100 * g:+.1f}" for g in gain), "",
              f"**Rule:** {'🟢 B adopted' if adopted else '🟡 A stays'} "
              "(needs ≥ 2 points and ≥ 8 of 12 folds)."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score both options on the inner folds and apply the rule."""
    data = embeddings()
    scores = {option: inner_scores(accuracy_scorer(data[option],
                                                   data["driver"]),
                                   data["driver"], data["position"])
              for option in "AB"}
    adopted = adopt(scores["B"], scores["A"])
    RESULTS_JSON.write_text(json.dumps(
        {"scores": {k: v.tolist() for k, v in scores.items()},
         "adopted": adopted}, indent=2))
    write_report(scores, adopted, len(data["driver"]))


if __name__ == "__main__":
    main()
