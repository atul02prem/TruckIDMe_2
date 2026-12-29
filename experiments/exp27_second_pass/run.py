"""exp27 — second pass over design_space_v3, under the final settings.

Stages, rule and stopping rule are fixed in README.md. Inner folds only.

Run from the repo root:
    python -u -m experiments.exp27_second_pass.run
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling.round3 import (lda_predictions,
                                                       open_scores)
from experiments.exp17_grid_10hz.build import driver_files, grid_channels
from experiments.exp19_grid_choice.run import windows_a, windows_b
from experiments.exp22_block_token.run import split_tokens
from experiments.exp22_block_token.run import windows as exp22_windows
from experiments.exp26_stranger_pca.run import fold_metrics, subset_rows
from src.config import DATA_INTERIM
from src.features.build_windows import filename_to_driver_id
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_unknown_partitions
from src.models.time_folds import (INNER_FOLDS, OUTER_FOLDS, adopt,
                                   inner_scores, inner_split)

FINAL_WINDOW_BINS = 896
WINDOW_LENGTHS = (512, 1024, 1280)          # 51.2 / 102.4 / 128 s
SINGLE_VIEWS = ((512,), (1024,))
BLOCKS = range(6)                           # 0-based; block 1 = index 0
TOKENS = ("mean_token", "cls_token", "combined")
PCA_SIZES = (50, 100, 200, 400)
EXP23_FEATURES = DATA_INTERIM / "exp23" / "features.npz"
EXP24_RESULTS = Path("experiments/exp24_pca_size/results.json")
CACHE_DIR = DATA_INTERIM / "exp27"
EXP_DIR = Path(__file__).parent
CELL_DIR = EXP_DIR / "cells"
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


@dataclass(frozen=True)
class Config:
    """One point in the design space."""
    input: str = "A"
    window_bins: int = FINAL_WINDOW_BINS
    sizes: tuple[int, ...] = (256, 512, 768, 1024)
    block: int = 0
    token: str = "mean_token"
    pca: int = 300

    def key(self, with_pca: bool = True) -> str:
        """File-name key; the stranger recipe does not use the PCA size."""
        base = (f"{self.input}_{self.window_bins}_"
                f"{'-'.join(map(str, self.sizes))}_b{self.block + 1}_"
                f"{self.token}")
        return f"{base}_p{self.pca}" if with_pca else base


FINAL = Config()


def label(cfg: Config) -> str:
    """Human-readable difference from the first pass's final configuration.

    Args:
        cfg: a configuration.

    Returns:
        e.g. 'window 102.4 s' or 'block 2 cls_token'.
    """
    parts = []
    if cfg.input != FINAL.input:
        parts.append(f"input {cfg.input} (10 Hz grid)")
    if cfg.window_bins != FINAL.window_bins:
        parts.append(f"window {cfg.window_bins / 10:g} s")
    if cfg.sizes != FINAL.sizes:
        parts.append(f"view {'/'.join(map(str, cfg.sizes))}")
    if (cfg.block, cfg.token) != (FINAL.block, FINAL.token):
        parts.append(f"block {cfg.block + 1} {cfg.token}")
    if cfg.pca != FINAL.pca:
        parts.append(f"PCA {cfg.pca}")
    return ", ".join(parts) or "first-pass final"


def build_windows(kind: str, window_bins: int, steps: int
                  ) -> dict[str, np.ndarray]:
    """Windows for one input option, length and size, cached.

    Args:
        kind: 'A' (native samples) or 'B' (10 Hz grid).
        window_bins: window length in 100 ms bins.
        steps: points per window.

    Returns:
        {"X", "driver", "position"}.

    Raises:
        ValueError: if a window holds a non-finite value.
    """
    if kind == "A" and window_bins == FINAL_WINDOW_BINS:
        return exp22_windows(steps)
    path = CACHE_DIR / f"windows_{kind}_{window_bins}_{steps}.npz"
    if not path.exists():
        X, drivers, positions = [], [], []
        for csv in driver_files():
            driver = filename_to_driver_id(csv.stem)
            a, pos = windows_a(csv, grid_channels(), window_bins, steps)
            X += a if kind == "A" else windows_b(driver, pos, window_bins,
                                                 steps)
            drivers += [driver] * len(pos)
            positions += pos
        X = np.asarray(X, dtype=np.float32)
        if not np.isfinite(X).all():
            raise ValueError(f"{kind} {window_bins} {steps}: non-finite value")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, X=X, driver=np.asarray(drivers),
                 position=np.asarray(positions))
        print(f"built windows {kind} {window_bins} {steps}: {X.shape}",
              flush=True)
    saved = np.load(path)
    return {k: saved[k] for k in ("X", "driver", "position")}


def block_embeddings(kind: str, window_bins: int, steps: int, block: int
                     ) -> dict[str, np.ndarray]:
    """Frozen `combined` embeddings of one block, cached.

    Args:
        kind: input option.
        window_bins: window length in bins.
        steps: points per window.
        block: 0-based read-out block.

    Returns:
        {"E": (windows, channels * 512), "driver", "position"}.
    """
    path = CACHE_DIR / f"emb_{kind}_{window_bins}_{steps}_b{block + 1}.npz"
    if not path.exists():
        windows = build_windows(kind, window_bins, steps)
        model = load_encoder(pick_device(), token="combined", layer=block)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(path, E=embed(model, windows["X"]),
                 driver=windows["driver"], position=windows["position"])
        print(f"embedded {kind} {window_bins} {steps} block {block + 1}",
              flush=True)
    saved = np.load(path)
    return {k: saved[k] for k in ("E", "driver", "position")}


def config_features(cfg: Config) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Self-ensembled features of one configuration.

    Args:
        cfg: configuration.

    Returns:
        (features, driver per window, position per window).

    Raises:
        ValueError: if the sizes do not share the same windows.
    """
    parts = [block_embeddings(cfg.input, cfg.window_bins, s, cfg.block)
             for s in cfg.sizes]
    for p in parts[1:]:
        if not (np.array_equal(p["driver"], parts[0]["driver"])
                and np.array_equal(p["position"], parts[0]["position"])):
            raise ValueError(f"{cfg}: sizes hold different windows")
    x = np.concatenate([split_tokens(p["E"])[cfg.token] for p in parts],
                       axis=1)
    return x, parts[0]["driver"], parts[0]["position"]


def naming_inner(cfg: Config) -> np.ndarray:
    """Inner accuracy on the 12 folds, cached.

    Args:
        cfg: configuration.

    Returns:
        (12,) accuracies.
    """
    path = CELL_DIR / f"naming_{cfg.key()}.json"
    if not path.exists():
        x, drivers, positions = config_features(cfg)

        def score(train: np.ndarray, test: np.ndarray) -> float:
            predicted = lda_predictions(x, drivers, train, test,
                                        svd_solver="full",
                                        n_components=cfg.pca)
            return float((predicted == drivers[test]).mean())
        CELL_DIR.mkdir(exist_ok=True)
        path.write_text(json.dumps(
            inner_scores(score, drivers, positions).tolist()))
    return np.array(json.loads(path.read_text()))


def stranger_inner(cfg: Config) -> np.ndarray:
    """Inner driver AUROC with the exp25 recipe, partition-averaged, cached.

    Args:
        cfg: configuration.

    Returns:
        (12,) AUROCs.
    """
    path = CELL_DIR / f"stranger_{cfg.key(with_pca=False)}.json"
    if not path.exists():
        x, drivers, positions = config_features(cfg)
        partitions = known_unknown_partitions(
            drivers, n_unknown=N_UNKNOWN, n_partitions=N_PARTITIONS,
            seed=SEED)
        auroc = np.zeros((len(partitions), OUTER_FOLDS * INNER_FOLDS))
        for p, (known, unknown) in enumerate(partitions):
            for o in range(OUTER_FOLDS):
                for i in range(INNER_FOLDS):
                    splitter = lambda n, o=o, i=i: inner_split(n, o, i)
                    train, inside = subset_rows(drivers, positions, known,
                                                splitter)
                    _, outside = subset_rows(drivers, positions, unknown,
                                             splitter)
                    query = np.concatenate([inside, outside])
                    scores = open_scores(x, drivers, train, query)
                    auroc[p, o * INNER_FOLDS + i], _ = fold_metrics(
                        scores, drivers[query], unknown)
        CELL_DIR.mkdir(exist_ok=True)
        path.write_text(json.dumps(auroc.mean(axis=0).tolist()))
    return np.array(json.loads(path.read_text()))


def check_reference() -> None:
    """The rebuilt reference must reproduce exp23's features and exp24's scores.

    Raises:
        ValueError: if either differs.
    """
    x, _, _ = config_features(FINAL)
    cached = np.load(EXP23_FEATURES)["E"]
    if x.shape != cached.shape or not np.allclose(x, cached, rtol=1e-4,
                                                  atol=1e-5):
        raise ValueError("rebuilt reference differs from exp23's features")
    expected = np.array(json.loads(EXP24_RESULTS.read_text())["scores"]["300"])
    if not np.allclose(naming_inner(FINAL), expected, atol=1e-9):
        raise ValueError("reference inner scores differ from exp24's PCA 300")
    print("reference reproduces exp23 features and exp24 scores", flush=True)


def run_stage(name: str, current: Config, candidates: list[Config],
              strangers: bool = False) -> tuple[Config, dict]:
    """Score one stage's candidates against the current setting.

    Args:
        name: stage name.
        current: the configuration carried in.
        candidates: configurations differing from it on one axis.
        strangers: also choose a stranger read-out by inner AUROC.

    Returns:
        (configuration carried out, stage record for the report).
    """
    rows, configs = [], [current] + candidates
    ref_n, ref_s = naming_inner(current), stranger_inner(current)
    for cfg in configs:
        n, s = naming_inner(cfg), stranger_inner(cfg)
        rows.append({"label": label(cfg), "config": asdict(cfg),
                     "naming": n.tolist(), "stranger": s.tolist(),
                     "naming_pass": cfg != current and adopt(n, ref_n),
                     "stranger_pass": cfg != current and adopt(s, ref_s)})
        print(f"{name} | {label(cfg)}: naming {n.mean():.3f}, "
              f"stranger {s.mean():.3f}", flush=True)
    passed = [i for i, r in enumerate(rows) if r["naming_pass"]]
    best = max(passed, key=lambda i: np.mean(rows[i]["naming"]), default=None)
    chosen = current if best is None else configs[best]
    record = {"stage": name, "rows": rows, "current": label(current),
              "chosen": label(chosen), "changed": chosen != current}
    if strangers:
        s_passed = [r for r in rows if r["stranger_pass"]]
        record["stranger_chosen"] = max(
            s_passed, key=lambda r: np.mean(r["stranger"]))["label"] \
            if s_passed else label(current)
    return chosen, record


def write_report(records: list[dict], final: Config) -> None:
    """Write results.md.

    Args:
        records: stage records in order.
        final: configuration after this pass.
    """
    lines = ["# exp27 — second pass results", "",
             "Inner folds only. Naming: inner accuracy, PCA + LDA. Strangers: "
             "inner driver AUROC, exp25 recipe, 5 partitions. Rule: ≥ +2 "
             "points (≥ +0.02 AUROC) and better in ≥ 8 of 12 folds.", ""]
    for rec in records:
        ref = rec["rows"][0]
        lines += [f"## {rec['stage']}", "",
                  "| Option | Naming | vs current | Folds | Meets rule | "
                  "Strangers (AUROC) | vs current | Folds | Meets rule |",
                  "|---|--:|--:|--:|:-:|--:|--:|--:|:-:|"]
        for i, r in enumerate(rec["rows"]):
            gn = np.array(r["naming"]) - np.array(ref["naming"])
            gs = np.array(r["stranger"]) - np.array(ref["stranger"])
            mark = lambda ok: "current" if i == 0 else ("🟢" if ok else "🟡")
            lines.append(
                f"| {r['label']} | {np.mean(r['naming']):.1%} | "
                f"{100 * gn.mean():+.1f} | {(gn > 0).sum()} of 12 | "
                f"{mark(r['naming_pass'])} | {np.mean(r['stranger']):.3f} | "
                f"{gs.mean():+.3f} | {(gs > 0).sum()} of 12 | "
                f"{mark(r['stranger_pass'])} |")
        lines += ["", f"**Naming:** {rec['chosen']}"
                  + ("" if rec["changed"] else " (unchanged)") + "."]
        if "stranger_chosen" in rec:
            lines.append(f"**Strangers' read-out:** {rec['stranger_chosen']}.")
        lines.append("")
    changed = any(r["changed"] for r in records)
    stranger_moved = any(r.get("stranger_chosen", r["current"]) != r["current"]
                         for r in records)
    lines += ["## Outcome", "",
              f"Configuration after this pass: **{label(final)}**.", "",
              ("🟢 Nothing changed: the configuration is stable, and exp25's "
               "results stand. Stop." if not (changed or stranger_moved) else
               "🟡 Something changed: per the stopping rule, a third pass "
               "follows, then one new outer read, reported as a second look.")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Run stages 1-4 (and 5b if anything changed) of the second pass."""
    check_reference()
    current, records = FINAL, []
    stages = [
        ("Stage 1 · input", lambda c: [replace(c, input="B")], False),
        ("Stage 2 · window length",
         lambda c: [replace(c, window_bins=b) for b in WINDOW_LENGTHS
                    if b != c.window_bins], False),
        ("Stage 3 · input view",
         lambda c: [replace(c, sizes=v) for v in SINGLE_VIEWS], False),
        ("Stage 4 · block × token",
         lambda c: [replace(c, block=b, token=t) for b in BLOCKS
                    for t in TOKENS if (b, t) != (c.block, c.token)], True),
    ]
    for name, make, strangers in stages:
        current, record = run_stage(name, current, make(current), strangers)
        records.append(record)
        RESULTS_JSON.write_text(json.dumps(records, indent=2))
    if any(r["changed"] for r in records):
        current, record = run_stage(
            "Stage 5b · PCA size", current,
            [replace(current, pca=k) for k in PCA_SIZES if k != current.pca])
        records.append(record)
    RESULTS_JSON.write_text(json.dumps(
        {"stages": records, "final": asdict(current)}, indent=2))
    write_report(records, current)


if __name__ == "__main__":
    main()
