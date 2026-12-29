"""exp09 — per-window level features appended to the best frozen setup.

## Why this exists

exp04 tested `+ level` (each window's per-channel mean and std, 100 numbers,
appended to the embedding) and found nothing: LDA 28.7 → 29.0% frozen. That
test ran on exp04's configuration (block index 2, `cls_token`, 51.2 s), which
has since been replaced by block index 0, `mean_token`, 90 s (D13, D14). This
re-runs the toggle on the current frozen configuration.

Two reasons exp04's null may not transfer:

1. **The closed-set LDA is preceded by PCA to 200 components.** After
   standardisation the 100 level columns are under 1% of 12,900 equal-variance
   columns, so the unsupervised PCA can discard them before the supervised LDA
   sees them. The open-set LDA has no PCA step.
2. **exp04's premise was partly wrong.** Its `level_features` docstring says
   level is unrecoverable from any embedding, but Mantis's token generator
   encodes each patch's raw mean and std before normalising
   (`mantis/architecture/version1.py`, `TokenGeneratorUnit.forward`). So level
   is already inside the embedding, per patch; the toggle adds the per-window
   version.

`level_only` (the 100 features alone) is a diagnostic, not a candidate: if it
identifies drivers well while `plus_level` adds nothing, reason 1 is the likely
cause.

## Pre-registered decision rule — fixed before any result

- **Metric:** 46-way closed-set top-1, LDA + centroid, inner validation (the
  training windows split again 70 / 5 / 25 per driver; no test window is read).
  This is the metric and margin of exp08's block decision.
- **Rule:** adopt `plus_level` only if it beats `plain` by **at least 2pp** at
  **3 or more of the 4 windows**. Otherwise `plain` stays and the test step
  refuses to run.
- **Open set** (inner driver AUROC, five partitions) is reported and does not
  decide, as in exp08.
- **Leakage screen:** η² of every level feature is reported. A window mean is
  where trip-level offsets live (`pp-question`), so a gain carried by
  high-η² features would need the signal audit before it counts.

## Commands

```bash
python -u -m experiments.exp09_level_features.run --step inner
python -u -m experiments.exp09_level_features.run --step test   # only if the rule is met
```
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from experiments.exp04_open_set_finetune.run import level_features
from experiments.exp06_encoder_readout.rescore_frozen import (score_closed46,
                                                             score_partitions)
from experiments.exp08_layer_resampling.layer_profile import closed46_inner
from experiments.exp08_layer_resampling.round1 import score
from src.features.build_embeddings import embedding_path
from src.features.build_tensors import tensor_path
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_train_index, known_unknown_partitions

BLOCK = 0                      # 0-based: the output of block 1 of 6 (D14)
TOKEN = "mean_token"           # D13
WINDOWS = (30.0, 51.2, 90.0, 120.0)
HEADLINE_WINDOW = 90.0         # the frozen arm's chosen window (D11)
REPRESENTATIONS = ("plain", "plus_level", "level_only")
MARGIN_PP = 2.0
WINDOWS_NEEDED = 3
# Descriptive bands for this report only: the signal audit excluded trip-state
# signals at η² 0.937–1.000.
ETA2_RED, ETA2_AMBER = 0.9, 0.5

EXPERIMENT_DIR = Path(__file__).resolve().parent
CELL_DIR = EXPERIMENT_DIR / "cells"
DECISION_PATH = EXPERIMENT_DIR / "decision.json"
RESULTS_PATH = EXPERIMENT_DIR / "results.md"


def load_inputs(window: float) -> dict:
    """Load the frozen embeddings and the level features for one window length.

    Args:
        window: window length in seconds.

    Returns:
        Dict with E (n, 12,800), level (n, 100), driver, start_time, channels.
    """
    embedded = np.load(embedding_path(TOKEN, window, BLOCK), allow_pickle=False)
    windows = np.load(tensor_path(window), allow_pickle=False)
    # Level features are computed from the tensor, so its rows must be the
    # embedding's rows; a silent misalignment would pair one window's level
    # with another window's embedding.
    if not (np.array_equal(embedded["driver"], windows["driver"])
            and np.allclose(embedded["start_time"], windows["start_time"])):
        raise ValueError(f"{window:g} s: embedding and tensor rows differ")
    level = level_features(windows["X"])
    if not np.isfinite(level).all():
        raise ValueError(f"{window:g} s: non-finite level features")
    return {"E": embedded["E"], "level": level, "driver": embedded["driver"],
            "start_time": embedded["start_time"],
            "channels": windows["channels"]}


def build_representation(inputs: dict, name: str) -> np.ndarray:
    """Assemble one representation's feature matrix.

    Args:
        inputs: output of `load_inputs`.
        name: one of REPRESENTATIONS.

    Returns:
        (n, 12,800), (n, 12,900) or (n, 100) feature matrix.
    """
    if name == "plain":
        return inputs["E"]
    if name == "plus_level":
        return np.hstack([inputs["E"], inputs["level"]])
    return inputs["level"]


def level_eta_squared(level: np.ndarray, drivers: np.ndarray) -> np.ndarray:
    """Share of each level feature's variance explained by the driver.

    Args:
        level: (n, 100) level features.
        drivers: driver id per window.

    Returns:
        (100,) η² per feature.
    """
    grand = level.mean(axis=0)
    total = ((level - grand) ** 2).sum(axis=0)
    between = sum((drivers == d).sum() * (level[drivers == d].mean(axis=0)
                                           - grand) ** 2
                  for d in np.unique(drivers))
    return between / np.maximum(total, 1e-12)


def score_inner(features: np.ndarray, drivers: np.ndarray,
                starts: np.ndarray) -> dict:
    """Inner-validation scores for one representation, as in exp08's profile.

    Args:
        features: window features.
        drivers: driver id per window.
        starts: window start time per window.

    Returns:
        {"closed46": {...}, "partitions": [...]}.
    """
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    rows = []
    for index, (known, unknown) in enumerate(partitions, start=1):
        known_train = known_train_index(drivers, starts, known)
        rows.append({"partition": index,
                     **score(features, drivers, starts, known, unknown,
                             known_train)})
    return {"closed46": closed46_inner(features, drivers, starts),
            "partitions": rows}


def run_inner() -> dict:
    """Score every representation at every window on inner validation.

    Returns:
        {(window, representation): cell}, also cached one JSON file per cell.
    """
    CELL_DIR.mkdir(exist_ok=True)
    cells = {}
    for window in WINDOWS:
        inputs = load_inputs(window)
        for name in REPRESENTATIONS:
            path = CELL_DIR / f"inner_{window:g}s_{name}.json"
            if path.exists():
                cells[(window, name)] = json.loads(path.read_text())
                continue
            clock = time.perf_counter()
            features = build_representation(inputs, name)
            cell = score_inner(features, inputs["driver"], inputs["start_time"])
            cell["features"] = int(features.shape[1])
            path.write_text(json.dumps(cell, indent=2))
            cells[(window, name)] = cell
            auroc = np.mean([r["driver_auroc"] for r in cell["partitions"]])
            print(f"{window:>5g}s {name:<11} {features.shape} | inner 46-way "
                  f"LDA {cell['closed46']['lda_centroid'] * 100:5.1f}% | "
                  f"inner driver AUROC {auroc:.3f} | "
                  f"{(time.perf_counter() - clock) / 60:.1f} min", flush=True)
    return cells


def decide(cells: dict) -> dict:
    """Apply the pre-registered rule.

    Args:
        cells: output of `run_inner`.

    Returns:
        {"met": bool, "wins": windows where plus_level won by the margin,
         "gaps_pp": {window: plus_level − plain}}.
    """
    gaps = {w: (cells[(w, "plus_level")]["closed46"]["lda_centroid"]
                - cells[(w, "plain")]["closed46"]["lda_centroid"]) * 100
            for w in WINDOWS}
    wins = [w for w, gap in gaps.items() if gap >= MARGIN_PP]
    return {"met": len(wins) >= WINDOWS_NEEDED, "wins": wins,
            "gaps_pp": {f"{w:g}": round(g, 2) for w, g in gaps.items()}}


def run_test() -> dict:
    """Score plain and plus_level on test at the headline window.

    Returns:
        {representation: {"closed46": {...}, "partitions": [...]}}.

    Raises:
        RuntimeError: if the inner rule was not met.
    """
    if not DECISION_PATH.exists() or not json.loads(
            DECISION_PATH.read_text())["met"]:
        raise RuntimeError("Inner rule not met (or not run): test is not scored.")
    inputs = load_inputs(HEADLINE_WINDOW)
    out = {}
    for name in ("plain", "plus_level"):
        data = {"E": build_representation(inputs, name),
                "driver": inputs["driver"], "start_time": inputs["start_time"]}
        out[name] = {"closed46": score_closed46(data),
                     "partitions": score_partitions(data)}
        (CELL_DIR / f"test_{HEADLINE_WINDOW:g}s_{name}.json").write_text(
            json.dumps(out[name], indent=2))
    return out


def eta2_flag(value: float) -> str:
    """Flag an η² value with this report's descriptive bands.

    Args:
        value: η².

    Returns:
        🔴, 🟡 or 🟢.
    """
    if value >= ETA2_RED:
        return "🔴"
    return "🟡" if value >= ETA2_AMBER else "🟢"


def write_report(cells: dict, decision: dict, test: dict | None) -> None:
    """Write results.md: decision first, then the tables.

    Args:
        cells: inner cells.
        decision: output of `decide`.
        test: output of `run_test`, or None if not run.
    """
    inputs = load_inputs(HEADLINE_WINDOW)
    eta2 = level_eta_squared(inputs["level"], inputs["driver"])
    names = ([f"SPN {c} mean" for c in inputs["channels"]]
             + [f"SPN {c} std" for c in inputs["channels"]])
    order = np.argsort(-eta2)
    n_red = int((eta2 >= ETA2_RED).sum())
    n_amber = int(((eta2 >= ETA2_AMBER) & (eta2 < ETA2_RED)).sum())

    verdict = ("🟢 **met** — `plus_level` adopted for the frozen arm"
               if decision["met"] else "🔴 **not met** — `plain` stays")
    lines = [
        "# exp09 — level features on the best frozen setup",
        "",
        f"Frozen Mantis-8M, block index {BLOCK} (block 1 of 6), `{TOKEN}`. "
        "`plus_level` appends each window's per-channel mean and std (100 "
        "numbers) to the 12,800-number embedding; `level_only` is the 100 alone.",
        "",
        "## Decision",
        "",
        f"Rule: adopt `plus_level` only if it beats `plain` by ≥ {MARGIN_PP:g}pp "
        f"in 46-way inner LDA at ≥ {WINDOWS_NEEDED} of 4 windows.",
        "",
        f"{verdict}: won by the margin at {len(decision['wins'])} of 4 windows.",
        "",
        "## Leakage screen — η² of the 100 level features at "
        f"{HEADLINE_WINDOW:g} s (violations first)",
        "",
        f"🔴 η² ≥ {ETA2_RED}: {n_red} · 🟡 {ETA2_AMBER}–{ETA2_RED}: {n_amber} · "
        f"🟢 below: {100 - n_red - n_amber}. Bands are descriptive; the signal "
        "audit excluded trip-state signals at η² 0.937–1.000.",
        "",
        "| Flag | Feature | η² |",
        "|:--:|---|--:|",
    ]
    lines += [f"| {eta2_flag(eta2[i])} | {names[i]} | {eta2[i]:.3f} |"
              for i in order[:15]]

    lines += ["", "## Inner validation, 46-way closed set, LDA + centroid "
              "(decides)", "",
              "| Representation | features | "
              + " | ".join(f"{w:g} s" for w in WINDOWS) + " |",
              "|---|--:|" + "--:|" * len(WINDOWS)]
    for name in REPRESENTATIONS:
        texts = [f"{cells[(w, name)]['closed46']['lda_centroid'] * 100:.1f}%"
                 for w in WINDOWS]
        lines.append(f"| `{name}` | {cells[(WINDOWS[0], name)]['features']:,} | "
                     + " | ".join(texts) + " |")
    lines.append("| **plus_level − plain** | | "
                 + " | ".join(f"{decision['gaps_pp'][f'{w:g}']:+.1f}pp"
                              for w in WINDOWS) + " |")

    lines += ["", "## Inner validation, open set, driver AUROC, mean ± sd over "
              "5 partitions (reported only)", "",
              "| Representation | " + " | ".join(f"{w:g} s" for w in WINDOWS)
              + " |", "|---|" + "--:|" * len(WINDOWS)]
    for name in REPRESENTATIONS:
        texts = []
        for w in WINDOWS:
            values = [r["driver_auroc"] for r in cells[(w, name)]["partitions"]]
            texts.append(f"{np.mean(values):.3f} ± {np.std(values):.3f}")
        lines.append(f"| `{name}` | " + " | ".join(texts) + " |")

    lines += ["", f"## Test, {HEADLINE_WINDOW:g} s", ""]
    if test is None:
        lines.append("Not scored: the inner rule was not met, so no test window "
                     "was read.")
    else:
        lines += ["| Representation | 46-way LDA | driver AUROC |",
                  "|---|--:|--:|"]
        for name, cell in test.items():
            values = [r["driver_auroc"] for r in cell["partitions"]]
            lines.append(f"| `{name}` | "
                         f"{cell['closed46']['lda_centroid'] * 100:.1f}% | "
                         f"{np.mean(values):.3f} ± {np.std(values):.3f} |")

    lines += ["", "## Limitations", "",
              "- One drive per driver: a window's mean is set partly by that "
              "day's traffic and load, so η² cannot separate driving style from "
              "trip (`DECISIONS.md` C1).",
              "- Level is computed on the 512-point `np.interp` tensor, the same "
              "values Mantis received, not on raw samples.",
              "- The closed-set PCA-200 step weights all 12,900 columns equally; "
              "a per-block weighting of the level columns is not tested."]
    RESULTS_PATH.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_PATH}")


def main() -> None:
    """Run the requested step and rewrite the report."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", required=True, choices=("inner", "test"))
    step = parser.parse_args().step

    cells = run_inner()
    decision = decide(cells)
    DECISION_PATH.write_text(json.dumps(decision, indent=2))
    print(f"rule met: {decision['met']} | gaps (pp): {decision['gaps_pp']}")
    test = run_test() if step == "test" else None
    write_report(cells, decision, test)


if __name__ == "__main__":
    main()
