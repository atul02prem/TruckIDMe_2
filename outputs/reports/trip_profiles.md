# Trip profiles — duration, stops, and the pull-over confound

**46 drivers**, speed from `84 Wheel-Based Vehicle Speed` on J1939. The attack spoofed the instrument cluster rather than this bus, so the speed trace is truthful throughout.

A stop is speed < 1 km/h for at least 10 s; a **long** stop is at least 60 s, which on a fixed 20-mile route is deliberate rather than traffic.

## Why this matters for driver identification

G3 drivers were warned **and instructed to pull over**; G1 had no warning. A deliberate stop is highly distinctive, but it is the *protocol* speaking, not personal driving style — and it is a group-level signature, not an individual one. It also consumes drive time, leaving fewer usable windows. Those two effects push in opposite directions, and the group summary below shows which dominates.

## By awareness group

| Group | Drivers | Duration (min) | Windows | Stops | Stopped (min) | Long stops | Drivers w/ long stop |
|---|--:|--:|--:|--:|--:|--:|--:|
| **G1** | 13 | 46.1 | 22.6 | 13.2 | 7.75 | 1.69 | 11/13 |
| **G2** | 16 | 46.5 | 22.8 | 13.2 | 7.55 | 1.88 | 12/16 |
| **G3** | 17 | 47.8 | 23.4 | 14.7 | 8.06 | 1.71 | 14/17 |

## Per driver

| Flag | Driver | Duration (min) | Windows | Stops | Stopped (min) | Longest stop (s) | At | Mean moving km/h |
|---|---|--:|--:|--:|--:|--:|--:|--:|
| 🔴 | G1S01 | 43.7 | 21 | 10 | 5.31 | 70 | 0.80 | 36.5 |
| 🔴 | G1S02 | 49.3 | 24 | 16 | 9.37 | 105 | 0.87 | 35.6 |
| 🔴 | G1S03 | 47.0 | 23 | 14 | 7.42 | 108 | 0.00 | 35.7 |
| 🔴 | G1S05 | 48.3 | 24 | 16 | 7.04 | 61 | 0.95 | 34.2 |
| 🔴 | G1S06 | 38.6 | 19 | 9 | 4.04 | 66 | 0.87 | 40.3 |
| 🟡 | G1S07 | 43.5 | 21 | 13 | 5.23 | 47 | 0.50 | 36.9 |
| 🔴 | G1S08 | 50.3 | 25 | 17 | 9.67 | 113 | 0.03 | 34.9 |
| 🔴 | G1S09 | 43.3 | 21 | 10 | 5.41 | 75 | 0.11 | 37.8 |
| 🔴 | G1S13 | 50.4 | 25 | 14 | 10.57 | 147 | 0.88 | 36.0 |
| 🔴 | G1S14 | 45.9 | 22 | 11 | 9.69 | 178 | 0.94 | 38.8 |
| 🔴 | G1S15 | 54.3 | 27 | 17 | 14.26 | 378 | 0.75 | 35.5 |
| 🔴 | G1S16 | 42.1 | 21 | 11 | 6.83 | 86 | 0.84 | 40.5 |
| 🟡 | G1S17 | 42.6 | 21 | 14 | 5.96 | 50 | 0.20 | 38.8 |
| 🔴 | G2S01 | 45.5 | 22 | 9 | 5.52 | 63 | 0.19 | 35.1 |
| 🔴 | G2S02 | 47.6 | 23 | 15 | 9.38 | 67 | 0.85 | 36.7 |
| 🟡 | G2S03 | 42.8 | 21 | 13 | 4.75 | 33 | 0.88 | 37.5 |
| 🔴 | G2S04 | 55.9 | 27 | 20 | 12.66 | 96 | 0.12 | 32.6 |
| 🔴 | G2S05 | 43.6 | 21 | 8 | 4.43 | 60 | 0.67 | 37.8 |
| 🔴 | G2S06 | 47.0 | 23 | 11 | 6.35 | 168 | 0.54 | 35.5 |
| 🔴 | G2S07 | 56.6 | 28 | 22 | 17.74 | 173 | 0.84 | 36.8 |
| 🔴 | G2S08 | 54.1 | 27 | 21 | 13.30 | 148 | 0.79 | 35.2 |
| 🔴 | G2S09 | 42.6 | 21 | 8 | 4.49 | 77 | 0.14 | 38.7 |
| 🟡 | G2S10 | 43.0 | 21 | 14 | 6.49 | 59 | 0.82 | 38.9 |
| 🟡 | G2S11 | 37.2 | 18 | 7 | 2.15 | 43 | 0.77 | 41.0 |
| 🔴 | G2S12 | 42.2 | 21 | 9 | 5.39 | 64 | 0.77 | 38.2 |
| 🟡 | G2S13 | 46.9 | 23 | 15 | 6.32 | 43 | 0.28 | 35.6 |
| 🔴 | G2S14 | 45.8 | 22 | 13 | 6.29 | 63 | 0.12 | 37.0 |
| 🔴 | G2S15 | 52.8 | 26 | 16 | 10.79 | 111 | 0.87 | 34.4 |
| 🔴 | G2S16 | 40.6 | 20 | 10 | 4.80 | 67 | 0.80 | 39.8 |
| 🔴 | G3S01 | 54.0 | 26 | 17 | 9.03 | 114 | 0.43 | 35.1 |
| 🔴 | G3S02 | 54.4 | 27 | 17 | 14.40 | 328 | 0.06 | 36.1 |
| 🔴 | G3S03 | 42.2 | 21 | 10 | 4.51 | 64 | 0.74 | 37.5 |
| 🟡 | G3S04 | 47.5 | 23 | 16 | 7.31 | 55 | 0.57 | 35.5 |
| 🟡 | G3S05 | 46.5 | 23 | 19 | 7.80 | 49 | 0.73 | 36.5 |
| 🔴 | G3S06 | 49.2 | 24 | 16 | 6.67 | 74 | 0.80 | 33.4 |
| 🔴 | G3S07 | 41.9 | 20 | 11 | 5.82 | 66 | 0.19 | 39.6 |
| 🔴 | G3S08 | 54.0 | 27 | 13 | 12.66 | 361 | 0.06 | 34.6 |
| 🟡 | G3S09 | 44.4 | 22 | 11 | 5.08 | 45 | 0.87 | 36.1 |
| 🔴 | G3S10 | 45.1 | 22 | 12 | 8.84 | 107 | 0.71 | 39.5 |
| 🔴 | G3S11 | 47.7 | 23 | 14 | 6.80 | 77 | 0.11 | 34.7 |
| 🔴 | G3S12 | 48.1 | 24 | 14 | 7.23 | 62 | 0.02 | 35.8 |
| 🔴 | G3S13 | 48.4 | 24 | 15 | 6.87 | 75 | 0.18 | 34.6 |
| 🔴 | G3S14 | 43.9 | 21 | 19 | 7.50 | 73 | 0.73 | 39.1 |
| 🔴 | G3S15 | 52.3 | 26 | 17 | 11.97 | 160 | 0.92 | 35.7 |
| 🔴 | G3S16 | 43.7 | 21 | 11 | 5.93 | 71 | 0.19 | 38.4 |
| 🔴 | G3S17 | 49.0 | 24 | 18 | 8.61 | 74 | 0.81 | 35.5 |

## Window budget per group

At 120 s windows. Fewer windows means fewer training examples for that driver, which is the mechanism that would make a group harder to classify.

| Group | Min | Max | Mean |
|---|--:|--:|--:|
| G1 | 19 | 27 | 22.6 |
| G2 | 18 | 28 | 22.8 |
| G3 | 20 | 27 | 23.4 |
