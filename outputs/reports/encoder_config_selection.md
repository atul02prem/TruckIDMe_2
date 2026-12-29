# Frozen-encoder configuration selection

Chosen on an **inner validation split of the training windows** (train → inner-train 70% / inner-val 25%), so the reported test windows were never used for this choice. Nearest-centroid, 46-way, random floor 2.2%.

| Rank | Configuration | Dims | Val top-1 | Val top-5 |
|---:|---|---:|---:|---:|
| 1 | Mantis-8M, layer 2, cls ✅ | 15872 | **21.3%** | 51.1% |
| 2 | MantisPlus, layer 1, combined | 31744 | **20.8%** | 48.9% |
| 3 | UTICA, layer 2, combined | 31744 | **20.2%** | 45.5% |
| 4 | Mantis-8M, layer 1, combined | 31744 | **18.5%** | 48.9% |
| 5 | Mantis-8M, final layer, cls (library default) | 15872 | **17.4%** | 47.2% |
| 6 | Mantis-8M, layer 3, combined | 31744 | **17.4%** | 47.2% |
| 7 | MantisV2, layer 2, combined | 31744 | **17.4%** | 44.9% |
| 8 | Mantis-8M, layer 2, combined (paper's recommendation) | 31744 | **16.9%** | 47.8% |

## Chosen configuration

- checkpoint: `paris-noah/Mantis-8M`
- architecture: `MantisV1`
- transformer layer read out: **2**
- output token aggregation: **cls_token**
- embedding width: **15872** (1984 per channel x 8 channels)

Written to `data/interim_data/encoder_config.json` for the embedding stage to consume.
