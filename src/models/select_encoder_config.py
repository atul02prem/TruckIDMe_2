"""Choose the frozen-encoder configuration on a validation split, not the test set.

The Mantis paper reports that frozen performance depends strongly on which
transformer layer is read out and how the output tokens are aggregated, and it
ships four checkpoints. This stage sweeps those choices and picks a winner using
an **inner** split of the training windows, so the real test windows stay unseen.

Run from the repo root in the `truckidme` env:
    python -m src.models.select_encoder_config
"""

import json
from pathlib import Path

import numpy as np
from mantis.architecture import MantisV1, MantisV2
from mantis.trainer import MantisTrainer
from sklearn.preprocessing import StandardScaler

from src.config import DATA_INTERIM, OUT_REPORTS, WINDOW_SECONDS
from src.models.embedding_separability import centroid_topk
from src.models.splits import split_by_driver

WINDOWS_PATH = DATA_INTERIM / f"windows_{WINDOW_SECONDS}s.npz"
CHOICE_PATH = DATA_INTERIM / "encoder_config.json"
REPORT_PATH = OUT_REPORTS / "encoder_config_selection.md"

# (label, architecture, checkpoint, revision, layer, output_token)
CANDIDATES = [
    ("Mantis-8M, final layer, cls (library default)", "v1", "paris-noah/Mantis-8M", None, -1, "cls_token"),
    ("Mantis-8M, layer 2, combined (paper's recommendation)", "v1", "paris-noah/Mantis-8M", None, 2, "combined"),
    ("Mantis-8M, layer 2, cls", "v1", "paris-noah/Mantis-8M", None, 2, "cls_token"),
    ("Mantis-8M, layer 1, combined", "v1", "paris-noah/Mantis-8M", None, 1, "combined"),
    ("Mantis-8M, layer 3, combined", "v1", "paris-noah/Mantis-8M", None, 3, "combined"),
    ("MantisPlus, layer 1, combined", "v1", "paris-noah/MantisPlus", None, 1, "combined"),
    ("UTICA, layer 2, combined", "v1", "fegounna/Utica",
     "3cff4f954191b5bf9839b7a41117e2b24e7693ab", 2, "combined"),
    ("MantisV2, layer 2, combined", "v2", "paris-noah/MantisV2", None, 2, "combined"),
]


def build_encoder(architecture: str, checkpoint: str, revision: str | None,
                  layer: int, output_token: str, device: str = "cuda") -> MantisTrainer:
    """Load one frozen-encoder configuration.

    Args:
        architecture: 'v1' or 'v2'.
        checkpoint: Hugging Face repo id.
        revision: pinned revision, or None for the default.
        layer: transformer layer to read out (-1 = final).
        output_token: 'cls_token' or 'combined'.
        device: torch device.

    Returns:
        A MantisTrainer ready for transform().
    """
    cls = MantisV1 if architecture == "v1" else MantisV2
    network = cls(device=device, return_transf_layer=layer, output_token=output_token)
    kwargs = {"revision": revision} if revision else {}
    network = network.from_pretrained(checkpoint, **kwargs)
    if hasattr(network, "remove_transf_layers"):
        network.remove_transf_layers()          # drop unused layers above `layer`
    return MantisTrainer(device=device, network=network)


def inner_validation_score(embeddings: np.ndarray, drivers: np.ndarray,
                           starts: np.ndarray) -> dict[int, float]:
    """Nearest-centroid accuracy on an inner split of the training windows.

    Args:
        embeddings: embeddings for all windows.
        drivers: driver id per window.
        starts: window start time per window.

    Returns:
        {k: top-k accuracy} on the inner validation windows.
    """
    outer_train, _ = split_by_driver(drivers, starts)          # test stays untouched
    inner_train, inner_val = split_by_driver(drivers[outer_train], starts[outer_train])
    train_index, val_index = outer_train[inner_train], outer_train[inner_val]

    scaler = StandardScaler().fit(embeddings[train_index])
    scaled = scaler.transform(embeddings)
    return centroid_topk(scaled[train_index], drivers[train_index],
                         scaled[val_index], drivers[val_index], ks=(1, 5))


def main() -> None:
    """Sweep encoder configurations and record the winner."""
    bundle = np.load(WINDOWS_PATH, allow_pickle=False)
    windows, drivers, starts = bundle["X"], bundle["driver"], bundle["start_time"]
    print(f"windows {windows.shape}; selecting on an inner validation split\n")

    results = []
    for label, architecture, checkpoint, revision, layer, token in CANDIDATES:
        try:
            model = build_encoder(architecture, checkpoint, revision, layer, token)
            embeddings = model.transform(windows, batch_size=256, to_numpy=True)
            scores = inner_validation_score(embeddings, drivers, starts)
            results.append({"label": label, "architecture": architecture,
                            "checkpoint": checkpoint, "revision": revision,
                            "layer": layer, "output_token": token,
                            "dims": int(embeddings.shape[1]),
                            "val_top1": scores[1], "val_top5": scores[5]})
            print(f"  {scores[1]:6.1%} top-1 | {scores[5]:6.1%} top-5 | "
                  f"{embeddings.shape[1]:>5}d | {label}")
        except Exception as error:                      # a checkpoint may be unavailable
            print(f"  FAILED | {label}: {type(error).__name__}: {error}")
            results.append({"label": label, "checkpoint": checkpoint, "layer": layer,
                            "output_token": token, "error": f"{type(error).__name__}: {error}"})

    ranked = sorted([r for r in results if "val_top1" in r],
                    key=lambda r: r["val_top1"], reverse=True)
    if not ranked:
        raise RuntimeError("no encoder configuration could be evaluated")
    best = ranked[0]
    CHOICE_PATH.write_text(json.dumps(best, indent=2) + "\n")

    lines = [
        "# Frozen-encoder configuration selection",
        "",
        "Chosen on an **inner validation split of the training windows** "
        "(train → inner-train 70% / inner-val 25%), so the reported test windows "
        "were never used for this choice. Nearest-centroid, 46-way, "
        "random floor 2.2%.",
        "",
        "| Rank | Configuration | Dims | Val top-1 | Val top-5 |",
        "|---:|---|---:|---:|---:|",
    ]
    for rank, row in enumerate(ranked, start=1):
        mark = " ✅" if rank == 1 else ""
        lines.append(f"| {rank} | {row['label']}{mark} | {row['dims']} | "
                     f"**{row['val_top1']:.1%}** | {row['val_top5']:.1%} |")
    failures = [r for r in results if "error" in r]
    if failures:
        lines += ["", "## Configurations that could not be evaluated", ""]
        lines += [f"- {r['label']}: `{r['error']}`" for r in failures]
    lines += [
        "",
        "## Chosen configuration",
        "",
        f"- checkpoint: `{best['checkpoint']}`"
        + (f" (revision `{best['revision'][:12]}`)" if best.get("revision") else ""),
        f"- architecture: `Mantis{best['architecture'].upper()}`",
        f"- transformer layer read out: **{best['layer']}**",
        f"- output token aggregation: **{best['output_token']}**",
        f"- embedding width: **{best['dims']}** ({best['dims'] // 8} per channel x 8 channels)",
        "",
        f"Written to `{CHOICE_PATH.relative_to(CHOICE_PATH.parent.parent.parent)}` for "
        "the embedding stage to consume.",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print(f"\nbest: {best['label']} ({best['val_top1']:.1%} val top-1)")
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
