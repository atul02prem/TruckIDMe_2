"""Replay each first-pass stage's rule within each outer fold, on saved scores.

The first pass pooled all 12 inner folds into one choice per stage. A strict
nested design would choose separately inside each outer fold, from its own 3
inner folds (rule: >= 2 points on average and better in >= 2 of 3). This
replays that on the saved per-fold scores. It is approximate: later stages
were scored on the pooled path only.

Run from the repo root:
    python -m experiments.exp27_second_pass.per_fold_replay
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.models.time_folds import INNER_FOLDS, MARGIN, OUTER_FOLDS

STAGES = (("exp19_grid_choice", "A"), ("exp20_window_length", "89.6 s"),
          ("exp21_input_view", "512"),
          ("exp22_block_token", "block 1 mean_token"),
          ("exp23_readout", "PCA-200 + LDA"), ("exp24_pca_size", "200"))
FOLDS_NEEDED_PER_OUTER = 2


def stage_scores(experiment: str) -> dict[str, np.ndarray]:
    """Per-option inner scores saved by one stage.

    Args:
        experiment: experiment folder name.

    Returns:
        {option: (12,) inner scores}.
    """
    saved = json.loads(Path(f"experiments/{experiment}/results.json")
                       .read_text())
    saved = saved.get("scores", saved)
    return {k: np.array(v) for k, v in saved.items()
            if isinstance(v, list) and len(v) == OUTER_FOLDS * INNER_FOLDS}


def choice_within(scores: dict[str, np.ndarray], reference: str,
                  outer: int) -> str:
    """The rule applied to one outer fold's 3 inner folds.

    Args:
        scores: per-option inner scores.
        reference: the current option.
        outer: outer fold.

    Returns:
        The option chosen.
    """
    folds = slice(INNER_FOLDS * outer, INNER_FOLDS * (outer + 1))
    gain = {k: v[folds] - scores[reference][folds] for k, v in scores.items()}
    passed = [k for k in scores if k != reference
              and gain[k].mean() >= MARGIN
              and (gain[k] > 0).sum() >= FOLDS_NEEDED_PER_OUTER]
    return max(passed, key=lambda k: scores[k][folds].mean(),
               default=reference)


def main() -> None:
    """Print the per-outer-fold choice of every stage."""
    for experiment, reference in STAGES:
        scores = stage_scores(experiment)
        picks = [choice_within(scores, reference, o)
                 for o in range(OUTER_FOLDS)]
        print(f"{experiment}: {picks}")


if __name__ == "__main__":
    main()
