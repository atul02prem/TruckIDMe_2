# Mantis embeddings — frozen encoder

- checkpoint: `paris-noah/Mantis-8M`, read-out layer 2, `cls_token` tokens
- device: **cuda**, duration: **4.5s**
- input tensor: `(964, 62, 512)` (windows, channels, steps)
- embeddings: `(964, 15872)` (256 dims per channel)
- drivers: **46**, windows/driver min **15**, median **21**, max **28**

## Violations — none

## Embedding statistics

| Statistic | Value |
|---|---|
| mean | 0.0808 |
| std | 1.7547 |
| min | -16.2402 |
| max | 10.7692 |
| all-zero dimensions | 0 |
