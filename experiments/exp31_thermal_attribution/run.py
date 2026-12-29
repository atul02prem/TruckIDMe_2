"""exp31 — what the excluded thermal family (1d) and group 1c are worth.

Arms, models and the pre-set reading are in README.md. Nothing is adopted.

Run from the repo root:
    python -u -m experiments.exp31_thermal_attribution.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import (HistGradientBoostingClassifier,
                              RandomForestClassifier)

from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  load_conditions)
from experiments.exp17_grid_10hz.build import driver_files
from experiments.exp19_grid_choice.run import windows_a
from experiments.exp21_input_view.run import SIZES
from experiments.exp22_block_token.run import windows as model_windows
from experiments.exp23_readout.run import features as final_features
from experiments.exp25_final.run import closed_set, outer_rows
from experiments.exp30_input_length.run import mean_tokens
from src.config import DATA_INTERIM, DATA_RAW
from src.features.build_windows import filename_to_driver_id
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.time_folds import OUTER_FOLDS

GROUPS = {"1d": (105, 110, 177, 412, 1136, 3241, 3242, 3246, 4360, 4363,
                 4765, 5862, 108, 168, 975, 986),
          "1c": (3721, 5466, 3031, 171, 1172)}
ARMS = {"current": (), "+ 1d": ("1d",), "+ 1c": ("1c",),
        "+ 1d + 1c": ("1d", "1c")}
WINDOW_BINS = 896
BLOCK = 0
COMPONENTS = 300
CLASSICAL_STEPS = 1024
SEED = 0
MARGIN = 0.02
CACHE_DIR = DATA_INTERIM / "exp31"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def raw_windows(group: str, steps: int, drivers: np.ndarray,
                positions: np.ndarray) -> np.ndarray:
    """Windows of one excluded group from the raw CSVs, aligned, cached.

    Args:
        group: '1d' or '1c'.
        steps: points per window.
        drivers: reference driver id per window.
        positions: reference window positions.

    Returns:
        (windows, channels, steps), row-aligned with the model windows.

    Raises:
        ValueError: on a non-finite value or a missing window.
    """
    path = CACHE_DIR / f"windows_{group}_{steps}.npz"
    if not path.exists():
        wanted = set(zip(drivers.tolist(), positions.tolist()))
        found = {}
        for csv in driver_files():
            driver = filename_to_driver_id(csv.stem)
            a, pos = windows_a(DATA_RAW / csv.name, GROUPS[group],
                               WINDOW_BINS, steps)
            for w, p in zip(a, pos):
                if (driver, p) in wanted:
                    found[(driver, p)] = w
        keys = list(zip(drivers.tolist(), positions.tolist()))
        missing = [k for k in keys if k not in found]
        if missing:
            raise ValueError(f"{group}: {len(missing)} windows missing, "
                             f"e.g. {missing[:3]}")
        X = np.asarray([found[k] for k in keys], dtype=np.float32)
        if not np.isfinite(X).all():
            raise ValueError(f"{group} {steps}: non-finite value")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, X=X)
        print(f"built {group} windows at {steps}: {X.shape}", flush=True)
    return np.load(path)["X"]


def group_features(group: str, drivers: np.ndarray,
                   positions: np.ndarray) -> np.ndarray:
    """Self-ensembled block 1 `mean_token` features of one group, cached.

    Args:
        group: '1d' or '1c'.
        drivers: reference driver id per window.
        positions: reference window positions.

    Returns:
        (windows, channels * 256 * 4).
    """
    path = CACHE_DIR / f"features_{group}.npz"
    if not path.exists():
        model = load_encoder(pick_device(), token="combined", layer=BLOCK)
        parts = []
        for steps in SIZES:
            tokens = mean_tokens(embed(model, raw_windows(
                group, steps, drivers, positions)))
            parts.append(tokens.reshape(len(tokens), -1))
        np.savez(path, E=np.concatenate(parts, axis=1))
        print(f"embedded {group}", flush=True)
    return np.load(path)["E"]


def window_stats(X: np.ndarray) -> np.ndarray:
    """Mean and standard deviation of each channel in each window.

    Args:
        X: (windows, channels, steps).

    Returns:
        (windows, channels * 2).
    """
    return np.concatenate([X.mean(axis=2), X.std(axis=2)], axis=1)


def classical_accuracy(x: np.ndarray, drivers: np.ndarray,
                       positions: np.ndarray, model) -> dict:
    """Outer-quarter accuracy of one classical model.

    Args:
        x: features.
        drivers: driver id per window.
        positions: window positions.
        model: a function returning a fresh classifier.

    Returns:
        accuracy and per-quarter accuracy.
    """
    correct, quarters = [], []
    for o in range(OUTER_FOLDS):
        train, test = outer_rows(drivers, positions, o)
        hit = model().fit(x[train], drivers[train]).predict(x[test]) \
            == drivers[test]
        correct.append(hit)
        quarters.append(float(hit.mean()))
    return {"accuracy": float(np.concatenate(correct).mean()),
            "quarters": quarters}


def reading(gain: float, link_change: float) -> str:
    """The README's pre-set reading.

    Args:
        gain: Mantis accuracy change.
        link_change: change in temperature closeness (negative = stronger).

    Returns:
        Flag and text.
    """
    if gain < MARGIN:
        return "🟢 costs nothing: no accuracy lost by excluding it"
    if link_change <= -MARGIN:
        return "🟢 empirical support: it adds identification through the trip"
    return "🟡 adds identification, not visibly via temperature: physics basis"


def write_report(results: dict) -> None:
    """Write results.md.

    Args:
        results: arm -> {"mantis", "forest", "boosting"}.
    """
    base = results["current"]
    lines = ["# exp31 — thermal attribution", "",
             "Outer quarters (exp25 protocol), 46 drivers, 1,415 windows of "
             "89.6 s. Trip link: closeness of wrong names to drive temperature "
             "and date (0.5 = none; lower = stronger).", "",
             "| Arm | Mantis | 95% interval | Temperature link | Date link | "
             "Random forest | Gradient boosting |",
             "|---|--:|--:|--:|--:|--:|--:|"]
    for arm, r in results.items():
        m = r["mantis"]
        lo, hi = m["interval"]
        lines.append(f"| {arm} | {m['accuracy']:.1%} | {lo:.1%}–{hi:.1%} | "
                     f"{m['closeness_temperature']:.3f} | "
                     f"{m['closeness_date']:.3f} | "
                     f"{r['forest']['accuracy']:.1%} | "
                     f"{r['boosting']['accuracy']:.1%} |")
    lines += ["", "## Reading (fixed in README before the run)", ""]
    for arm in ("+ 1d", "+ 1c"):
        m = results[arm]["mantis"]
        gain = m["accuracy"] - base["mantis"]["accuracy"]
        link = m["closeness_temperature"] - \
            base["mantis"]["closeness_temperature"]
        lines.append(f"- **{arm}** against current: Mantis "
                     f"{100 * gain:+.1f} points, temperature link "
                     f"{link:+.3f}, forest "
                     f"{100 * (results[arm]['forest']['accuracy'] - base['forest']['accuracy']):+.1f}, "
                     f"boosting "
                     f"{100 * (results[arm]['boosting']['accuracy'] - base['boosting']['accuracy']):+.1f} "
                     f"→ {reading(gain, link)}.")
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Build the added channels, then score every arm with every model."""
    data = final_features()
    drivers, positions = data["driver"], data["position"]
    reference = model_windows(CLASSICAL_STEPS)
    if not (np.array_equal(reference["driver"], drivers)
            and np.array_equal(reference["position"], positions)):
        raise ValueError("model windows differ from the cached features")
    mantis = {"current": data["E"]}
    stats = {"current": window_stats(reference["X"])}
    for group in GROUPS:
        mantis[group] = group_features(group, drivers, positions)
        stats[group] = window_stats(raw_windows(group, CLASSICAL_STEPS,
                                                drivers, positions))
    conditions = load_conditions(np.unique(drivers))
    ranks = {c: closeness_ranks(conditions[c]) for c in ("temperature",
                                                          "date")}
    forest = lambda: RandomForestClassifier(n_estimators=500,
                                            random_state=SEED, n_jobs=-1)
    boosting = lambda: HistGradientBoostingClassifier(random_state=SEED)
    results = {}
    for arm, groups in ARMS.items():
        x = np.concatenate([mantis["current"]] + [mantis[g] for g in groups],
                           axis=1)
        s = np.concatenate([stats["current"]] + [stats[g] for g in groups],
                           axis=1)
        results[arm] = {
            "features": [int(x.shape[1]), int(s.shape[1])],
            "mantis": closed_set(x, drivers, positions, COMPONENTS, ranks),
            "forest": classical_accuracy(s, drivers, positions, forest),
            "boosting": classical_accuracy(s, drivers, positions, boosting)}
        print(f"{arm}: Mantis {results[arm]['mantis']['accuracy']:.3f}, "
              f"forest {results[arm]['forest']['accuracy']:.3f}, boosting "
              f"{results[arm]['boosting']['accuracy']:.3f}", flush=True)
        RESULTS_JSON.write_text(json.dumps(results, indent=2))
    if abs(results["current"]["mantis"]["accuracy"] - 0.5342756183745583) > 1e-9:
        raise ValueError("current arm does not reproduce exp25's 53.4%")
    write_report(results)


if __name__ == "__main__":
    main()
