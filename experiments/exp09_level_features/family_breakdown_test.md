# exp09 — level features by channel family (TEST, exploratory)

> **⚠️ EXPLORATORY.** The reading is decided on inner validation (`family_breakdown_inner.md`); these test numbers are descriptive and change no decision.

## Reading (from inner validation)

- **A — driving** (`driver_request` alone beats size-matched random by ≥ 2pp at ≥ 3 of 4 windows): 🔴 not supported
- **B — state** (`state` = engine condition + aftertreatment alone beats size-matched random, or dropping it costs ≥ 2pp, at ≥ 3 of 4 windows): 🟢 supported

Attribution, not proof of a leak: physics decides, data verifies.

## Each group vs its size-matched random control, 46-way LDA (🔴 ≥ 2pp ahead)

| Group | n | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|--:|
| `driver_request` | 4 | 🟡 5.8 vs 4.4 | 🟢 5.1 vs 5.2 | 🟡 6.8 vs 6.8 | 🟡 7.8 vs 6.5 |
| `engine_response` | 17 | 🔴 26.0 vs 12.0 | 🔴 29.1 vs 13.4 | 🔴 36.6 vs 16.6 | 🔴 36.7 vs 17.3 |
| `engine_condition` | 6 | 🔴 8.2 vs 4.5 | 🔴 10.8 vs 5.0 | 🔴 16.1 vs 5.6 | 🔴 14.8 vs 5.5 |
| `driveline` | 10 | 🟢 2.7 vs 7.8 | 🟢 2.7 vs 9.3 | 🟢 3.3 vs 10.1 | 🟢 2.7 vs 10.9 |
| `vehicle_motion` | 6 | 🟢 3.9 vs 4.5 | 🟢 3.4 vs 5.0 | 🟢 4.2 vs 5.6 | 🟡 6.2 vs 5.5 |
| `aftertreatment_state` | 3 | 🔴 8.0 vs 4.0 | 🔴 9.4 vs 4.0 | 🔴 9.5 vs 4.8 | 🔴 10.5 vs 5.9 |
| `air_brake_supply` | 4 | 🟢 4.3 vs 4.4 | 🟡 5.5 vs 5.2 | 🟢 4.8 vs 6.8 | 🟢 6.2 vs 6.5 |
| `state` | 9 | 🔴 17.8 vs 7.6 | 🔴 20.5 vs 7.7 | 🔴 24.7 vs 9.7 | 🔴 27.0 vs 10.5 |

## Cost of dropping each family from `level_only`, 46-way LDA (🔴 ≥ 2pp lost)

| Dropped | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|
| none (`level_only`) | 38.1% | 41.0% | 48.8% | 48.0% |
| `driver_request` | 🟡 37.0% (-1.1) | 🟡 40.0% (-1.0) | 🔴 46.1% (-2.7) | 🔴 45.7% (-2.3) |
| `engine_response` | 🔴 19.0% (-19.1) | 🔴 24.4% (-16.6) | 🔴 26.2% (-22.6) | 🔴 27.0% (-21.1) |
| `engine_condition` | 🔴 35.6% (-2.5) | 🟡 40.9% (-0.2) | 🔴 45.5% (-3.3) | 🟢 49.6% (+1.6) |
| `driveline` | 🟡 37.3% (-0.8) | 🟢 41.2% (+0.2) | 🟢 49.7% (+0.9) | 🟢 49.2% (+1.2) |
| `vehicle_motion` | 🟡 38.0% (-0.1) | 🟢 41.5% (+0.5) | 🟡 47.9% (-0.9) | 🟡 46.5% (-1.6) |
| `aftertreatment_state` | 🔴 32.5% (-5.7) | 🔴 35.2% (-5.8) | 🔴 43.5% (-5.4) | 🔴 44.5% (-3.5) |
| `air_brake_supply` | 🟢 38.3% (+0.1) | 🟡 39.5% (-1.5) | 🟡 47.0% (-1.8) | 🟢 51.2% (+3.1) |
| `state` | 🔴 28.9% (-9.3) | 🔴 32.0% (-9.1) | 🔴 38.4% (-10.4) | 🔴 43.8% (-4.3) |

## Open set, driver AUROC, mean ± sd over 5 partitions

| Cell | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|
| `level_only` | 0.654 ± 0.047 | 0.611 ± 0.031 | 0.656 ± 0.058 | 0.624 ± 0.051 |
| `only_driver_request` | 0.494 ± 0.095 | 0.544 ± 0.105 | 0.457 ± 0.122 | 0.475 ± 0.097 |
| `only_engine_response` | 0.534 ± 0.061 | 0.536 ± 0.097 | 0.573 ± 0.053 | 0.527 ± 0.071 |
| `only_engine_condition` | 0.549 ± 0.064 | 0.507 ± 0.095 | 0.536 ± 0.079 | 0.543 ± 0.072 |
| `only_driveline` | 0.498 ± 0.089 | 0.480 ± 0.109 | 0.491 ± 0.119 | 0.424 ± 0.102 |
| `only_vehicle_motion` | 0.454 ± 0.117 | 0.453 ± 0.125 | 0.476 ± 0.126 | 0.481 ± 0.077 |
| `only_aftertreatment_state` | 0.447 ± 0.060 | 0.464 ± 0.048 | 0.516 ± 0.054 | 0.536 ± 0.102 |
| `only_air_brake_supply` | 0.515 ± 0.043 | 0.503 ± 0.042 | 0.563 ± 0.104 | 0.409 ± 0.051 |
| `only_state` | 0.573 ± 0.052 | 0.561 ± 0.041 | 0.571 ± 0.056 | 0.539 ± 0.055 |
| `drop_driver_request` | 0.662 ± 0.053 | 0.612 ± 0.023 | 0.622 ± 0.071 | 0.640 ± 0.084 |
| `drop_engine_response` | 0.562 ± 0.077 | 0.562 ± 0.024 | 0.523 ± 0.087 | 0.571 ± 0.081 |
| `drop_engine_condition` | 0.610 ± 0.036 | 0.594 ± 0.036 | 0.560 ± 0.042 | 0.594 ± 0.028 |
| `drop_driveline` | 0.629 ± 0.040 | 0.674 ± 0.054 | 0.617 ± 0.076 | 0.656 ± 0.093 |
| `drop_vehicle_motion` | 0.641 ± 0.041 | 0.658 ± 0.018 | 0.677 ± 0.061 | 0.692 ± 0.054 |
| `drop_aftertreatment_state` | 0.639 ± 0.028 | 0.598 ± 0.032 | 0.656 ± 0.072 | 0.672 ± 0.104 |
| `drop_air_brake_supply` | 0.649 ± 0.038 | 0.622 ± 0.028 | 0.669 ± 0.080 | 0.633 ± 0.056 |
| `drop_state` | 0.558 ± 0.047 | 0.534 ± 0.074 | 0.569 ± 0.113 | 0.592 ± 0.109 |

## Families (cited in `family_definitions.md`)

- `driver_request` (4): SPN 91, SPN 512, SPN 7319, SPN 187
- `engine_response` (17): SPN 92, SPN 513, SPN 2432, SPN 190, SPN 183, SPN 184, SPN 1242, SPN 102, SPN 103, SPN 132, SPN 641, SPN 157, SPN 5313, SPN 27, SPN 2659, SPN 1209, SPN 3216
- `engine_condition` (6): SPN 514, SPN 5398, SPN 3357, SPN 1717, SPN 100, SPN 101
- `driveline` (10): SPN 161, SPN 191, SPN 5052, SPN 526, SPN 523, SPN 524, SPN 574, SPN 573, SPN 4816, SPN 2945
- `vehicle_motion` (6): SPN 84, SPN 904, SPN 905, SPN 906, SPN 907, SPN 908
- `aftertreatment_state` (3): SPN 3251, SPN 3610, SPN 3226
- `air_brake_supply` (4): SPN 117, SPN 118, SPN 1087, SPN 1088

## Limitations

- Families are assigned by mechanism from the data dictionary; the *(reasoning)* calls in `family_definitions.md` (gear, oil pressure, relative wheel speeds) are contestable.
- Random controls are closed set only, five draws per size.
- One drive per driver (C1): no family can be cleared of the day by this design; only a second drive per driver could.
