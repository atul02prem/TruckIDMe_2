"""Frozen Mantis, Saturn and MOMENT behind one interface, for exp14.

Every encoder returns one vector per channel per transformer block: the block's
tokens averaged over time. Random-weight copies share the architecture and only
skip loading the checkpoint.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import snapshot_download
from mantis.architecture import MantisV1
from mantis.trainer import MantisTrainer
from momentfm import MOMENTPipeline
from safetensors.torch import load_file
from saturn import SaturnConfig, SaturnEncoder

from src.config import MANTIS_CHECKPOINT

SATURN_REPO = "Forgis/saturn-10m"
SATURN_REVISION = "7b7458d964167cdf4ebfa53383f2a3ce5da86cae"
MOMENT_REPO = "AutonLab/MOMENT-1-small"
MOMENT_REVISION = "411e288267f82cce86296dbe4d6c8bc533cc162f"
MANTIS_BLOCKS = 6
BATCH_WINDOWS = 32


def download(repo: str, revision: str) -> Path:
    """Fetch a checkpoint at a fixed revision.

    Args:
        repo: Hugging Face repository id.
        revision: commit hash.

    Returns:
        Local folder holding config.json and model.safetensors.
    """
    return Path(snapshot_download(repo, revision=revision, allow_patterns=[
        "config.json", "model.safetensors"]))


def check_loaded(network: torch.nn.Module, folder: Path) -> None:
    """Confirm the network's weights equal the checkpoint's.

    Args:
        network: network after loading.
        folder: checkpoint folder.

    Raises:
        RuntimeError: if any parameter is absent from the file or differs.
    """
    saved = load_file(str(folder / "model.safetensors"))
    tied = "encoder.embed_tokens.weight"     # T5 word table, unused by MOMENT
    wrong = [name for name, value in network.named_parameters()
             if name not in (tied, "encoder.shared.weight")
             and (name not in saved or not torch.equal(value.cpu(),
                                                       saved[name]))]
    if wrong:
        raise RuntimeError(f"{len(wrong)} weights not loaded, e.g. {wrong[:3]}")


def embed_mantis(windows: np.ndarray, seed: int | None,
                 device: str) -> list[np.ndarray]:
    """Mantis block outputs, through the project's own transform path.

    Args:
        windows: (windows, channels, 512).
        seed: None for the checkpoint, otherwise the random-weight seed.
        device: torch device.

    Returns:
        One (windows, channels * 256) array per block.
    """
    blocks = []
    for layer in range(MANTIS_BLOCKS):
        if seed is not None:
            torch.manual_seed(seed)          # same weights for every block
        network = MantisV1(device=device, return_transf_layer=layer,
                           output_token="mean_token")
        if seed is None:
            network = network.from_pretrained(MANTIS_CHECKPOINT)
        model = MantisTrainer(device=device, network=network.to(device).eval())
        blocks.append(model.transform(windows, batch_size=256, to_numpy=True))
    return blocks


def embed_saturn(windows: np.ndarray, seed: int | None,
                 device: str) -> list[np.ndarray]:
    """Saturn block outputs, averaged over time patches.

    Args:
        windows: (windows, channels, 512).
        seed: None for the checkpoint, otherwise the random-weight seed.
        device: torch device.

    Returns:
        One (windows, channels * 320) array per block.
    """
    folder = download(SATURN_REPO, SATURN_REVISION)
    if seed is not None:
        torch.manual_seed(seed)
    network = SaturnEncoder(SaturnConfig.from_dict(
        json.loads((folder / "config.json").read_text())))
    if seed is None:
        network.load_state_dict(load_file(str(folder / "model.safetensors")))
        check_loaded(network, folder)
    network.to(device).eval()

    def forward(batch: torch.Tensor) -> list[torch.Tensor]:
        states = network(batch.transpose(1, 2),
                         return_hidden_states=True).hidden_states
        return [state.mean(dim=1) for state in states]   # (B, patches, C, d)

    return run_batches(forward, windows, device)


def embed_moment(windows: np.ndarray, seed: int | None,
                 device: str) -> list[np.ndarray]:
    """MOMENT block outputs, averaged over time patches.

    Args:
        windows: (windows, channels, 512).
        seed: None for the checkpoint, otherwise the random-weight seed.
        device: torch device.

    Returns:
        One (windows, channels * 512) array per block.
    """
    folder = download(MOMENT_REPO, MOMENT_REVISION)
    options = {"task_name": "embedding"}
    if seed is None:
        network = MOMENTPipeline.from_pretrained(str(folder),
                                                 model_kwargs=options)
        check_loaded(network, folder)
    else:
        torch.manual_seed(seed)
        network = MOMENTPipeline(json.loads((folder / "config.json")
                                            .read_text()),
                                 model_kwargs=options)
    network.init()
    network.to(device).eval()

    captured: list[torch.Tensor] = []

    def keep_output(_module, _inputs, output) -> None:
        captured.append(output[0] if isinstance(output, tuple) else output)

    for block in network.encoder.block:
        block.register_forward_hook(keep_output)

    def forward(batch: torch.Tensor) -> list[torch.Tensor]:
        captured.clear()
        network.embed(x_enc=batch, reduction="none")
        n_windows, n_channels = batch.shape[:2]
        return [state.mean(dim=1).reshape(n_windows, n_channels, -1)
                for state in captured]       # (B * C, patches, d)

    return run_batches(forward, windows, device)


@torch.no_grad()
def run_batches(forward, windows: np.ndarray,
                device: str) -> list[np.ndarray]:
    """Run an encoder over all windows and flatten channels.

    Args:
        forward: maps a (B, C, 512) batch to one (B, C, d) tensor per block.
        windows: (windows, channels, 512).
        device: torch device.

    Returns:
        One (windows, channels * d) float32 array per block.
    """
    parts = []
    for start in range(0, len(windows), BATCH_WINDOWS):
        batch = torch.as_tensor(windows[start:start + BATCH_WINDOWS],
                                dtype=torch.float32, device=device)
        parts.append([state.flatten(1).float().cpu().numpy()
                      for state in forward(batch)])
    return [np.concatenate(block) for block in zip(*parts)]


EMBEDDERS = {"Mantis": embed_mantis, "Saturn": embed_saturn,
             "MOMENT": embed_moment}
