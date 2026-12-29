"""exp26 — does a PCA cut before LDA help the stranger score?

Options, rule and protocol are fixed in README.md. The choice uses inner folds
only; the outer quarters are read once afterwards.

Run from the repo root:
    python -u -m experiments.exp26_stranger_pca.run
"""
from __future__ import annotations

import json
from functools import partial
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       open_scores)
from experiments.exp10_frozen_operating_point.strict_gate import accepted_mask
from experiments.exp23_readout.run import features, full_pca
from experiments.exp25_final.run import open_set
from src.models.open_set import (N_PARTITIONS, N_UNKNOWN, PRE_REGISTERED,
                                 SEED, project, prototype_scores,
                                 transform_rows)
from src.models.splits import known_unknown_partitions
from src.models.time_folds import (INNER_FOLDS, OUTER_FOLDS, adopt,
                                   fold_rows, inner_split)

SIZES = (50, 100, 200, 300, 400)
REFERENCE = "reference"
NAMING_COMPONENTS = 300                 # exp24, unchanged
EXP25_AUROC = 0.7019444444444445       # exp25 results.json, final open set
REPRODUCTION_TOLERANCE = 1e-9
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def subset_rows(drivers: np.ndarray, positions: np.ndarray,
                chosen: np.ndarray, splitter) -> tuple[np.ndarray, np.ndarray]:
    """Training and test rows of a per-drive split, for some drivers only.

    Args:
        drivers: driver id per window.
        positions: window position within its drive.
        chosen: driver ids to include.
        splitter: maps a drive's window count to (train, test) positions.

    Returns:
        (training rows, test rows) into the window arrays.
    """
    rows = np.flatnonzero(np.isin(drivers, chosen))
    train, test = fold_rows(drivers[rows], positions[rows], splitter)
    return rows[train], rows[test]


def scores_after_pca(a: np.ndarray, b: np.ndarray, train_drivers: np.ndarray,
                     components: int) -> np.ndarray:
    """The pre-registered recipe on the first `components` principal axes.

    Args:
        a: training rows, standardised and PCA-rotated (all components).
        b: query rows, in the same space.
        train_drivers: driver id per training row.
        components: principal components kept.

    Returns:
        Strangeness per query row.
    """
    projection, transform, prototype, rule = PRE_REGISTERED
    # Exact PCA is nested: the first k axes of the full rotation are PCA(k).
    p_train, p_query = project(a[:, :components], b[:, :components],
                               train_drivers, projection)
    t_train, t_query = transform_rows(p_train, p_query, transform)
    return prototype_scores(t_train, train_drivers, t_query, prototype)[rule]


def pca_stranger_score(x: np.ndarray, drivers: np.ndarray, train: np.ndarray,
                       query: np.ndarray, components: int) -> np.ndarray:
    """Stranger score with a PCA cut, in exp25's `open_set` signature.

    Args:
        x: features.
        drivers: driver id per window.
        train: enrolled training rows.
        query: rows to score.
        components: principal components kept.

    Returns:
        Strangeness per query row.
    """
    a, b = full_pca(x, train, query)
    return scores_after_pca(a, b, drivers[train], components)


def fold_metrics(scores: np.ndarray, query_drivers: np.ndarray,
                 strangers: np.ndarray) -> tuple[float, float]:
    """Driver AUROC and strict-gate admission from window scores.

    Args:
        scores: strangeness per query window.
        query_drivers: driver id per query window.
        strangers: stranger driver ids.

    Returns:
        (AUROC, share of enrolled drivers admitted with no stranger in).
    """
    ids, medians = driver_medians(scores, query_drivers)
    is_stranger = np.isin(ids, strangers)
    admitted = accepted_mask(medians[~is_stranger], medians[is_stranger], 0)
    return (float(roc_auc_score(is_stranger, medians)),
            float(admitted.mean()))


def inner_results(x: np.ndarray, drivers: np.ndarray, positions: np.ndarray,
                  partitions: list) -> dict[str, dict[str, np.ndarray]]:
    """Every option's AUROC and gate on the 12 inner folds, partition-averaged.

    Args:
        x: features.
        drivers: driver id per window.
        positions: window positions.
        partitions: (enrolled, stranger) driver ids.

    Returns:
        {option: {"auroc": (12,), "admitted": (12,)}}.
    """
    options = [REFERENCE] + [str(k) for k in SIZES]
    auroc = {o: np.zeros((len(partitions), OUTER_FOLDS * INNER_FOLDS))
             for o in options}
    admitted = {o: np.zeros_like(auroc[o]) for o in options}
    for p, (known, unknown) in enumerate(partitions):
        for o in range(OUTER_FOLDS):
            for i in range(INNER_FOLDS):
                splitter = lambda n, o=o, i=i: inner_split(n, o, i)
                train, inside = subset_rows(drivers, positions, known,
                                            splitter)
                _, outside = subset_rows(drivers, positions, unknown,
                                         splitter)
                query = np.concatenate([inside, outside])
                fold = o * INNER_FOLDS + i
                window_scores = {REFERENCE: open_scores(x, drivers, train,
                                                        query)}
                a, b = full_pca(x, train, query)
                for k in SIZES:
                    window_scores[str(k)] = scores_after_pca(
                        a, b, drivers[train], min(k, a.shape[1]))
                for option, s in window_scores.items():
                    auroc[option][p, fold], admitted[option][p, fold] = \
                        fold_metrics(s, drivers[query], unknown)
            print(f"partition {p + 1}, outer {o}: reference "
                  f"{auroc[REFERENCE][p, o * INNER_FOLDS:(o + 1) * INNER_FOLDS].mean():.3f}, "
                  f"PCA 300 {auroc['300'][p, o * INNER_FOLDS:(o + 1) * INNER_FOLDS].mean():.3f}",
                  flush=True)
    return {o: {"auroc": auroc[o].mean(axis=0),
                "admitted": admitted[o].mean(axis=0)} for o in options}


def choose(inner: dict[str, dict[str, np.ndarray]]) -> tuple[str, list[str]]:
    """Apply the README's rule.

    Args:
        inner: inner-fold results per option.

    Returns:
        (chosen option, options that met the rule).
    """
    ref = inner[REFERENCE]["auroc"]
    passed = [o for o in inner if o != REFERENCE
              and adopt(inner[o]["auroc"], ref)]
    chosen = max(passed, key=lambda o: inner[o]["auroc"].mean()) if passed \
        else REFERENCE
    return chosen, passed


def outer_summary(result: dict) -> dict:
    """Mean and spread of exp25-style open-set results.

    Args:
        result: {"auroc", "admitted", "admitted_and_named"}, 20 values each.

    Returns:
        Flat numbers.
    """
    return {"auroc": float(np.mean(result["auroc"])),
            "auroc_sd": float(np.std(result["auroc"])),
            "admitted": float(np.mean(result["admitted"])),
            "both": float(np.mean(result["admitted_and_named"]))}


def write_report(inner: dict, chosen: str, passed: list[str],
                 outer: dict) -> None:
    """Write results.md.

    Args:
        inner: inner-fold results per option.
        chosen: the rule's choice.
        passed: options that met the rule.
        outer: {option: outer summary}.
    """
    ref = inner[REFERENCE]["auroc"]
    lines = ["# exp26 — PCA size in the stranger recipe", "",
             "Inner folds, 5 partitions (36 enrolled / 10 strangers) averaged "
             "per fold. Rule: ≥ +0.02 AUROC and better in ≥ 8 of 12 folds.",
             "", "## Inner folds (the choice)", "",
             "| Stranger recipe | Inner AUROC, mean (range) | vs reference | "
             "Folds higher | Inner strict gate, admitted | Meets rule |",
             "|---|--:|--:|--:|--:|:-:|"]
    for option, r in inner.items():
        gain = r["auroc"] - ref
        label = "no PCA (reference)" if option == REFERENCE \
            else f"PCA {option}"
        mark = "reference" if option == REFERENCE else \
            ("🟢" if option in passed else "🟡")
        lines.append(
            f"| {label} | {r['auroc'].mean():.3f} ({r['auroc'].min():.3f} "
            f"to {r['auroc'].max():.3f}) | {gain.mean():+.3f} | "
            f"{(gain > 0).sum()} of 12 | {r['admitted'].mean():.1%} | "
            f"{mark} |")
    lines += ["", f"**Rule:** "
              + ("reference kept (no PCA)." if chosen == REFERENCE
                 else f"PCA **{chosen}**."), "",
              "## Outer quarters (read once, after the choice)", "",
              "| Stranger recipe | Driver AUROC | Strict gate, admitted | "
              "Admitted and named |", "|---|--:|--:|--:|"]
    for option, s in outer.items():
        label = "no PCA (reference, reproduces exp25)" \
            if option == REFERENCE else f"PCA {option}"
        lines.append(f"| {label} | {s['auroc']:.3f} ± {s['auroc_sd']:.3f} | "
                     f"{s['admitted']:.1%} | {s['both']:.1%} |")
    lines += ["", "🟡 Asked after exp25 read the outer quarters: report next "
              "to exp25's 0.702, as a follow-up."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Choose on inner folds, then read the outer quarters once."""
    data = features()
    x, drivers, positions = data["E"], data["driver"], data["position"]
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    inner = inner_results(x, drivers, positions, partitions)
    chosen, passed = choose(inner)
    print(f"chosen: {chosen} (passed: {passed})", flush=True)

    outer = {REFERENCE: outer_summary(open_set(
        x, drivers, positions, NAMING_COMPONENTS, partitions))}
    if abs(outer[REFERENCE]["auroc"] - EXP25_AUROC) > REPRODUCTION_TOLERANCE:
        raise ValueError(f"reference AUROC {outer[REFERENCE]['auroc']:.4f} "
                         f"does not reproduce exp25's {EXP25_AUROC}")
    if chosen != REFERENCE:
        outer[chosen] = outer_summary(open_set(
            x, drivers, positions, NAMING_COMPONENTS, partitions,
            stranger_score=partial(pca_stranger_score,
                                   components=int(chosen))))
    RESULTS_JSON.write_text(json.dumps(
        {"inner": {o: {m: v.tolist() for m, v in r.items()}
                   for o, r in inner.items()},
         "chosen": chosen, "passed": passed, "outer": outer}, indent=2))
    write_report(inner, chosen, passed, outer)


if __name__ == "__main__":
    main()
