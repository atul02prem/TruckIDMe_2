"""exp21 — Stage 3: 512 steps, 1024 steps or self-ensembling?

Rule and settings are fixed in README.md.

Run from the repo root:
    python -u -m experiments.exp21_input_view.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp17_grid_10hz.build import driver_files, grid_channels
from experiments.exp18_gap_check.run import BLOCK, TOKEN, WINDOW_BINS
from experiments.exp19_grid_choice.run import accuracy_scorer, windows_a
from src.config import DATA_INTERIM
from src.features.build_windows import filename_to_driver_id
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.time_folds import adopt, inner_scores

SIZES = (256, 512, 768, 1024)            # official self-ensembling sizes
REFERENCE = "512"
CACHE_DIR = DATA_INTERIM / "exp21"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def embeddings(steps: int, model) -> dict[str, np.ndarray]:
    """Frozen Mantis embeddings of the 89.6 s windows at one input length.

    Args:
        steps: points per window.
        model: loaded frozen encoder.

    Returns:
        {"E", "driver", "position"}.

    Raises:
        ValueError: if a window holds a non-finite value.
    """
    path = CACHE_DIR / f"embeddings_{steps}.npz"
    if not path.exists():
        windows, drivers, positions = [], [], []
        for csv in driver_files():
            a, pos = windows_a(csv, grid_channels(), WINDOW_BINS, steps)
            windows += a
            drivers += [filename_to_driver_id(csv.stem)] * len(pos)
            positions += pos
        X = np.asarray(windows, dtype=np.float32)
        if not np.isfinite(X).all():
            raise ValueError(f"{steps} steps: non-finite value")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, E=embed(model, X), driver=np.asarray(drivers),
                 position=np.asarray(positions))
    saved = np.load(path)
    return {k: saved[k] for k in ("E", "driver", "position")}


def main() -> None:
    """Score the three views and apply the rule."""
    model = load_encoder(pick_device(), token=TOKEN, layer=BLOCK)
    per_size = {s: embeddings(s, model) for s in SIZES}
    drivers, positions = per_size[512]["driver"], per_size[512]["position"]
    for s, d in per_size.items():
        if not (np.array_equal(d["driver"], drivers)
                and np.array_equal(d["position"], positions)):
            raise ValueError(f"{s} steps: windows differ from 512")
    views = {"512": per_size[512]["E"], "1024": per_size[1024]["E"],
             "self-ensembling": np.concatenate([per_size[s]["E"]
                                                for s in SIZES], axis=1)}
    scores = {}
    for name, features in views.items():
        scores[name] = inner_scores(accuracy_scorer(features, drivers),
                                    drivers, positions)
        print(f"{name}: {scores[name].mean():.3f}", flush=True)
    passed = [n for n in views if n != REFERENCE
              and adopt(scores[n], scores[REFERENCE])]
    chosen = max(passed, key=lambda n: scores[n].mean()) if passed \
        else REFERENCE
    RESULTS_JSON.write_text(json.dumps(
        {"scores": {k: v.tolist() for k, v in scores.items()},
         "passed": passed, "chosen": chosen}, indent=2))
    lines = ["# exp21 — Stage 3 results", "",
             f"{len(drivers)} windows of 89.6 s, option A, frozen Mantis "
             "block 1, exact PCA + LDA, inner folds only.", "",
             "| View | Features | Inner accuracy, mean (range) | vs 512 | "
             "Folds higher | Meets rule |", "|---|--:|--:|--:|--:|:-:|"]
    for name, s in scores.items():
        gain = s - scores[REFERENCE]
        mark = "reference" if name == REFERENCE else \
            ("🟢" if name in passed else "🟡")
        lines.append(f"| {name} | {views[name].shape[1]:,} | {s.mean():.1%} "
                     f"({s.min():.1%} to {s.max():.1%}) | "
                     f"{100 * gain.mean():+.1f} | {(gain > 0).sum()} of 12 | "
                     f"{mark} |")
    lines += ["", f"**Rule:** input view = **{chosen}**"
              + (" (unchanged)." if chosen == REFERENCE else ".")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
