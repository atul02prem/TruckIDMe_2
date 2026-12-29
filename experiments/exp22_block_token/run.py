"""exp22 — Stage 4: which block and output token, with self-ensembling?

Rule and settings are fixed in README.md.

Run from the repo root:
    python -u -m experiments.exp22_block_token.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp17_grid_10hz.build import driver_files, grid_channels
from experiments.exp18_gap_check.run import WINDOW_BINS
from experiments.exp19_grid_choice.run import accuracy_scorer, windows_a
from experiments.exp21_input_view.run import SIZES
from src.config import DATA_INTERIM
from src.features.build_windows import filename_to_driver_id
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.time_folds import adopt, inner_scores

BLOCKS = range(6)                        # 0-based
TOKENS = ("mean_token", "cls_token", "combined")
REFERENCE = (0, "mean_token")
HIDDEN = 256
CACHE_DIR = DATA_INTERIM / "exp22"
EXP_DIR = Path(__file__).parent
CELL_DIR = EXP_DIR / "cells"
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def windows(steps: int) -> dict[str, np.ndarray]:
    """Option-A windows of 89.6 s at one input length, cached.

    Args:
        steps: points per window.

    Returns:
        {"X", "driver", "position"}.

    Raises:
        ValueError: if a window holds a non-finite value.
    """
    path = CACHE_DIR / f"windows_{steps}.npz"
    if not path.exists():
        X, drivers, positions = [], [], []
        for csv in driver_files():
            a, pos = windows_a(csv, grid_channels(), WINDOW_BINS, steps)
            X += a
            drivers += [filename_to_driver_id(csv.stem)] * len(pos)
            positions += pos
        X = np.asarray(X, dtype=np.float32)
        if not np.isfinite(X).all():
            raise ValueError(f"{steps} steps: non-finite value")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, X=X, driver=np.asarray(drivers),
                 position=np.asarray(positions))
    saved = np.load(path)
    return {k: saved[k] for k in ("X", "driver", "position")}


def split_tokens(combined: np.ndarray) -> dict[str, np.ndarray]:
    """Split channel-major `combined` embeddings into the three tokens.

    Args:
        combined: (windows, channels * 512), each channel cls then mean.

    Returns:
        {token: features}.
    """
    per_channel = combined.reshape(len(combined), -1, 2 * HIDDEN)
    return {"cls_token": per_channel[:, :, :HIDDEN].reshape(len(combined), -1),
            "mean_token": per_channel[:, :, HIDDEN:].reshape(len(combined),
                                                             -1),
            "combined": combined}


def main() -> None:
    """Score all 18 options and apply the rule."""
    device = pick_device()
    inputs = {s: windows(s) for s in SIZES}
    drivers, positions = inputs[512]["driver"], inputs[512]["position"]
    CELL_DIR.mkdir(exist_ok=True)
    scores = {}
    for block in BLOCKS:
        pending = [t for t in TOKENS
                   if not (CELL_DIR / f"b{block + 1}_{t}.json").exists()]
        if pending:
            model = load_encoder(device, token="combined", layer=block)
            parts = [split_tokens(embed(model, inputs[s]["X"]))
                     for s in SIZES]
            for token in pending:
                features = np.concatenate([p[token] for p in parts], axis=1)
                values = inner_scores(accuracy_scorer(features, drivers),
                                      drivers, positions)
                (CELL_DIR / f"b{block + 1}_{token}.json").write_text(
                    json.dumps({"scores": values.tolist(),
                                "features": int(features.shape[1])}))
        for token in TOKENS:
            cell = json.loads((CELL_DIR / f"b{block + 1}_{token}.json")
                              .read_text())
            scores[(block, token)] = (np.array(cell["scores"]),
                                      cell["features"])
            print(f"block {block + 1} {token}: "
                  f"{scores[(block, token)][0].mean():.3f}", flush=True)
    reference = scores[REFERENCE][0]
    passed = [k for k in scores if k != REFERENCE
              and adopt(scores[k][0], reference)]
    chosen = max(passed, key=lambda k: scores[k][0].mean()) if passed \
        else REFERENCE
    RESULTS_JSON.write_text(json.dumps(
        {"scores": {f"block {b + 1} {t}": v[0].tolist()
                    for (b, t), v in scores.items()},
         "passed": [f"block {b + 1} {t}" for b, t in passed],
         "chosen": f"block {chosen[0] + 1} {chosen[1]}"}, indent=2))
    lines = ["# exp22 — Stage 4 results", "",
             f"{len(drivers)} windows of 89.6 s, option A, self-ensembling, "
             "exact PCA + LDA, inner folds only. Reference: block 1, "
             "`mean_token`.", "",
             "| Block | Token | Features | Inner accuracy | vs reference | "
             "Folds higher | Meets rule |", "|--:|---|--:|--:|--:|--:|:-:|"]
    for (block, token), (values, n) in scores.items():
        gain = values - reference
        mark = "reference" if (block, token) == REFERENCE else \
            ("🟢" if (block, token) in passed else "🟡")
        lines.append(f"| {block + 1} | `{token}` | {n:,} | "
                     f"{values.mean():.1%} | {100 * gain.mean():+.1f} | "
                     f"{(gain > 0).sum()} of 12 | {mark} |")
    lines += ["", f"**Rule:** block **{chosen[0] + 1}**, `{chosen[1]}`"
              + (" (unchanged)." if chosen == REFERENCE else ".")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
