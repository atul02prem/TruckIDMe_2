# JEPA time-series foundation models usable as a frozen encoder

Searched 2026-12-19. Question: which JEPA models can replace Mantis as a frozen encoder on
50-channel, 512-step windows? Requirement: pre-trained weights that can be downloaded.

🟢 usable now · 🟡 possible, weak fit · 🔴 not usable

| | Model | JEPA? | Parameters | Channels | Weights | Why |
|---|---|---|--:|---|---|---|
| 🟢 | [Saturn](https://arxiv.org/html/2612.23735) 1M / 10M / 20M | Yes, self-described; contrastive term, no EMA | 0.97M / 10.6M / 20.8M | Attention across channels; trained on 1 to 50 | [Yes](https://huggingface.co/Forgis/saturn-10m), CC BY-NC-SA 4.0 | 512 steps, patch 16, one vector per channel |
| 🟡 | [TimeJEPA-EBM](https://huggingface.co/IUseAMouse/TimeJEPA-EBM) | Yes, EMA target | 1.1M | One at a time | Yes, Apache-2.0 | One-person project, no paper yet; built to rank forecasts |
| 🟡 | [RetCast-JEPA](https://huggingface.co/starkprateek1/retcast-jepa) | Self-described | 2 to 9M | One at a time | Yes, MIT | Forecasting only, no documented embeddings, no paper |
| 🔴 | [CHARM](https://arxiv.org/html/2605.31580v1) | Yes | about 7M | Mixed, uses channel descriptions | None found | Good idea (signal names as input), not released |
| 🔴 | [LeNEPA](https://arxiv.org/abs/2607.00958) | Closely related | 6.3M | Mostly single | README: not included | Would need pre-training |
| 🔴 | [TS-JEPA](https://arxiv.org/html/2509.25449v1) | Yes | small | Single | None found | Trained per dataset |
| 🔴 | [HEPA](https://arxiv.org/abs/2605.11130) | Yes | 2.16M | Multiple | None found | Trained per dataset |
| 🔴 | Signal-JEPA, Brain-JEPA | Yes | – | EEG / fMRI | Yes | Wrong kind of signal |

## Published comparison with Mantis (CAFE benchmark, 46 physical-system datasets, frozen)

| Model | Classification | Overall |
|---|--:|--:|
| Saturn-20M | 0.8408 | 0.7433 |
| Saturn-10M | 0.8381 | 0.7408 |
| Mantis 8.1M | 0.8376 | 0.7286 |
| Saturn-1M | 0.8244 | 0.7337 |
| TimeJEPA-EBM | 0.8154 | 0.7271 |

Source: table in the TimeJEPA-EBM card, citing CAFE's own results. CAFE and Saturn come from the
same group (Forgis). Mantis version not stated. On classification Saturn-10M and Mantis are level.

## Related findings

- JEPA is not automatically better: its benefit for forecasting depends on the backbone
  ([2609.31680](https://arxiv.org/abs/2609.31680)). In DriveDNA, JEPA-style pre-training scored below masked reconstruction (0.878 against 0.907 AUROC).
- A random-weight copy of the same encoder is a needed control: over 26 datasets, pre-trained
  Mantis beat it by only 2.56 points, not significant after correction
  ([2610.30950](https://arxiv.org/abs/2610.30950)).

## Not confirmed

Saturn is a December 2026 preprint with no peer review found. The full list of CAFE datasets was
not read, so whether it includes vehicle data is unknown. Weights were checked as present and
ungated; nothing was downloaded or run.
