"""exp29 — PCA 300 + Ledoit-Wolf LDA, and shrinkage chosen by accuracy.

Options, rule and checks are fixed in README.md. Inner folds only for the
choice; the outer quarters are read once, and only if an option passes.

Run from the repo root:
    python -u -m experiments.exp29_shrinkage_readout.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.covariance import ledoit_wolf_shrinkage
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.preprocessing import StandardScaler

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp23_readout.run import (features, full_pca, nearest_mean,
                                           shrinkage_lda)
from experiments.exp25_final.run import outer_rows
from src.models.open_set import SEED
from src.models.time_folds import (INNER_FOLDS, OUTER_FOLDS, adopt,
                                   fold_rows, inner_split)

COMPONENTS = 300
ALPHAS = (0.001, 0.01, 0.05, 0.1, 0.2, 0.4, 0.7)
REFERENCE = "PCA 300 + LDA (reference)"
PCA_LW = "PCA 300 + Ledoit-Wolf"
FULL_LW = "all + Ledoit-Wolf (exp23 check)"
N_BOOTSTRAP = 10_000
EXP23_RESULTS = Path("experiments/exp23_readout/results.json")
EXP24_RESULTS = Path("experiments/exp24_pca_size/results.json")
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def alpha_name(alpha: float) -> str:
    """Option name for a fixed shrinkage."""
    return f"all + α = {alpha:g}"


def fixed_shrinkage_lda(a: np.ndarray, b: np.ndarray, y: np.ndarray,
                        alpha: float) -> np.ndarray:
    """LDA with a fixed shrinkage, nearest driver mean in its space.

    Args:
        a: training rows.
        b: test rows.
        y: training labels.
        alpha: shrinkage, 0 (none) to 1 (identity only).

    Returns:
        Predicted driver per test row.
    """
    lda = LinearDiscriminantAnalysis(solver="eigen", shrinkage=alpha).fit(a, y)
    return nearest_mean(lda.transform(a), y, lda.transform(b))


def ledoit_wolf_alpha(a: np.ndarray, y: np.ndarray) -> float:
    """The shrinkage Ledoit-Wolf picks, averaged over drivers.

    sklearn's `shrinkage="auto"` standardises each driver's rows and applies
    Ledoit-Wolf per driver; this reproduces that choice for the report.

    Args:
        a: training rows.
        y: training labels.

    Returns:
        Mean shrinkage over drivers.
    """
    return float(np.mean([ledoit_wolf_shrinkage(
        StandardScaler().fit_transform(a[y == d])) for d in np.unique(y)]))


def predict_all(x: np.ndarray, drivers: np.ndarray, train: np.ndarray,
                test: np.ndarray) -> tuple[dict[str, np.ndarray], dict]:
    """Every option's predictions on one split, sharing one full PCA.

    Args:
        x: features.
        drivers: driver id per window.
        train: training rows.
        test: test rows.

    Returns:
        ({option: predicted driver per test row},
         {"pca300", "all"}: Ledoit-Wolf's own shrinkage).
    """
    y = drivers[train]
    a, b = full_pca(x, train, test)
    # Exact PCA is nested: the first 300 axes of the full rotation are PCA(300).
    top_a, top_b = a[:, :COMPONENTS], b[:, :COMPONENTS]
    predicted = {REFERENCE: lda_predictions(x, drivers, train, test,
                                            svd_solver="full",
                                            n_components=COMPONENTS),
                 PCA_LW: shrinkage_lda(top_a, top_b, y),
                 FULL_LW: shrinkage_lda(a, b, y)}
    for alpha in ALPHAS:
        predicted[alpha_name(alpha)] = fixed_shrinkage_lda(a, b, y, alpha)
    chosen = {"pca300": ledoit_wolf_alpha(top_a, y),
              "all": ledoit_wolf_alpha(a, y)}
    return predicted, chosen


def inner_results(x: np.ndarray, drivers: np.ndarray,
                  positions: np.ndarray) -> tuple[dict, dict]:
    """Inner accuracy of every option on the 12 folds.

    Args:
        x: features.
        drivers: driver id per window.
        positions: window positions.

    Returns:
        ({option: (12,) accuracies}, {space: (12,) Ledoit-Wolf shrinkage}).
    """
    scores, alphas = {}, {"pca300": [], "all": []}
    for o in range(OUTER_FOLDS):
        for i in range(INNER_FOLDS):
            train, test = fold_rows(drivers, positions,
                                    lambda n, o=o, i=i: inner_split(n, o, i))
            predicted, chosen = predict_all(x, drivers, train, test)
            for option, p in predicted.items():
                scores.setdefault(option, []).append(
                    float((p == drivers[test]).mean()))
            for space, value in chosen.items():
                alphas[space].append(value)
            print(f"outer {o} inner {i}: reference "
                  f"{scores[REFERENCE][-1]:.3f}, {PCA_LW} "
                  f"{scores[PCA_LW][-1]:.3f}", flush=True)
    return ({k: np.array(v) for k, v in scores.items()},
            {k: np.array(v) for k, v in alphas.items()})


def check_reproduction(scores: dict[str, np.ndarray]) -> None:
    """Reference and exp23's arm must reproduce their earlier scores.

    Args:
        scores: inner scores per option.

    Raises:
        ValueError: if either differs.
    """
    expected = {
        REFERENCE: json.loads(EXP24_RESULTS.read_text())["scores"]["300"],
        FULL_LW: json.loads(EXP23_RESULTS.read_text())["Shrinkage LDA"]}
    for option, values in expected.items():
        if not np.allclose(scores[option], values, atol=1e-9):
            raise ValueError(f"{option} does not reproduce its earlier scores")
    print("checks: reference = exp24 PCA 300, exp23 shrinkage reproduced",
          flush=True)


def outer_accuracy(x: np.ndarray, drivers: np.ndarray, positions: np.ndarray,
                   option: str) -> dict:
    """Closed-set accuracy of one option on the outer quarters.

    Args:
        x: features.
        drivers: driver id per window.
        positions: window positions.
        option: option name.

    Returns:
        accuracy, driver-resampled 95% interval, per-quarter accuracy.
    """
    actual, correct, quarters = [], [], []
    for o in range(OUTER_FOLDS):
        train, test = outer_rows(drivers, positions, o)
        predicted, _ = predict_all(x, drivers, train, test)
        hit = predicted[option] == drivers[test]
        actual.append(drivers[test])
        correct.append(hit)
        quarters.append(float(hit.mean()))
    actual, correct = np.concatenate(actual), np.concatenate(correct)
    names = np.unique(actual)
    per_driver = np.array([[correct[actual == n].sum(), (actual == n).sum()]
                           for n in names])
    picks = np.random.default_rng(SEED).integers(
        len(names), size=(N_BOOTSTRAP, len(names)))
    samples = per_driver[picks, 0].sum(1) / per_driver[picks, 1].sum(1)
    return {"accuracy": float(correct.mean()), "quarters": quarters,
            "interval": np.percentile(samples, [2.5, 97.5]).tolist()}


def write_report(scores: dict, alphas: dict, chosen: str, passed: list,
                 outer: dict | None) -> None:
    """Write results.md.

    Args:
        scores: inner scores per option.
        alphas: Ledoit-Wolf's own shrinkage per space.
        chosen: the rule's choice.
        passed: options that met the rule.
        outer: outer result of the chosen option, or None.
    """
    ref = scores[REFERENCE]
    lines = ["# exp29 — shrinkage read-outs", "",
             "Final features (1,415 × 50,176), inner folds pooled. Rule: "
             "≥ +2 points and better in ≥ 8 of 12 folds.", "",
             "| Read-out | Inner accuracy, mean (range) | vs reference | "
             "Folds higher | Meets rule |", "|---|--:|--:|--:|:-:|"]
    for option, s in scores.items():
        gain = s - ref
        mark = "reference" if option == REFERENCE else \
            ("check" if option == FULL_LW else
             ("🟢" if option in passed else "🟡"))
        lines.append(f"| {option} | {s.mean():.1%} ({s.min():.1%} to "
                     f"{s.max():.1%}) | {100 * gain.mean():+.1f} | "
                     f"{(gain > 0).sum()} of 12 | {mark} |")
    lines += ["", "**Ledoit–Wolf's own shrinkage** (mean over drivers and "
              f"folds): α = {alphas['pca300'].mean():.3f} after PCA 300, "
              f"α = {alphas['all'].mean():.3f} with all directions.", "",
              "**Rule:** " + ("reference kept (PCA 300 + LDA)." if chosen ==
                              REFERENCE else f"**{chosen}**.")]
    if outer:
        lo, hi = outer["interval"]
        lines += ["", "## Outer quarters (follow-up, read once)", "",
                  f"{chosen}: **{outer['accuracy']:.1%}** ({lo:.1%}–{hi:.1%}); "
                  "by quarter " + " / ".join(f"{q:.1%}" for q in
                                            outer["quarters"])
                  + ". exp25: 53.4%."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Choose on inner folds; read the outer quarters only if needed."""
    data = features()
    x, drivers, positions = data["E"], data["driver"], data["position"]
    scores, alphas = inner_results(x, drivers, positions)
    check_reproduction(scores)
    candidates = [o for o in scores if o not in (REFERENCE, FULL_LW)]
    passed = [o for o in candidates if adopt(scores[o], scores[REFERENCE])]
    chosen = max(passed, key=lambda o: scores[o].mean(), default=REFERENCE)
    outer = None if chosen == REFERENCE else \
        outer_accuracy(x, drivers, positions, chosen)
    RESULTS_JSON.write_text(json.dumps(
        {"scores": {k: v.tolist() for k, v in scores.items()},
         "ledoit_wolf_alpha": {k: v.tolist() for k, v in alphas.items()},
         "passed": passed, "chosen": chosen, "outer": outer}, indent=2))
    write_report(scores, alphas, chosen, passed, outer)


if __name__ == "__main__":
    main()
