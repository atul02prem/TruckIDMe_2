"""exp23 — Stage 5: which read-out on the chosen embedding?

Options, settings and rule are fixed in README.md.

Run from the repo root:
    python -u -m experiments.exp23_readout.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from experiments.exp08_layer_resampling.round3 import lda_predictions
from experiments.exp21_input_view.run import SIZES
from experiments.exp22_block_token.run import split_tokens, windows
from src.config import DATA_INTERIM
from src.models.embed_mantis import embed, load_encoder, pick_device
from src.models.time_folds import adopt, inner_scores

BLOCK, TOKEN = 0, "mean_token"           # Stage 4
HEAD_DIM, HEAD_LR, HEAD_DECAY, HEAD_STEPS, HEAD_SEED = 64, 1e-3, 1e-2, 300, 0
LOGISTIC_C = (0.01, 0.1, 1.0)
REFERENCE = "PCA-200 + LDA"
CACHE = DATA_INTERIM / "exp23" / "features.npz"
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def features() -> dict[str, np.ndarray]:
    """The Stage 4 configuration, self-ensembled, cached.

    Returns:
        {"E", "driver", "position"}.
    """
    if not CACHE.exists():
        inputs = {s: windows(s) for s in SIZES}
        model = load_encoder(pick_device(), token="combined", layer=BLOCK)
        E = np.concatenate([split_tokens(embed(model, inputs[s]["X"]))[TOKEN]
                            for s in SIZES], axis=1)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        np.savez(CACHE, E=E, driver=inputs[512]["driver"],
                 position=inputs[512]["position"])
    saved = np.load(CACHE)
    return {k: saved[k] for k in ("E", "driver", "position")}


def full_pca(x: np.ndarray, train: np.ndarray,
             test: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Standardise and rotate onto every non-empty principal component.

    Args:
        x: all features.
        train: training rows.
        test: test rows.

    Returns:
        (training, test) in the full PCA space.
    """
    scaler = StandardScaler().fit(x[train])
    a, b = scaler.transform(x[train]), scaler.transform(x[test])
    pca = PCA(svd_solver="full").fit(a)
    # Centring leaves n - 1 real directions; the empty ones break the eigen
    # solver of shrinkage LDA (found on made-up data before the real run).
    keep = pca.explained_variance_ > 1e-10 * pca.explained_variance_[0]
    return pca.transform(a)[:, keep], pca.transform(b)[:, keep]


def nearest_mean(z_train: np.ndarray, y_train: np.ndarray,
                 z_test: np.ndarray) -> np.ndarray:
    """Name each test row after the nearest driver mean.

    Args:
        z_train: training rows in some space.
        y_train: their driver ids.
        z_test: test rows in the same space.

    Returns:
        Predicted driver per test row.
    """
    labels = np.unique(y_train)
    means = np.stack([z_train[y_train == d].mean(axis=0) for d in labels])
    distance = ((z_test[:, None] - means[None]) ** 2).sum(axis=2)
    return labels[distance.argmin(axis=1)]


def shrinkage_lda(a, b, y):
    """Ledoit-Wolf shrinkage LDA, nearest mean in its space."""
    lda = LinearDiscriminantAnalysis(solver="eigen", shrinkage="auto").fit(a, y)
    return nearest_mean(lda.transform(a), y, lda.transform(b))


def logistic(c: float):
    """Multinomial L2 logistic regression with a fixed C."""
    def predict(a, b, y):
        return LogisticRegression(C=c, max_iter=2000).fit(a, y).predict(b)
    return predict


def prototype_head(a, b, y):
    """Linear map trained with the prototypical loss, nearest mean after it."""
    torch.manual_seed(HEAD_SEED)
    labels, codes = np.unique(y, return_inverse=True)
    xa = torch.as_tensor(a, dtype=torch.float32)
    target = torch.as_tensor(codes)
    head = torch.nn.Linear(a.shape[1], HEAD_DIM)
    optimiser = torch.optim.Adam(head.parameters(), lr=HEAD_LR,
                                 weight_decay=HEAD_DECAY)
    onehot = torch.nn.functional.one_hot(target, len(labels)).float()
    for _ in range(HEAD_STEPS):
        z = head(xa)
        means = (onehot.T @ z) / onehot.sum(0)[:, None]
        loss = torch.nn.functional.cross_entropy(-torch.cdist(z, means) ** 2,
                                                 target)
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
    with torch.no_grad():
        za = head(xa).numpy()
        zb = head(torch.as_tensor(b, dtype=torch.float32)).numpy()
    return nearest_mean(za, y, zb)


def scorer(x: np.ndarray, drivers: np.ndarray, predict):
    """Accuracy of a read-out that runs after the full PCA.

    Args:
        x: features.
        drivers: driver id per window.
        predict: (train features, test features, train labels) -> labels.

    Returns:
        Function (train rows, test rows) -> accuracy.
    """
    def score(train, test):
        a, b = full_pca(x, train, test)
        return float((predict(a, b, drivers[train]) == drivers[test]).mean())
    return score


def main() -> None:
    """Score every read-out and apply the rule."""
    data = features()
    x, drivers, positions = data["E"], data["driver"], data["position"]

    def reference(train, test):
        predicted = lda_predictions(x, drivers, train, test, svd_solver="full")
        return float((predicted == drivers[test]).mean())

    options = {REFERENCE: reference,
               "Shrinkage LDA": scorer(x, drivers, shrinkage_lda),
               **{f"Logistic, C = {c:g}": scorer(x, drivers, logistic(c))
                  for c in LOGISTIC_C},
               "Prototype head": scorer(x, drivers, prototype_head)}
    scores = {}
    for name, score in options.items():
        scores[name] = inner_scores(score, drivers, positions)
        print(f"{name}: {scores[name].mean():.3f}", flush=True)
        RESULTS_JSON.write_text(json.dumps(
            {k: v.tolist() for k, v in scores.items()}, indent=2))
    ref = scores[REFERENCE]
    passed = [n for n in scores if n != REFERENCE and adopt(scores[n], ref)]
    chosen = max(passed, key=lambda n: scores[n].mean()) if passed \
        else REFERENCE
    lines = ["# exp23 — Stage 5 results", "",
             f"{len(x)} windows, {x.shape[1]:,} features (Stage 4 "
             "configuration), inner folds only.", "",
             "| Read-out | Inner accuracy, mean (range) | vs reference | "
             "Folds higher | Meets rule |", "|---|--:|--:|--:|:-:|"]
    for name, s in scores.items():
        gain = s - ref
        mark = "reference" if name == REFERENCE else \
            ("🟢" if name in passed else "🟡")
        lines.append(f"| {name} | {s.mean():.1%} ({s.min():.1%} to "
                     f"{s.max():.1%}) | {100 * gain.mean():+.1f} | "
                     f"{(gain > 0).sum()} of 12 | {mark} |")
    lines += ["", f"**Rule:** read-out = **{chosen}**"
              + (" (unchanged)." if chosen == REFERENCE else ".")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
