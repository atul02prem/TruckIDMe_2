# exp09 — level features by channel family (inner validation)

## Reading (from inner validation)

- **A — driving** (`driver_request` alone beats size-matched random by ≥ 2pp at ≥ 3 of 4 windows): 🔴 not supported
- **B — state** (`state` = engine condition + aftertreatment alone beats size-matched random, or dropping it costs ≥ 2pp, at ≥ 3 of 4 windows): 🟢 supported

Attribution, not proof of a leak: physics decides, data verifies.

## Each group vs its size-matched random control, 46-way LDA (🔴 ≥ 2pp ahead)

| Group | n | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|--:|
| `driver_request` | 4 | 🟡 4.8 vs 4.1 | 🟡 4.9 vs 4.8 | 🟡 7.4 vs 5.6 | 🟡 8.4 vs 7.6 |
| `engine_response` | 17 | 🔴 23.7 vs 12.4 | 🔴 28.0 vs 13.6 | 🔴 31.0 vs 18.9 | 🔴 37.6 vs 22.1 |
| `engine_condition` | 6 | 🔴 9.8 vs 3.6 | 🔴 12.7 vs 5.0 | 🔴 12.4 vs 7.0 | 🔴 15.2 vs 7.2 |
| `driveline` | 10 | 🟢 2.2 vs 8.7 | 🟢 3.7 vs 9.1 | 🟢 4.1 vs 11.9 | 🟢 3.4 vs 14.9 |
| `vehicle_motion` | 6 | 🟡 3.9 vs 3.6 | 🟢 4.6 vs 5.0 | 🟢 4.5 vs 7.0 | 🟢 3.4 vs 7.2 |
| `aftertreatment_state` | 3 | 🔴 9.8 vs 3.3 | 🔴 11.7 vs 3.6 | 🔴 12.8 vs 4.3 | 🔴 15.2 vs 5.7 |
| `air_brake_supply` | 4 | 🟢 3.2 vs 4.1 | 🟢 4.1 vs 4.8 | 🟢 3.3 vs 5.6 | 🟢 5.6 vs 7.6 |
| `state` | 9 | 🔴 19.7 vs 7.0 | 🔴 26.1 vs 8.2 | 🔴 23.6 vs 10.7 | 🔴 32.6 vs 12.4 |

## Cost of dropping each family from `level_only`, 46-way LDA (🔴 ≥ 2pp lost)

| Dropped | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|
| none (`level_only`) | 36.0% | 42.7% | 50.4% | 56.2% |
| `driver_request` | 🟡 35.7% (-0.3) | 🟡 42.0% (-0.7) | 🔴 46.7% (-3.7) | 🟡 54.5% (-1.7) |
| `engine_response` | 🔴 21.3% (-14.8) | 🔴 21.2% (-21.5) | 🔴 29.3% (-21.1) | 🔴 32.0% (-24.2) |
| `engine_condition` | 🟡 35.2% (-0.9) | 🟡 42.4% (-0.2) | 🟢 50.4% (-0.0) | 🟡 55.6% (-0.6) |
| `driveline` | 🟢 36.6% (+0.6) | 🟢 43.9% (+1.2) | 🟢 51.7% (+1.2) | 🟢 60.1% (+3.9) |
| `vehicle_motion` | 🟢 38.5% (+2.5) | 🟡 42.2% (-0.5) | 🟢 53.3% (+2.9) | 🟢 56.2% (-0.0) |
| `aftertreatment_state` | 🔴 32.7% (-3.3) | 🔴 36.3% (-6.3) | 🔴 42.1% (-8.3) | 🔴 50.6% (-5.6) |
| `air_brake_supply` | 🟡 35.7% (-0.3) | 🟡 42.2% (-0.5) | 🟡 50.0% (-0.4) | 🟡 54.5% (-1.7) |
| `state` | 🔴 28.4% (-7.7) | 🔴 36.8% (-5.9) | 🔴 41.7% (-8.7) | 🔴 50.0% (-6.2) |

## Open set, driver AUROC, mean ± sd over 5 partitions

| Cell | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|
| `level_only` | 0.665 ± 0.059 | 0.659 ± 0.022 | 0.651 ± 0.052 | 0.719 ± 0.024 |
| `only_driver_request` | 0.548 ± 0.079 | 0.482 ± 0.054 | 0.539 ± 0.106 | 0.480 ± 0.047 |
| `only_engine_response` | 0.615 ± 0.083 | 0.637 ± 0.094 | 0.648 ± 0.039 | 0.587 ± 0.053 |
| `only_engine_condition` | 0.518 ± 0.088 | 0.530 ± 0.032 | 0.579 ± 0.068 | 0.519 ± 0.098 |
| `only_driveline` | 0.442 ± 0.068 | 0.503 ± 0.090 | 0.480 ± 0.069 | 0.559 ± 0.135 |
| `only_vehicle_motion` | 0.462 ± 0.091 | 0.558 ± 0.101 | 0.493 ± 0.050 | 0.524 ± 0.075 |
| `only_aftertreatment_state` | 0.464 ± 0.064 | 0.532 ± 0.064 | 0.504 ± 0.034 | 0.523 ± 0.042 |
| `only_air_brake_supply` | 0.532 ± 0.085 | 0.525 ± 0.115 | 0.542 ± 0.098 | 0.507 ± 0.092 |
| `only_state` | 0.542 ± 0.030 | 0.585 ± 0.050 | 0.636 ± 0.071 | 0.593 ± 0.075 |
| `drop_driver_request` | 0.674 ± 0.069 | 0.628 ± 0.034 | 0.662 ± 0.040 | 0.713 ± 0.024 |
| `drop_engine_response` | 0.556 ± 0.032 | 0.542 ± 0.036 | 0.581 ± 0.035 | 0.594 ± 0.066 |
| `drop_engine_condition` | 0.647 ± 0.049 | 0.659 ± 0.035 | 0.619 ± 0.092 | 0.696 ± 0.062 |
| `drop_driveline` | 0.633 ± 0.033 | 0.654 ± 0.037 | 0.682 ± 0.024 | 0.700 ± 0.058 |
| `drop_vehicle_motion` | 0.656 ± 0.036 | 0.657 ± 0.039 | 0.678 ± 0.037 | 0.700 ± 0.039 |
| `drop_aftertreatment_state` | 0.639 ± 0.058 | 0.649 ± 0.023 | 0.643 ± 0.047 | 0.664 ± 0.067 |
| `drop_air_brake_supply` | 0.631 ± 0.069 | 0.635 ± 0.034 | 0.667 ± 0.044 | 0.725 ± 0.038 |
| `drop_state` | 0.586 ± 0.053 | 0.673 ± 0.059 | 0.600 ± 0.078 | 0.638 ± 0.058 |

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
