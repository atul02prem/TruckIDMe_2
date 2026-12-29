"""exp14 — frozen Mantis, Saturn and MOMENT, each against random weights.

Rules are fixed in README.md. Needs the separate environment (setup_env.sh).

Run from the repo root:
    ~/.venvs/truckidme-tsfm/bin/python -u -m experiments.exp14_three_encoders.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp09_level_features.run import load_inputs
from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  load_conditions)
from experiments.exp13_temperature_correction.run import evaluate
from experiments.exp14_three_encoders.encoders import EMBEDDERS
from src.features.build_tensors import tensor_path
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_unknown_partitions, split_by_driver

WINDOW = 90.0
RANDOM_SEEDS = range(5)
N_BOOTSTRAP = 10_000
HEADLINE_ACCURACY = 0.4345      # frozen Mantis, block 1, exact PCA (exp11)
CHECK_TOLERANCE = 0.005
EXP_DIR = Path(__file__).parent
CELL_DIR = EXP_DIR / "cells"
RESULTS_MD = EXP_DIR / "results.md"
FUSIONS = (("Mantis", "Saturn"), ("Mantis", "MOMENT"))


def correct_windows(features: np.ndarray, drivers: np.ndarray,
                    starts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Closed-set result per test window, with exact PCA.

    Args:
        features: one row per window.
        drivers: driver id per window.
        starts: window start time per window.

    Returns:
        (driver id, named correctly) per test window.
    """
    train, test = split_by_driver(drivers, starts)
    predicted = lda_predictions(features, drivers, train, test,
                                svd_solver="full")
    return drivers[test], predicted == drivers[test]


def inner_accuracies(blocks: list[np.ndarray], drivers: np.ndarray,
                     starts: np.ndarray) -> list[float]:
    """Inner-validation accuracy per block, using training windows only.

    Args:
        blocks: one feature array per block.
        drivers: driver id per window.
        starts: window start time per window.

    Returns:
        Accuracy per block.
    """
    train, _ = split_by_driver(drivers, starts)
    return [float(correct_windows(block[train], drivers[train],
                                  starts[train])[1].mean())
            for block in blocks]


def check_mantis(blocks: list[np.ndarray], inputs: dict) -> None:
    """Stop unless the saved Mantis embedding and its accuracy are reproduced.

    Args:
        blocks: Mantis features per block, pre-trained weights.
        inputs: output of load_inputs; "E" is the saved block-1 embedding.

    Raises:
        ValueError: if either differs.
    """
    if not np.allclose(blocks[0], inputs["E"], atol=1e-3):
        raise ValueError("saved Mantis embedding not reproduced")
    accuracy = correct_windows(blocks[0], inputs["driver"],
                               inputs["start_time"])[1].mean()
    if abs(accuracy - HEADLINE_ACCURACY) > CHECK_TOLERANCE:
        raise ValueError(f"Mantis block 1: {accuracy:.4f}")


def score_encoder(name: str, seed: int | None, windows: np.ndarray,
                  inputs: dict, context: dict, device: str) -> dict:
    """Embed, choose the block on inner validation, score on test.

    Args:
        name: key of EMBEDDERS.
        seed: None for pre-trained, otherwise the random-weight seed.
        windows: (windows, channels, 512).
        inputs: output of load_inputs.
        context: names, partitions and ranks for evaluate.
        device: torch device.

    Returns:
        Scores, the chosen block, and per-window correctness.

    Raises:
        ValueError: if an embedding holds a non-finite value.
    """
    blocks = EMBEDDERS[name](windows, seed, device)
    if seed is None:
        CELL_DIR.mkdir(exist_ok=True)
    if not all(np.isfinite(block).all() for block in blocks):
        raise ValueError(f"{name}: non-finite embedding")
    if name == "Mantis" and seed is None:
        check_mantis(blocks, inputs)
    drivers, starts = inputs["driver"], inputs["start_time"]
    inner = inner_accuracies(blocks, drivers, starts)
    best = int(np.argmax(inner))             # ties go to the earlier block
    if seed is None:                         # kept for the fusion rows
        np.save(CELL_DIR / f"{name}_chosen.npy", blocks[best])
    test_drivers, correct = correct_windows(blocks[best], drivers, starts)
    scores = evaluate(blocks[best], inputs, context["names"],
                      context["partitions"], context["ranks"],
                      conditions=None, columns=np.arange(0))
    return {**scores, "block": best + 1, "n_blocks": len(blocks),
            "inner": inner, "test_drivers": test_drivers.tolist(),
            "correct": correct.tolist()}


def score_fusion(pair: tuple[str, str], inputs: dict,
                 context: dict) -> dict:
    """Join two encoders' chosen embeddings and score them like one encoder.

    Args:
        pair: encoder names; each uses the block it chose on its own.
        inputs: output of load_inputs.
        context: names, partitions and ranks for evaluate.

    Returns:
        Scores and per-window correctness, as score_encoder.
    """
    features = np.concatenate([np.load(CELL_DIR / f"{name}_chosen.npy")
                               for name in pair], axis=1)
    test_drivers, correct = correct_windows(features, inputs["driver"],
                                            inputs["start_time"])
    scores = evaluate(features, inputs, context["names"],
                      context["partitions"], context["ranks"],
                      conditions=None, columns=np.arange(0))
    return {**scores, "features": int(features.shape[1]),
            "test_drivers": test_drivers.tolist(), "correct": correct.tolist()}


def difference_interval(first: dict, second: dict) -> tuple[float, float,
                                                            float]:
    """Accuracy difference with a 95% interval over drivers.

    Drivers are resampled, not windows: windows of one driver are not
    independent.

    Args:
        first: cell of one encoder.
        second: cell of the encoder it is compared with.

    Returns:
        (difference, lower, upper), positive when first is better.
    """
    drivers = np.array(first["test_drivers"])
    names = np.unique(drivers)
    gaps = (np.array(first["correct"], dtype=float)
            - np.array(second["correct"], dtype=float))
    totals = np.array([gaps[drivers == n].sum() for n in names])
    counts = np.array([(drivers == n).sum() for n in names])
    picks = np.random.default_rng(SEED).integers(
        len(names), size=(N_BOOTSTRAP, len(names)))
    samples = totals[picks].sum(axis=1) / counts[picks].sum(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return float(gaps.mean()), float(low), float(high)


def write_report(cells: dict[str, dict]) -> None:
    """Write results.md: model comparison first, then the random control.

    Args:
        cells: scores keyed "<encoder>_pretrained" or "<encoder>_random<seed>".
    """
    lines = ["# exp14 — three frozen encoders", "",
             "Test split, 90 s windows, exact PCA. Closeness: 0.5 means errors "
             "are unrelated to the condition, lower means they follow it.", "",
             "| Encoder | Block (inner val.) | Top-1 | Driver AUROC | "
             "Closeness, temperature | Closeness, date |",
             "|---|--:|--:|--:|--:|--:|"]
    for name in EMBEDDERS:
        c = cells[f"{name}_pretrained"]
        lines.append(
            f"| {name} | {c['block']} of {c['n_blocks']} | "
            f"{c['accuracy']:.1%} | {c['auroc']:.3f} ± {c['auroc_sd']:.3f} | "
            f"{c['closeness_temperature']:.3f} (p={c['p_temperature']:.4f}) | "
            f"{c['closeness_date']:.3f} (p={c['p_date']:.4f}) |")
    lines += ["", "## Primary: accuracy against Mantis", "",
              "🟢 better · 🔴 worse · 🟡 no clear difference", "",
              "| | Encoder | Difference (points) | 95% interval |",
              "|---|---|--:|--:|"]
    for name in ("Saturn", "MOMENT"):
        gap, low, high = difference_interval(cells[f"{name}_pretrained"],
                                             cells["Mantis_pretrained"])
        flag = "🟢" if low > 0 else "🔴" if high < 0 else "🟡"
        lines.append(f"| {flag} | {name} | {100 * gap:+.1f} | "
                     f"{100 * low:+.1f} to {100 * high:+.1f} |")
    lines += ["", "## Cross-model fusion against Mantis alone", "",
              "Each encoder at its own chosen block, embeddings joined. "
              "🟢 better · 🔴 worse · 🟡 no clear difference.", "",
              "| | Fusion | Features | Top-1 | Driver AUROC | Difference "
              "from Mantis (points) | 95% interval |",
              "|---|---|--:|--:|--:|--:|--:|"]
    for pair in FUSIONS:
        c = cells[" + ".join(pair)]
        gap, low, high = difference_interval(c, cells["Mantis_pretrained"])
        flag = "🟢" if low > 0 else "🔴" if high < 0 else "🟡"
        lines.append(f"| {flag} | {' + '.join(pair)} | {c['features']:,} | "
                     f"{c['accuracy']:.1%} | {c['auroc']:.3f} | "
                     f"{100 * gap:+.1f} | {100 * low:+.1f} to "
                     f"{100 * high:+.1f} |")
    lines += ["", "## Pre-trained against random weights", "",
              "🟢 beats all five random copies · 🔴 does not", "",
              "| | Encoder | Measure | Pre-trained | Random, mean (range) |",
              "|---|---|---|--:|--:|"]
    for name in EMBEDDERS:
        copies = [cells[f"{name}_random{s}"] for s in RANDOM_SEEDS]
        for key, title in (("accuracy", "Top-1"), ("auroc", "Driver AUROC")):
            value = cells[f"{name}_pretrained"][key]
            random = np.array([c[key] for c in copies])
            flag = "🟢" if value > random.max() else "🔴"
            lines.append(f"| {flag} | {name} | {title} | {value:.3f} | "
                         f"{random.mean():.3f} ({random.min():.3f} to "
                         f"{random.max():.3f}) |")
    lines += ["", "## Inner-validation accuracy per block (pre-trained)", "",
              "| Encoder | Blocks 1, 2, ... |", "|---|---|"]
    for name in EMBEDDERS:
        inner = cells[f"{name}_pretrained"]["inner"]
        lines.append(f"| {name} | " + " / ".join(f"{v:.1%}" for v in inner)
                     + " |")
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score every encoder, saving each one so a rerun can continue."""
    inputs = load_inputs(WINDOW)
    windows = np.load(tensor_path(WINDOW), allow_pickle=False)["X"]
    names = np.unique(inputs["driver"])
    conditions = load_conditions(names)
    context = {"names": names,
               "ranks": {c: closeness_ranks(conditions[c])
                         for c in ("temperature", "date")},
               "partitions": known_unknown_partitions(
                   inputs["driver"], n_unknown=N_UNKNOWN,
                   n_partitions=N_PARTITIONS, seed=SEED)}
    device = "cuda" if torch.cuda.is_available() else "cpu"
    CELL_DIR.mkdir(exist_ok=True)

    cells = {}
    for name in EMBEDDERS:
        for seed in (None, *RANDOM_SEEDS):
            key = f"{name}_" + ("pretrained" if seed is None
                                else f"random{seed}")
            path = CELL_DIR / f"{key}.json"
            if not path.exists():
                path.write_text(json.dumps(score_encoder(
                    name, seed, windows, inputs, context, device)))
            cells[key] = json.loads(path.read_text())
            print(f"{key}: block {cells[key]['block']}, "
                  f"top-1 {cells[key]['accuracy']:.3f}, "
                  f"AUROC {cells[key]['auroc']:.3f}", flush=True)
    for pair in FUSIONS:
        key = " + ".join(pair)
        path = CELL_DIR / f"fusion_{'_'.join(pair)}.json"
        if not path.exists():
            path.write_text(json.dumps(score_fusion(pair, inputs, context)))
        cells[key] = json.loads(path.read_text())
        print(f"{key}: top-1 {cells[key]['accuracy']:.3f}, "
              f"AUROC {cells[key]['auroc']:.3f}", flush=True)
    write_report(cells)


if __name__ == "__main__":
    main()
