"""exp20 — Stage 2: which window length, on inner folds?

Rule and settings are fixed in README.md.

Run from the repo root:
    python -u -m experiments.exp20_window_length.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp17_grid_10hz.build import driver_files, grid_channels
from experiments.exp18_gap_check.run import BLOCK, TOKEN
from experiments.exp19_grid_choice.run import accuracy_scorer, windows_a
from src.config import DATA_INTERIM
from src.features.build_windows import filename_to_driver_id
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.time_folds import adopt, inner_scores

WINDOW_BINS = {"51.2 s": 512, "89.6 s": 896, "102.4 s": 1024, "128 s": 1280}
REFERENCE = "89.6 s"
CACHE_DIR = DATA_INTERIM / "exp20"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def embeddings(window_bins: int, model) -> dict[str, np.ndarray]:
    """Frozen Mantis embeddings of option-A windows of one length, cached.

    Args:
        window_bins: window length in 100 ms bins.
        model: loaded frozen encoder.

    Returns:
        {"E", "driver", "position"}.

    Raises:
        ValueError: if a window holds a non-finite value.
    """
    path = CACHE_DIR / f"embeddings_{window_bins}.npz"
    if not path.exists():
        windows, drivers, positions = [], [], []
        for csv in driver_files():
            a, pos = windows_a(csv, grid_channels(), window_bins)
            windows += a
            drivers += [filename_to_driver_id(csv.stem)] * len(pos)
            positions += pos
        X = np.asarray(windows, dtype=np.float32)
        if not np.isfinite(X).all():
            raise ValueError(f"{window_bins} bins: non-finite value")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, E=embed(model, X), driver=np.asarray(drivers),
                 position=np.asarray(positions))
    saved = np.load(path)
    return {k: saved[k] for k in ("E", "driver", "position")}


def write_report(scores: dict[str, np.ndarray], counts: dict[str, int],
                 passed: list[str], chosen: str) -> None:
    """Write results.md.

    Args:
        scores: window -> inner-fold accuracies.
        counts: window -> number of windows.
        passed: candidates meeting the rule.
        chosen: adopted window.
    """
    reference = scores[REFERENCE]
    lines = ["# exp20 — Stage 2 results", "",
             "Option A input, frozen Mantis block 1, exact PCA + LDA, inner "
             "folds only.", "",
             "| Window | Windows | Inner accuracy, mean (range) | vs 89.6 s | "
             "Folds higher | Meets rule |", "|---|--:|--:|--:|--:|:-:|"]
    for name, s in scores.items():
        gain = s - reference
        mark = "reference" if name == REFERENCE else \
            ("🟢" if name in passed else "🟡")
        lines.append(f"| {name} | {counts[name]} | {s.mean():.1%} "
                     f"({s.min():.1%} to {s.max():.1%}) | "
                     f"{100 * gain.mean():+.1f} | {(gain > 0).sum()} of 12 | "
                     f"{mark} |")
    lines += ["", f"**Rule:** window = **{chosen}**"
              + (" (unchanged)." if chosen == REFERENCE else ".")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score every window length and apply the rule."""
    model = load_encoder(pick_device(), token=TOKEN, layer=BLOCK)
    scores, counts = {}, {}
    for name, bins in WINDOW_BINS.items():
        data = embeddings(bins, model)
        scores[name] = inner_scores(accuracy_scorer(data["E"],
                                                    data["driver"]),
                                    data["driver"], data["position"])
        counts[name] = len(data["E"])
        print(f"{name}: {scores[name].mean():.3f}", flush=True)
    passed = [n for n in scores if n != REFERENCE
              and adopt(scores[n], scores[REFERENCE])]
    chosen = max(passed, key=lambda n: scores[n].mean()) if passed \
        else REFERENCE
    RESULTS_JSON.write_text(json.dumps(
        {"scores": {k: v.tolist() for k, v in scores.items()},
         "passed": passed, "chosen": chosen}, indent=2))
    write_report(scores, counts, passed, chosen)


if __name__ == "__main__":
    main()
