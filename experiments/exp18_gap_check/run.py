"""exp18 — does accuracy keep falling as the train/test gap grows?

Rules and settings are fixed in README.md. Reads training quarters only.

Run from the repo root:
    python -u -m experiments.exp18_gap_check.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp17_grid_10hz.build import GRID_DIR
from src.config import DATA_INTERIM
from src.models.embed_mantis import embed, load_encoder, pick_device

WINDOW_BINS = 896                    # 89.6 s at 10 Hz
MANTIS_STEPS = 512
BLOCK = 0                            # 0-based: block 1 of 6
TOKEN = "mean_token"
OUTER_FOLDS = 4
OUTER_GAP = 1
INNER_FOLDS = 3
GAPS = (0, 1, 2, 3)
REMOVED_PER_SIDE = max(GAPS)
MARGIN = 0.02
FOLDS_NEEDED = 8
CACHE = DATA_INTERIM / "exp18" / "embeddings.npz"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def grid_windows(window_bins: int, steps: int) -> dict[str, np.ndarray]:
    """Cut every driver's grid into complete windows and resample them.

    Args:
        window_bins: grid bins per window.
        steps: length each window is resampled to.

    Returns:
        {"X": (windows, channels, steps), "driver", "position"} where position
        is the window's index within its drive.

    Raises:
        ValueError: if a window holds a non-finite value.
    """
    windows, drivers, positions = [], [], []
    old = np.linspace(0, 1, window_bins)
    new = np.linspace(0, 1, steps)
    for path in sorted(GRID_DIR.glob("*.npz")):
        grid = np.load(path)["X"]
        for k in range(len(grid) // window_bins):
            block = grid[k * window_bins:(k + 1) * window_bins]
            windows.append(np.stack([np.interp(new, old, block[:, c])
                                     for c in range(block.shape[1])]))
            drivers.append(path.stem)
            positions.append(k)
    X = np.stack(windows).astype(np.float32)
    if not np.isfinite(X).all():
        raise ValueError("non-finite value in a window")
    return {"X": X, "driver": np.array(drivers), "position": np.array(positions)}


def embeddings() -> dict[str, np.ndarray]:
    """Frozen Mantis embeddings of the reference windows, cached.

    Returns:
        {"E", "driver", "position"}.
    """
    if not CACHE.exists():
        windows = grid_windows(WINDOW_BINS, MANTIS_STEPS)
        model = load_encoder(pick_device(), token=TOKEN, layer=BLOCK)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        np.savez(CACHE, E=embed(model, windows["X"]),
                 driver=windows["driver"], position=windows["position"])
    saved = np.load(CACHE)
    return {k: saved[k] for k in ("E", "driver", "position")}


def blocks(n: int, k: int) -> list[np.ndarray]:
    """Cut positions 0..n-1 into k contiguous, nearly equal blocks.

    Args:
        n: number of positions.
        k: number of blocks.

    Returns:
        Positions of each block.
    """
    edges = np.linspace(0, n, k + 1).round().astype(int)
    return [np.arange(edges[i], edges[i + 1]) for i in range(k)]


def inner_split(positions: np.ndarray, outer: int, inner: int,
                gap: int) -> tuple[np.ndarray, np.ndarray]:
    """Inner training and test windows of one driver, for one fold and gap.

    Args:
        positions: window positions of the driver, 0..n-1.
        outer: outer test quarter, never returned.
        inner: inner test block.
        gap: windows removed next to the inner test block on each side.

    Returns:
        (training positions, inner test positions).
    """
    n = len(positions)
    quarter = blocks(n, OUTER_FOLDS)[outer]
    held = np.arange(quarter[0] - OUTER_GAP, quarter[-1] + OUTER_GAP + 1)
    usable = np.setdiff1d(np.arange(n), held)
    test = usable[blocks(len(usable), INNER_FOLDS)[inner]]
    rest = np.setdiff1d(usable, test)
    distance = np.min(np.abs(rest[:, None] - test[None, :]), axis=1)
    near = rest[distance <= gap]
    # Equal training size: each side loses REMOVED_PER_SIDE windows in total,
    # the near ones first and the rest from its far end.
    train = []
    for side, far_end_first in ((rest[rest < test[0]], True),
                                (rest[rest > test[-1]], False)):
        kept = np.setdiff1d(side, near)
        extra = max(0, REMOVED_PER_SIDE - (len(side) - len(kept)))
        ordered = kept if far_end_first else kept[::-1]
        train.append(np.setdiff1d(kept, ordered[:extra]))
    return np.concatenate(train), test


def fold_accuracy(data: dict, outer: int, inner: int, gap: int) -> float:
    """46-way accuracy on one inner fold.

    Args:
        data: output of embeddings.
        outer: outer test quarter (excluded).
        inner: inner test block.
        gap: gap in windows.

    Returns:
        Top-1 accuracy on the inner test windows.
    """
    train, test = [], []
    for driver in np.unique(data["driver"]):
        rows = np.flatnonzero(data["driver"] == driver)
        order = rows[np.argsort(data["position"][rows])]
        a, b = inner_split(np.arange(len(order)), outer, inner, gap)
        train.append(order[a])
        test.append(order[b])
    train, test = np.concatenate(train), np.concatenate(test)
    predicted = lda_predictions(data["E"], data["driver"], train, test,
                                svd_solver="full")
    return float((predicted == data["driver"][test]).mean())


def apply_rule(accuracy: dict[int, np.ndarray]) -> int:
    """The gap the protocol should use.

    Args:
        accuracy: gap -> accuracy per fold.

    Returns:
        Smallest gap after which accuracy stops falling by the rule.
    """
    gap = 1
    while gap + 1 in accuracy:
        drop = accuracy[gap] - accuracy[gap + 1]
        if drop.mean() >= MARGIN and (drop > 0).sum() >= FOLDS_NEEDED:
            gap += 1
        else:
            break
    return gap


def write_report(accuracy: dict[int, np.ndarray], chosen: int,
                 data: dict) -> None:
    """Write results.md.

    Args:
        accuracy: gap -> accuracy per fold.
        chosen: gap given by the rule.
        data: embeddings, for counts.
    """
    lines = ["# exp18 — gap check", "",
             f"{len(data['E'])} windows of 89.6 s, 46 drivers, frozen Mantis "
             "block 1, inner folds only (12 = 4 outer × 3 inner). Training "
             "size is equal for every gap.", "",
             "| Gap (windows each side) | Gap (seconds) | Accuracy, mean "
             "(range over folds) |", "|--:|--:|--:|"]
    for gap, values in accuracy.items():
        lines.append(f"| {gap} | {gap * WINDOW_BINS / 10:.1f} | "
                     f"{values.mean():.1%} ({values.min():.1%} to "
                     f"{values.max():.1%}) |")
    lines += ["", "| Comparison | Mean difference | Folds where the smaller "
              "gap is higher |", "|---|--:|--:|"]
    for gap in GAPS[:-1]:
        drop = accuracy[gap] - accuracy[gap + 1]
        lines.append(f"| {gap} vs {gap + 1} | {100 * drop.mean():+.1f} "
                     f"points | {(drop > 0).sum()} of {len(drop)} |")
    flag = "🟢" if chosen == 1 else "🔴"
    lines += ["", f"**Rule:** {flag} the protocol gap is **{chosen} "
              f"window(s)**" + (" (unchanged)." if chosen == 1 else
                                 ": raised before Stage 1.")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score every gap on every inner fold."""
    data = embeddings()
    print(f"{len(data['E'])} windows, {data['E'].shape[1]} features",
          flush=True)
    accuracy = {gap: np.array([fold_accuracy(data, o, i, gap)
                               for o in range(OUTER_FOLDS)
                               for i in range(INNER_FOLDS)])
                for gap in GAPS}
    for gap, values in accuracy.items():
        print(f"gap {gap}: {values.mean():.3f}", flush=True)
    chosen = apply_rule(accuracy)
    RESULTS_JSON.write_text(json.dumps(
        {"accuracy": {g: v.tolist() for g, v in accuracy.items()},
         "chosen_gap": chosen}, indent=2))
    write_report(accuracy, chosen, data)


if __name__ == "__main__":
    main()
