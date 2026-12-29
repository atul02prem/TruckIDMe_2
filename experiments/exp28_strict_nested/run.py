"""exp28 — the whole design procedure, run separately inside each outer fold.

Procedure, rule, checks and outer test are fixed in README.md.

Run from the repo root (after exp27, whose caches it shares):
    python -u -m experiments.exp28_strict_nested.run
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       lda_predictions,
                                                       open_scores)
from experiments.exp10_frozen_operating_point.detect_and_name import \
    driver_votes
from experiments.exp10_frozen_operating_point.strict_gate import accepted_mask
from experiments.exp23_readout.run import (LOGISTIC_C, full_pca, logistic,
                                           prototype_head, shrinkage_lda)
from experiments.exp25_final.run import outer_rows
from experiments.exp27_second_pass.run import Config, config_features
from experiments.exp27_second_pass.run import naming_inner as lda_inner
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_unknown_partitions
from src.models.time_folds import (FOLDS_NEEDED, INNER_FOLDS, MARGIN,
                                   OUTER_FOLDS, inner_scores)

PCA_LDA = "pca_lda"
READOUTS = {"shrinkage_lda": shrinkage_lda,
            **{f"logistic_C{c:g}": logistic(c) for c in LOGISTIC_C},
            "prototype": prototype_head}
WINDOW_LENGTHS = (512, 896, 1024, 1280)
SELF_ENSEMBLE = (256, 512, 768, 1024)
VIEWS = ((512,), (1024,), SELF_ENSEMBLE)
BLOCKS = range(6)
TOKENS = ("mean_token", "cls_token", "combined")
PCA_SIZES = (50, 100, 200, 300, 400)
STAGES = ("1 input", "2 window", "3 view", "4 block x token", "5 read-out",
          "5b PCA size")
MAX_PASSES = 3
FOLDS_NEEDED_PER_OUTER = 2
N_BOOTSTRAP = 10_000
EXP19_RESULTS = Path("experiments/exp19_grid_choice/results.json")
EXP27_RESULTS = Path("experiments/exp27_second_pass/results.json")
EXP25_RESULTS = Path("experiments/exp25_final/results.json")
EXP_DIR = Path(__file__).parent
CELL_DIR = EXP_DIR / "cells"
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


@dataclass(frozen=True)
class Choice(Config):
    """exp27's configuration plus the read-out."""
    readout: str = PCA_LDA

    def key(self, with_pca: bool = True) -> str:
        """exp27's key for PCA + LDA, so its cached scores are reused."""
        base = super().key(with_pca)
        return base if self.readout == PCA_LDA else f"{base}_{self.readout}"


START = Choice(sizes=(512,), pca=200)


def describe(cfg: Choice) -> str:
    """Full one-line description of a configuration.

    Args:
        cfg: configuration.

    Returns:
        e.g. 'A · 89.6 s · 256/512/768/1024 · block 1 mean_token · PCA 300 + LDA'.
    """
    readout = f"PCA {cfg.pca} + LDA" if cfg.readout == PCA_LDA \
        else cfg.readout
    return (f"{cfg.input} · {cfg.window_bins / 10:g} s · "
            f"{'/'.join(map(str, cfg.sizes))} · block {cfg.block + 1} "
            f"{cfg.token} · {readout}")


def predict(cfg: Choice, x: np.ndarray, drivers: np.ndarray,
            train: np.ndarray, test: np.ndarray) -> np.ndarray:
    """Name each test window with the configuration's read-out.

    Args:
        cfg: configuration.
        x: features.
        drivers: driver id per window.
        train: training rows.
        test: test rows.

    Returns:
        Predicted driver per test row.
    """
    if cfg.readout == PCA_LDA:
        return lda_predictions(x, drivers, train, test, svd_solver="full",
                               n_components=cfg.pca)
    a, b = full_pca(x, train, test)
    return READOUTS[cfg.readout](a, b, drivers[train])


def inner_naming(cfg: Choice) -> np.ndarray:
    """Inner accuracy on all 12 folds, cached (PCA + LDA via exp27's cache).

    Args:
        cfg: configuration.

    Returns:
        (12,) accuracies.
    """
    if cfg.readout == PCA_LDA:
        return lda_inner(cfg)
    path = CELL_DIR / f"naming_{cfg.key()}.json"
    if not path.exists():
        x, drivers, positions = config_features(cfg)

        def score(train: np.ndarray, test: np.ndarray) -> float:
            return float((predict(cfg, x, drivers, train, test)
                          == drivers[test]).mean())
        CELL_DIR.mkdir(exist_ok=True)
        path.write_text(json.dumps(
            inner_scores(score, drivers, positions).tolist()))
        print(f"  scored {describe(cfg)}", flush=True)
    return np.array(json.loads(path.read_text()))


def candidates(stage: str, c: Choice) -> list[Choice]:
    """A stage's alternatives to the current configuration.

    Args:
        stage: one of STAGES.
        c: current configuration.

    Returns:
        Configurations that differ from c on that stage's axis only.
    """
    if stage == "1 input":
        options = [replace(c, input=k) for k in ("A", "B")]
    elif stage == "2 window":
        options = [replace(c, window_bins=b) for b in WINDOW_LENGTHS]
    elif stage == "3 view":
        options = [replace(c, sizes=v) for v in VIEWS]
    elif stage == "4 block x token":
        options = [replace(c, block=b, token=t) for b in BLOCKS
                   for t in TOKENS]
    elif stage == "5 read-out":
        options = [replace(c, readout=r) for r in (PCA_LDA, *READOUTS)]
    elif c.readout == PCA_LDA:
        options = [replace(c, pca=k) for k in PCA_SIZES]
    else:
        options = []
    return [o for o in options if o != c]


def run_procedure(folds: slice, needed: int) -> tuple[Choice, list[dict],
                                                      bool]:
    """Stages 1 → 5b, repeated until a pass changes nothing (at most 3).

    Args:
        folds: which of the 12 inner folds the rule may see.
        needed: folds the winner must be better in.

    Returns:
        (final configuration, decision history, converged).
    """
    current, history, converged = START, [], False
    for n_pass in range(1, MAX_PASSES + 1):
        changed = False
        for stage in STAGES:
            reference = inner_naming(current)[folds]
            best, best_mean = None, -np.inf
            for cfg in candidates(stage, current):
                scores = inner_naming(cfg)[folds]
                gain = scores - reference
                if (gain.mean() >= MARGIN and (gain > 0).sum() >= needed
                        and scores.mean() > best_mean):
                    best, best_mean = cfg, scores.mean()
            history.append({"pass": n_pass, "stage": stage,
                            "from": describe(current),
                            "to": describe(best or current),
                            "changed": best is not None})
            if best is not None:
                current, changed = best, True
        if not changed:
            converged = True
            break
    return current, history, converged


def check_start() -> None:
    """The rebuilt starting point and option B must reproduce exp19.

    Raises:
        ValueError: if either differs by more than one window per fold.
    """
    saved = json.loads(EXP19_RESULTS.read_text())["scores"]
    for kind in ("A", "B"):
        got = inner_naming(replace(START, input=kind))
        gap = np.abs(got - np.array(saved[kind])).max()
        # exp19 read `mean_token` directly, exp27 splits it from `combined`:
        # float noise may flip a single window, never more.
        if gap > 0.004:
            raise ValueError(f"option {kind} differs from exp19 by {gap:.4f}")
        print(f"check 1: option {kind} reproduces exp19 (max gap {gap:.4f})",
              flush=True)


def check_pooled() -> Choice:
    """The pooled procedure must reach exp27's final configuration.

    Returns:
        The pooled configuration.

    Raises:
        ValueError: if it does not.
    """
    pooled, _, _ = run_procedure(slice(0, OUTER_FOLDS * INNER_FOLDS),
                                 FOLDS_NEEDED)
    saved = json.loads(EXP27_RESULTS.read_text())["final"]
    expected = Choice(**{**saved, "sizes": tuple(saved["sizes"])})
    if pooled != expected:
        raise ValueError(f"pooled procedure reached {describe(pooled)}, "
                         f"exp27 reached {describe(expected)}")
    print(f"check 2: pooled procedure reaches {describe(pooled)}", flush=True)
    return pooled


def outer_test(cfg: Choice, outer: int, partitions: list) -> dict:
    """Closed and open set on one outer quarter with one configuration.

    Args:
        cfg: configuration.
        outer: test quarter.
        partitions: (enrolled, stranger) driver ids.

    Returns:
        {"actual", "predicted", "auroc", "admitted", "admitted_and_named"}.
    """
    x, drivers, positions = config_features(cfg)
    train, test = outer_rows(drivers, positions, outer)
    out = {"actual": drivers[test].tolist(),
           "predicted": predict(cfg, x, drivers, train, test).tolist(),
           "auroc": [], "admitted": [], "admitted_and_named": []}
    for known, unknown in partitions:
        enrolled, inside = outer_rows(drivers, positions, outer, known)
        _, outside = outer_rows(drivers, positions, outer, unknown)
        query = np.concatenate([inside, outside])
        ids, medians = driver_medians(
            open_scores(x, drivers, enrolled, query), drivers[query])
        stranger = np.isin(ids, unknown)
        admitted = accepted_mask(medians[~stranger], medians[stranger], 0)
        votes = driver_votes(predict(cfg, x, drivers, enrolled, inside),
                             drivers[inside], ids[~stranger])
        out["auroc"].append(float(roc_auc_score(stranger, medians)))
        out["admitted"].append(float(admitted.mean()))
        out["admitted_and_named"].append(
            float((admitted & (votes == ids[~stranger])).mean()))
    return out


def summarise(tests: list[dict]) -> dict:
    """Pool four quarters' results.

    Args:
        tests: one outer_test result per quarter.

    Returns:
        accuracy, its driver-resampled interval, per-quarter accuracy and
        open-set means.
    """
    actual = np.concatenate([t["actual"] for t in tests])
    correct = actual == np.concatenate([t["predicted"] for t in tests])
    names = np.unique(actual)
    per_driver = np.array([[correct[actual == n].sum(), (actual == n).sum()]
                           for n in names])
    picks = np.random.default_rng(SEED).integers(
        len(names), size=(N_BOOTSTRAP, len(names)))
    samples = per_driver[picks, 0].sum(1) / per_driver[picks, 1].sum(1)
    auroc = [a for t in tests for a in t["auroc"]]
    return {"accuracy": float(correct.mean()),
            "interval": np.percentile(samples, [2.5, 97.5]).tolist(),
            "quarters": [float((np.array(t["actual"]) == np.array(
                t["predicted"])).mean()) for t in tests],
            "auroc": float(np.mean(auroc)), "auroc_sd": float(np.std(auroc)),
            "admitted": float(np.mean([a for t in tests
                                       for a in t["admitted"]])),
            "both": float(np.mean([a for t in tests
                                   for a in t["admitted_and_named"]]))}


def write_report(folds: list[dict], nested: dict, pooled: dict,
                 pooled_cfg: Choice) -> None:
    """Write results.md.

    Args:
        folds: per outer fold: config, history, converged.
        nested: summary of the strictly nested run.
        pooled: summary of the pooled configuration, same outer test.
        pooled_cfg: the pooled configuration.
    """
    lo, hi = nested["interval"]
    plo, phi = pooled["interval"]
    lines = ["# exp28 — strictly nested results", "",
             "Each outer fold ran the whole procedure on its own 3 inner folds "
             "(+2 points, 2 of 3), then tested its winner on its quarter.", "",
             "## Headline", "",
             "| | Strictly nested (this run) | Pooled choice (exp25 protocol) |",
             "|---|--:|--:|",
             f"| Closed set, 46-way | **{nested['accuracy']:.1%}** "
             f"({lo:.1%}–{hi:.1%}) | {pooled['accuracy']:.1%} "
             f"({plo:.1%}–{phi:.1%}) |",
             f"| Driver AUROC | **{nested['auroc']:.3f}** ± "
             f"{nested['auroc_sd']:.3f} | {pooled['auroc']:.3f} ± "
             f"{pooled['auroc_sd']:.3f} |",
             f"| Strict gate, admitted | {nested['admitted']:.1%} | "
             f"{pooled['admitted']:.1%} |",
             f"| Admitted and named | {nested['both']:.1%} | "
             f"{pooled['both']:.1%} |", "",
             f"Pooled configuration: {describe(pooled_cfg)}.", "",
             "## Each outer fold's own configuration", "",
             "| Test quarter | Configuration chosen on its inner folds | "
             "Passes | Converged | Quarter accuracy (nested / pooled) |",
             "|--:|---|--:|:-:|--:|"]
    for o, f in enumerate(folds):
        passes = max(h["pass"] for h in f["history"])
        lines.append(f"| Q{o + 1} | {f['describe']} | {passes} | "
                     f"{'🟢' if f['converged'] else '🟡'} | "
                     f"{nested['quarters'][o]:.1%} / "
                     f"{pooled['quarters'][o]:.1%} |")
    lines += ["", "## Decisions, per outer fold", ""]
    for o, f in enumerate(folds):
        changes = [f"pass {h['pass']} stage {h['stage']} → {h['to']}"
                   for h in f["history"] if h["changed"]]
        lines.append(f"**Q{o + 1}:** " + ("; ".join(changes) if changes
                                          else "no stage passed the rule; "
                                          "the starting point was kept") + ".")
        lines.append("")
    lines.append("🟡 A second look at the outer quarters, for an honest "
                 "estimate of the procedure; nothing is chosen on it.")
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Checks, then the per-fold procedure, then the outer test."""
    check_start()
    pooled_cfg = check_pooled()
    drivers = config_features(START)[1]
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    pooled_tests = [outer_test(pooled_cfg, o, partitions)
                    for o in range(OUTER_FOLDS)]
    pooled = summarise(pooled_tests)
    if pooled_cfg == replace(START, sizes=SELF_ENSEMBLE, pca=300):
        exp25 = json.loads(EXP25_RESULTS.read_text())["final"]
        if abs(pooled["accuracy"] - exp25["closed"]["accuracy"]) > 1e-9 or \
                abs(pooled["auroc"] - np.mean(exp25["open"]["auroc"])) > 1e-9:
            raise ValueError("outer test does not reproduce exp25")
        print("check 3: outer test reproduces exp25", flush=True)

    folds, nested_tests = [], []
    for o in range(OUTER_FOLDS):
        cfg, history, converged = run_procedure(
            slice(INNER_FOLDS * o, INNER_FOLDS * (o + 1)),
            FOLDS_NEEDED_PER_OUTER)
        print(f"Q{o + 1}: {describe(cfg)} (converged {converged})",
              flush=True)
        folds.append({"config": asdict(cfg), "describe": describe(cfg),
                      "history": history, "converged": converged})
        nested_tests.append(outer_test(cfg, o, partitions))
        RESULTS_JSON.write_text(json.dumps({"folds": folds}, indent=2))
    nested = summarise(nested_tests)
    RESULTS_JSON.write_text(json.dumps(
        {"folds": folds, "nested": nested, "pooled": pooled,
         "pooled_config": asdict(pooled_cfg)}, indent=2))
    write_report(folds, nested, pooled, pooled_cfg)


if __name__ == "__main__":
    main()
