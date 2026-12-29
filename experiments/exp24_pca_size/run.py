"""exp24 — Stage 5b: how many principal components before LDA?

Rule and settings are fixed in README.md.

Run from the repo root:
    python -u -m experiments.exp24_pca_size.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling import round3
from experiments.exp23_readout.run import features
from src.models.time_folds import adopt, inner_scores

SIZES = (50, 100, 200, 300, 400)
REFERENCE = 200
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def scorer(x: np.ndarray, drivers: np.ndarray, size: int):
    """Accuracy of exact PCA (size) + LDA + nearest driver mean.

    Args:
        x: features.
        drivers: driver id per window.
        size: number of principal components.

    Returns:
        Function (train rows, test rows) -> accuracy.
    """
    def score(train, test):
        previous, round3.LDA_PCA = round3.LDA_PCA, size
        try:
            predicted = round3.lda_predictions(x, drivers, train, test,
                                               svd_solver="full")
        finally:
            round3.LDA_PCA = previous
        return float((predicted == drivers[test]).mean())
    return score


def main() -> None:
    """Score every PCA size and apply the rule."""
    data = features()
    x, drivers, positions = data["E"], data["driver"], data["position"]
    scores = {}
    for size in SIZES:
        scores[size] = inner_scores(scorer(x, drivers, size), drivers,
                                    positions)
        print(f"PCA {size}: {scores[size].mean():.3f}", flush=True)
    ref = scores[REFERENCE]
    passed = [s for s in SIZES if s != REFERENCE and adopt(scores[s], ref)]
    chosen = max(passed, key=lambda s: scores[s].mean()) if passed \
        else REFERENCE
    RESULTS_JSON.write_text(json.dumps(
        {"scores": {str(k): v.tolist() for k, v in scores.items()},
         "passed": passed, "chosen": chosen}, indent=2))
    lines = ["# exp24 — Stage 5b results", "",
             f"{len(x)} windows, {x.shape[1]:,} features, inner folds only.", "",
             "| Components | Inner accuracy, mean (range) | vs 200 | Folds "
             "higher | Meets rule |", "|--:|--:|--:|--:|:-:|"]
    for size, s in scores.items():
        gain = s - ref
        mark = "reference" if size == REFERENCE else \
            ("🟢" if size in passed else "🟡")
        lines.append(f"| {size} | {s.mean():.1%} ({s.min():.1%} to "
                     f"{s.max():.1%}) | {100 * gain.mean():+.1f} | "
                     f"{(gain > 0).sum()} of 12 | {mark} |")
    lines += ["", f"**Rule:** PCA size = **{chosen}**"
              + (" (unchanged)." if chosen == REFERENCE else ".")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
