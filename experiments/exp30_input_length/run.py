"""exp30 — longer inputs, and slow channels at their own length.

Options, rule and check are fixed in README.md. Inner folds only for the
choice; the outer quarters are read once, and only if an option passes.

Run from the repo root (after exp28):
    python -u -m experiments.exp30_input_length.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  load_conditions)
from experiments.exp17_grid_10hz.build import driver_files, grid_channels
from experiments.exp19_grid_choice.run import windows_a
from experiments.exp22_block_token.run import HIDDEN, split_tokens
from experiments.exp23_readout.run import features as final_features
from experiments.exp25_final.run import closed_set
from experiments.exp27_second_pass.run import block_embeddings
from src.config import DATA_INTERIM
from src.features.build_windows import filename_to_driver_id
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.time_folds import adopt, inner_scores

WINDOW_BINS = 896
WINDOW_SECONDS = 89.6
BLOCK = 0
COMPONENTS = 300
SLOW_HZ = 2.5                      # channels at or below this run at native size
PATCHES = 32                       # Mantis input lengths are multiples of 32
REFERENCE = "self-ensembling (reference)"
INFO_ONLY = "1,024 only"
EXP17_RESULTS = Path("experiments/exp17_grid_10hz/results.csv")
EXP24_RESULTS = Path("experiments/exp24_pca_size/results.json")
CACHE_DIR = DATA_INTERIM / "exp30"
EXP_DIR = Path(__file__).parent
CELL_DIR = EXP_DIR / "cells"
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def slow_sizes() -> dict[int, int]:
    """Native-sized input length of every slow channel, decided globally.

    Returns:
        {spn: points per window}, for channels at or below SLOW_HZ (median
        native rate over drivers, from exp17); length = real samples per
        window rounded to a multiple of 32.
    """
    rates = pd.read_csv(EXP17_RESULTS).groupby("spn")["rate_hz"].median()
    return {int(spn): int(max(1, round(rate * WINDOW_SECONDS / PATCHES))
                          * PATCHES)
            for spn, rate in rates.items() if rate <= SLOW_HZ}


def mean_tokens(embedding: np.ndarray) -> np.ndarray:
    """`mean_token` per channel from `combined` embeddings.

    Args:
        embedding: (windows, channels * 512).

    Returns:
        (windows, channels, 256).
    """
    tokens = split_tokens(embedding)["mean_token"]
    return tokens.reshape(len(tokens), -1, HIDDEN)


def group_tokens(channels: tuple[int, ...], steps: int,
                 drivers: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """Mean tokens of a few channels at one length, for the reference windows.

    Args:
        channels: SPNs of the group.
        steps: points per window.
        drivers: reference driver id per window.
        positions: reference window positions.

    Returns:
        (windows, len(channels), 256), row-aligned with the reference.

    Raises:
        ValueError: on a non-finite value or misaligned windows.
    """
    path = CACHE_DIR / f"group_{steps}_{'-'.join(map(str, channels))}.npz"
    if not path.exists():
        wanted = set(zip(drivers.tolist(), positions.tolist()))
        X, kept = [], []
        for csv in driver_files():
            driver = filename_to_driver_id(csv.stem)
            a, pos = windows_a(csv, channels, WINDOW_BINS, steps)
            for w, p in zip(a, pos):
                if (driver, p) in wanted:
                    X.append(w)
                    kept.append((driver, p))
        X = np.asarray(X, dtype=np.float32)
        if not np.isfinite(X).all():
            raise ValueError(f"group {steps}: non-finite value")
        if kept != list(zip(drivers.tolist(), positions.tolist())):
            raise ValueError(f"group {steps}: windows differ from reference")
        model = load_encoder(pick_device(), token="combined", layer=BLOCK)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, E=embed(model, X))
        print(f"embedded {len(channels)} channels at {steps}: {X.shape}",
              flush=True)
    return mean_tokens(np.load(path)["E"])


def single_length(steps: int) -> np.ndarray:
    """All channels at one length, block 1 `mean_token`.

    Args:
        steps: points per window.

    Returns:
        (windows, 12,544).
    """
    tokens = mean_tokens(block_embeddings("A", WINDOW_BINS, steps,
                                          BLOCK)["E"])
    return tokens.reshape(len(tokens), -1)


def slow_native(drivers: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """Slow channels at their native size, the rest at 1,024 points.

    Args:
        drivers: reference driver id per window.
        positions: reference window positions.

    Returns:
        (windows, 12,544), channels in grid order.
    """
    channels = grid_channels()
    tokens = mean_tokens(block_embeddings("A", WINDOW_BINS, 1024,
                                          BLOCK)["E"]).copy()
    sizes = slow_sizes()
    for steps in sorted(set(sizes.values())):
        group = tuple(s for s in channels if sizes.get(s) == steps)
        slots = [channels.index(s) for s in group]
        tokens[:, slots] = group_tokens(group, steps, drivers, positions)
    return tokens.reshape(len(tokens), -1)


def naming_inner(name: str, x: np.ndarray, drivers: np.ndarray,
                 positions: np.ndarray) -> np.ndarray:
    """Inner accuracy of PCA 300 + LDA on the 12 folds, cached.

    Args:
        name: option name, for the cache file.
        x: features.
        drivers: driver id per window.
        positions: window positions.

    Returns:
        (12,) accuracies.
    """
    path = CELL_DIR / f"{name.replace(' ', '_').replace(',', '')}.json"
    if not path.exists():
        def score(train: np.ndarray, test: np.ndarray) -> float:
            predicted = lda_predictions(x, drivers, train, test,
                                        svd_solver="full",
                                        n_components=COMPONENTS)
            return float((predicted == drivers[test]).mean())
        CELL_DIR.mkdir(exist_ok=True)
        path.write_text(json.dumps(
            inner_scores(score, drivers, positions).tolist()))
    return np.array(json.loads(path.read_text()))


def write_report(scores: dict, chosen: str, passed: list,
                 outer: dict | None) -> None:
    """Write results.md.

    Args:
        scores: inner scores per option.
        chosen: the rule's choice.
        passed: options that met the rule.
        outer: exp25-style closed-set result of the chosen option, or None.
    """
    ref = scores[REFERENCE]
    sizes = slow_sizes()
    lines = ["# exp30 — input length", "",
             "Final configuration otherwise (A, 89.6 s, block 1 `mean_token`, "
             "PCA 300 + LDA); inner folds pooled. Rule: ≥ +2 points and "
             "better in ≥ 8 of 12 folds.", "",
             f"Slow channels at native size: {len(sizes)} channels, lengths "
             + ", ".join(f"{n} × {s}" for s, n in sorted(
                 pd.Series(sizes).value_counts().items())) + ".", "",
             "| Input length | Inner accuracy, mean (range) | vs reference | "
             "Folds higher | Meets rule |", "|---|--:|--:|--:|:-:|"]
    for option, s in scores.items():
        gain = s - ref
        mark = "reference" if option == REFERENCE else \
            ("information" if option == INFO_ONLY else
             ("🟢" if option in passed else "🟡"))
        lines.append(f"| {option} | {s.mean():.1%} ({s.min():.1%} to "
                     f"{s.max():.1%}) | {100 * gain.mean():+.1f} | "
                     f"{(gain > 0).sum()} of 12 | {mark} |")
    lines += ["", "**Rule:** " + ("reference kept (self-ensembling)."
                                  if chosen == REFERENCE else
                                  f"**{chosen}**.")]
    if outer:
        lo, hi = outer["interval"]
        lines += ["", "## Outer quarters (follow-up, read once)", "",
                  f"{chosen}: **{outer['accuracy']:.1%}** ({lo:.1%}–{hi:.1%}); "
                  "by quarter " + " / ".join(f"{q:.1%}" for q in
                                            outer["quarters"])
                  + f"; trip link, temperature {outer['closeness_temperature']:.3f}."
                  " exp25: 53.4%, 0.302."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score every option, apply the rule, read the outer quarters if needed."""
    data = final_features()
    drivers, positions = data["driver"], data["position"]
    options = {REFERENCE: data["E"]}
    for steps in (1024, 1536, 2048):
        part = block_embeddings("A", WINDOW_BINS, steps, BLOCK)
        if not (np.array_equal(part["driver"], drivers)
                and np.array_equal(part["position"], positions)):
            raise ValueError(f"{steps} points: windows differ from reference")
        name = INFO_ONLY if steps == 1024 else f"{steps:,} only"
        options[name] = single_length(steps)
    options["slow native + 1,024"] = slow_native(drivers, positions)

    scores = {}
    for name, x in options.items():
        scores[name] = naming_inner(name, x, drivers, positions)
        print(f"{name}: {scores[name].mean():.3f}", flush=True)
    expected = json.loads(EXP24_RESULTS.read_text())["scores"]["300"]
    if not np.allclose(scores[REFERENCE], expected, atol=1e-9):
        raise ValueError("reference does not reproduce exp24's PCA 300")
    print("check: reference reproduces exp24", flush=True)

    candidates = [o for o in scores if o not in (REFERENCE, INFO_ONLY)]
    passed = [o for o in candidates if adopt(scores[o], scores[REFERENCE])]
    chosen = max(passed, key=lambda o: scores[o].mean(), default=REFERENCE)
    outer = None
    if chosen != REFERENCE:
        names = np.unique(drivers)
        conditions = load_conditions(names)
        ranks = {c: closeness_ranks(conditions[c])
                 for c in ("temperature", "date")}
        outer = closed_set(options[chosen], drivers, positions, COMPONENTS,
                           ranks)
    RESULTS_JSON.write_text(json.dumps(
        {"scores": {k: v.tolist() for k, v in scores.items()},
         "slow_sizes": slow_sizes(), "passed": passed, "chosen": chosen,
         "outer": outer}, indent=2))
    write_report(scores, chosen, passed, outer)


if __name__ == "__main__":
    main()
