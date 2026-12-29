"""exp25 — final run of design_space_v3 on the outer test quarters.

Configurations and protocol are fixed in README.md.

Run from the repo root:
    python -u -m experiments.exp25_final.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from mantis.architecture import MantisV1
from mantis.trainer import MantisTrainer
from sklearn.metrics import roc_auc_score

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       lda_predictions,
                                                       open_scores)
from experiments.exp10_frozen_operating_point.detect_and_name import \
    driver_votes
from experiments.exp10_frozen_operating_point.strict_gate import accepted_mask
from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  error_weights,
                                                  load_conditions,
                                                  shuffle_test)
from experiments.exp19_grid_choice.run import embeddings as stage1_embeddings
from experiments.exp21_input_view.run import SIZES
from experiments.exp22_block_token.run import windows
from experiments.exp23_readout.run import features as final_features
from src.config import DATA_INTERIM
from src.models.embed_mantis import pick_device
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_unknown_partitions
from src.models.time_folds import OUTER_FOLDS, fold_rows, outer_split

RANDOM_SEEDS = range(5)
N_BOOTSTRAP = 10_000
N_SHUFFLES = 10_000
CACHE_DIR = DATA_INTERIM / "exp25"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def outer_rows(drivers: np.ndarray, positions: np.ndarray, outer: int,
               chosen: np.ndarray | None = None
               ) -> tuple[np.ndarray, np.ndarray]:
    """Outer training and test rows, optionally for some drivers only.

    Args:
        drivers: driver id per window.
        positions: window position within its drive.
        outer: test quarter.
        chosen: driver ids to include; all if None.

    Returns:
        (training rows, test rows).
    """
    keep = np.ones(len(drivers), bool) if chosen is None else \
        np.isin(drivers, chosen)
    rows = np.flatnonzero(keep)
    train, test = fold_rows(drivers[rows], positions[rows],
                            lambda n: outer_split(n, outer))
    return rows[train], rows[test]


def closed_set(x: np.ndarray, drivers: np.ndarray, positions: np.ndarray,
               components: int, ranks: dict) -> dict:
    """46-way accuracy over the four quarters, its interval and the trip link.

    Args:
        x: features.
        drivers: driver id per window.
        positions: window positions.
        components: PCA size before LDA.
        ranks: exp11 closeness ranks per condition.

    Returns:
        accuracy, interval, per-quarter accuracy, closeness and p.
    """
    names = np.unique(drivers)
    actual, predicted, quarters = [], [], []
    for outer in range(OUTER_FOLDS):
        train, test = outer_rows(drivers, positions, outer)
        predicted.append(lda_predictions(x, drivers, train, test,
                                         svd_solver="full",
                                         n_components=components))
        actual.append(drivers[test])
        quarters.append(float((predicted[-1] == actual[-1]).mean()))
    actual, predicted = np.concatenate(actual), np.concatenate(predicted)
    correct = predicted == actual
    per_driver = np.array([[correct[actual == n].sum(), (actual == n).sum()]
                           for n in names])
    picks = np.random.default_rng(SEED).integers(
        len(names), size=(N_BOOTSTRAP, len(names)))
    samples = per_driver[picks, 0].sum(1) / per_driver[picks, 1].sum(1)
    out = {"accuracy": float(correct.mean()), "quarters": quarters,
           "interval": np.percentile(samples, [2.5, 97.5]).tolist()}
    weights = error_weights(np.searchsorted(names, actual[~correct]),
                            np.searchsorted(names, predicted[~correct]),
                            len(names))
    for condition, rank in ranks.items():
        out[f"closeness_{condition}"], out[f"p_{condition}"] = shuffle_test(
            weights, rank, N_SHUFFLES, np.random.default_rng(SEED))
    return out


def open_set(x: np.ndarray, drivers: np.ndarray, positions: np.ndarray,
             components: int, partitions: list,
             stranger_score=open_scores) -> dict:
    """Driver AUROC, strict gate and detect-and-name, 5 partitions × 4 quarters.

    Args:
        x: features.
        drivers: driver id per window.
        positions: window positions.
        components: PCA size of the naming read-out.
        partitions: (enrolled, stranger) driver ids.
        stranger_score: (features, drivers, train rows, query rows) -> score
            per query row; the pre-registered recipe by default (exp26 varies
            it).

    Returns:
        Lists of 20 values: auroc, admitted, admitted_and_named.
    """
    out = {"auroc": [], "admitted": [], "admitted_and_named": []}
    for known, unknown in partitions:
        for outer in range(OUTER_FOLDS):
            train, inside = outer_rows(drivers, positions, outer, known)
            _, outside = outer_rows(drivers, positions, outer, unknown)
            query = np.concatenate([inside, outside])
            ids, medians = driver_medians(
                stranger_score(x, drivers, train, query), drivers[query])
            stranger = np.isin(ids, unknown)
            out["auroc"].append(float(roc_auc_score(stranger, medians)))
            admitted = accepted_mask(medians[~stranger], medians[stranger], 0)
            names = ids[~stranger]
            votes = driver_votes(
                lda_predictions(x, drivers, train, inside, svd_solver="full",
                                n_components=components),
                drivers[inside], names)
            out["admitted"].append(float(admitted.mean()))
            out["admitted_and_named"].append(
                float((admitted & (votes == names)).mean()))
    return out


def random_features(seed: int) -> np.ndarray:
    """Final configuration with untrained Mantis weights, cached.

    Args:
        seed: weight seed.

    Returns:
        (windows, 50,176) features.
    """
    path = CACHE_DIR / f"random_{seed}.npy"
    if not path.exists():
        device = pick_device()
        torch.manual_seed(seed)
        network = MantisV1(device=device, return_transf_layer=0,
                           output_token="mean_token")
        model = MantisTrainer(device=device, network=network.to(device).eval())
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.save(path, np.concatenate(
            [model.transform(windows(s)["X"], batch_size=256, to_numpy=True)
             for s in SIZES], axis=1))
    return np.load(path)


def summary(result: dict) -> dict:
    """Mean and spread of a result, for the report.

    Args:
        result: {"closed", "open"}.

    Returns:
        Flat numbers.
    """
    o = result["open"]
    return {"accuracy": result["closed"]["accuracy"],
            "auroc": float(np.mean(o["auroc"])),
            "auroc_sd": float(np.std(o["auroc"])),
            "admitted": float(np.mean(o["admitted"])),
            "both": float(np.mean(o["admitted_and_named"]))}


def write_report(results: dict) -> None:
    """Write results.md.

    Args:
        results: name -> {"closed", "open"}, plus "random".
    """
    final, start = results["final"], results["start"]
    f, s = summary(final), summary(start)
    rnd = [summary(r) for r in results["random"]]
    low, high = final["closed"]["interval"]
    lines = ["# exp25 — final results, design_space_v3", "",
             "Outer test quarters, each window tested once; 46 drivers, 49 "
             "channels, 1,415 windows of 89.6 s.", "",
             "| | Final configuration | Starting point (512, PCA 200) | "
             "Random-weight Mantis, final configuration (5 seeds) |",
             "|---|--:|--:|--:|",
             f"| Closed set, 46-way (chance 2.2%) | **{f['accuracy']:.1%}** "
             f"(95%: {low:.1%} to {high:.1%}) | {s['accuracy']:.1%} | "
             f"{np.mean([r['accuracy'] for r in rnd]):.1%} "
             f"({min(r['accuracy'] for r in rnd):.1%} to "
             f"{max(r['accuracy'] for r in rnd):.1%}) |",
             f"| Driver AUROC (chance 0.5) | **{f['auroc']:.3f}** ± "
             f"{f['auroc_sd']:.3f} | {s['auroc']:.3f} ± {s['auroc_sd']:.3f} | "
             f"{np.mean([r['auroc'] for r in rnd]):.3f} |",
             f"| Strict gate: enrolled admitted, no stranger (best case) | "
             f"{f['admitted']:.1%} | {s['admitted']:.1%} | "
             f"{np.mean([r['admitted'] for r in rnd]):.1%} |",
             f"| Admitted and named correctly | {f['both']:.1%} | "
             f"{s['both']:.1%} | {np.mean([r['both'] for r in rnd]):.1%} |",
             "", "## Final configuration, per test quarter", "",
             "| Quarter | Q1 | Q2 | Q3 | Q4 |", "|---|--:|--:|--:|--:|",
             "| Closed set | " + " | ".join(
                 f"{v:.1%}" for v in final["closed"]["quarters"]) + " |",
             "| Driver AUROC (mean of 5 partitions) | " + " | ".join(
                 f"{np.mean(final['open']['auroc'][q::OUTER_FOLDS]):.3f}"
                 for q in range(OUTER_FOLDS)) + " |",
             "", "## Trip link (exp11 test; 0.5 = none)", "",
             "| | Temperature | Date |", "|---|--:|--:|"]
    for name, label in (("final", "Final"), ("start", "Starting point")):
        c = results[name]["closed"]
        lines.append(f"| {label} | {c['closeness_temperature']:.3f} "
                     f"(p={c['p_temperature']:.4f}) | "
                     f"{c['closeness_date']:.3f} (p={c['p_date']:.4f}) |")
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Score the final, starting-point and random-weight configurations."""
    data = final_features()
    drivers, positions = data["driver"], data["position"]
    start = stage1_embeddings()
    if not (np.array_equal(start["driver"], drivers)
            and np.array_equal(start["position"], positions)):
        raise ValueError("starting-point windows differ")
    names = np.unique(drivers)
    conditions = load_conditions(names)
    ranks = {c: closeness_ranks(conditions[c]) for c in ("temperature",
                                                          "date")}
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)

    def run(x: np.ndarray, components: int) -> dict:
        return {"closed": closed_set(x, drivers, positions, components,
                                     ranks),
                "open": open_set(x, drivers, positions, components,
                                 partitions)}

    results = {"final": run(data["E"], 300)}
    print("final", summary(results["final"]), flush=True)
    results["start"] = run(start["A"], 200)
    print("start", summary(results["start"]), flush=True)
    results["random"] = []
    for seed in RANDOM_SEEDS:
        results["random"].append(run(random_features(seed), 300))
        print(f"random {seed}", summary(results["random"][-1]), flush=True)
        RESULTS_JSON.write_text(json.dumps(results, indent=2))
    write_report(results)


if __name__ == "__main__":
    main()
