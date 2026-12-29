"""exp32 — catch22 / catch24 baselines on the exp25 protocol.

Settings, missing-value rule and the pre-set reading are in README.md.

Run from the repo root:
    python -u -m experiments.exp32_catch22_baseline.run
"""
from __future__ import annotations

import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import pycatch22
from sklearn.ensemble import RandomForestClassifier

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  load_conditions)
from experiments.exp17_grid_10hz.build import grid_channels
from experiments.exp22_block_token.run import windows
from experiments.exp25_final.run import closed_set, open_set
from experiments.exp31_thermal_attribution.run import classical_accuracy
from src.config import DATA_INTERIM
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_unknown_partitions
from src.models.time_folds import adopt, inner_scores
from src.qc.dataqc import null_report

STEPS = 1024
LEVEL_FEATURES = ("DN_mean", "DN_Spread_std")      # catch24's two additions
REFERENCE_PCA = 300
PCA_SIZES = (50, 100, 200, 400)
FOREST_SEED = 0
EXP25_RESULTS = Path("experiments/exp25_final/results.json")
CACHE = DATA_INTERIM / "exp32" / "catch24.npz"
EXP_DIR = Path(__file__).parent
QC_DIR = EXP_DIR / "qc"
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def catch24_series(series: np.ndarray) -> list[float]:
    """catch24 of one series.

    Args:
        series: one channel of one window.

    Returns:
        24 feature values (NaN where undefined).
    """
    return pycatch22.catch22_all(series.tolist(), catch24=True)["values"]


def catch24_features() -> tuple[np.ndarray, list[str], dict]:
    """catch24 for every channel of every window, cached.

    Returns:
        ((windows, channels, 24) with NaNs, feature names, window data).
    """
    data = windows(STEPS)
    names = pycatch22.catch22_all(list(range(10)), catch24=True)["names"]
    if not CACHE.exists():
        X = data["X"]
        with Pool() as pool:
            values = pool.map(catch24_series,
                              X.reshape(-1, X.shape[2]), chunksize=256)
        F = np.asarray(values, dtype=float).reshape(X.shape[0], X.shape[1],
                                                    len(names))
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        np.savez(CACHE, F=F)
        print(f"catch24: {F.shape}", flush=True)
    return np.load(CACHE)["F"], names, data


def feature_sets(F: np.ndarray, names: list[str]) -> dict[str, np.ndarray]:
    """catch22 and catch24 matrices, NaNs counted then set to 0.

    Args:
        F: (windows, channels, 24) catch24 values.
        names: feature names.

    Returns:
        {"catch22", "catch24"}: (windows, channels * k).
    """
    columns = [f"{spn}_{n}" for spn in grid_channels() for n in names]
    flat = pd.DataFrame(F.reshape(len(F), -1), columns=columns)
    null_report(flat, stage="catch24_raw", out_dir=QC_DIR)
    filled = np.nan_to_num(F, nan=0.0)
    shape = [i for i, n in enumerate(names) if n not in LEVEL_FEATURES]
    return {"catch22": filled[:, :, shape].reshape(len(F), -1),
            "catch24": filled.reshape(len(F), -1)}


def choose_pca(x: np.ndarray, drivers: np.ndarray,
               positions: np.ndarray) -> tuple[int, dict]:
    """PCA size on inner folds, the design's rule, reference 300.

    Args:
        x: features.
        drivers: driver id per window.
        positions: window positions.

    Returns:
        (chosen size, {size: (12,) inner accuracies}).
    """
    def scorer(size: int):
        def score(train, test):
            return float((lda_predictions(x, drivers, train, test,
                                          svd_solver="full",
                                          n_components=size)
                          == drivers[test]).mean())
        return score
    scores = {s: inner_scores(scorer(s), drivers, positions)
              for s in (REFERENCE_PCA, *PCA_SIZES)}
    passed = [s for s in PCA_SIZES if adopt(scores[s], scores[REFERENCE_PCA])]
    chosen = max(passed, key=lambda s: scores[s].mean(),
                 default=REFERENCE_PCA)
    return chosen, scores


def write_report(results: dict, mantis: dict) -> None:
    """Write results.md.

    Args:
        results: feature set -> results.
        mantis: exp25 summary for comparison.
    """
    lines = ["# exp32 — catch22 / catch24 baselines", "",
             "Outer quarters (exp25 protocol), the same 1,415 windows, 46 "
             "drivers. Trip link: closeness of wrong names to drive "
             "temperature (0.5 = none; lower = stronger).", "",
             "| Features | PCA (inner) | PCA + LDA | 95% interval | Random "
             "forest | Driver AUROC | Strict gate | Temperature link |",
             "|---|--:|--:|--:|--:|--:|--:|--:|"]
    for name, r in results.items():
        c, o = r["closed"], r["open"]
        lo, hi = c["interval"]
        lines.append(f"| {name} | {r['pca']} | {c['accuracy']:.1%} | "
                     f"{lo:.1%}–{hi:.1%} | {r['forest']['accuracy']:.1%} | "
                     f"{np.mean(o['auroc']):.3f} ± {np.std(o['auroc']):.3f} | "
                     f"{np.mean(o['admitted']):.1%} | "
                     f"{c['closeness_temperature']:.3f} |")
    lines.append(f"| **frozen Mantis (exp25)** | 300 | "
                 f"**{mantis['accuracy']:.1%}** | {mantis['interval']} | — | "
                 f"{mantis['auroc']:.3f} | {mantis['admitted']:.1%} | "
                 f"{mantis['closeness']:.3f} |")
    best = max(max(r["closed"]["accuracy"], r["forest"]["accuracy"])
               for r in results.values())
    gap = mantis["accuracy"] - best
    lines += ["", "## Reading (fixed in README before the run)", "",
              f"- Mantis − best baseline: **{100 * gap:+.1f} points** → "
              + ("🟢 Mantis earns its place (≥ 2 points)." if gap >= 0.02
                 else "🟡 Mantis does **not** beat the best baseline by 2 "
                      "points: report that it matches a hand-crafted "
                      "baseline."),
              f"- catch24 − catch22 (PCA + LDA): "
              f"{100 * (results['catch24']['closed']['accuracy'] - results['catch22']['closed']['accuracy']):+.1f} "
              f"points; temperature link "
              f"{results['catch24']['closed']['closeness_temperature'] - results['catch22']['closed']['closeness_temperature']:+.3f}."]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Features, PCA choice on inner folds, then the outer protocol once."""
    F, names, data = catch24_features()
    drivers, positions = data["driver"], data["position"]
    sets = feature_sets(F, names)
    conditions = load_conditions(np.unique(drivers))
    ranks = {c: closeness_ranks(conditions[c]) for c in ("temperature",
                                                          "date")}
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    forest = lambda: RandomForestClassifier(n_estimators=500,
                                            random_state=FOREST_SEED,
                                            n_jobs=-1)
    results = {}
    for name, x in sets.items():
        pca, inner = choose_pca(x, drivers, positions)
        print(f"{name}: inner PCA 300 {inner[300].mean():.3f}, chosen {pca}",
              flush=True)
        results[name] = {
            "pca": pca, "inner": {str(k): v.tolist() for k, v in inner.items()},
            "closed": closed_set(x, drivers, positions, pca, ranks),
            "open": open_set(x, drivers, positions, pca, partitions),
            "forest": classical_accuracy(x, drivers, positions, forest)}
        print(f"{name}: LDA {results[name]['closed']['accuracy']:.3f}, "
              f"forest {results[name]['forest']['accuracy']:.3f}", flush=True)
        RESULTS_JSON.write_text(json.dumps(results, indent=2))
    e25 = json.loads(EXP25_RESULTS.read_text())["final"]
    lo, hi = e25["closed"]["interval"]
    mantis = {"accuracy": e25["closed"]["accuracy"],
              "interval": f"{lo:.1%}–{hi:.1%}",
              "auroc": float(np.mean(e25["open"]["auroc"])),
              "admitted": float(np.mean(e25["open"]["admitted"])),
              "closeness": e25["closed"]["closeness_temperature"]}
    write_report(results, mantis)


if __name__ == "__main__":
    main()
