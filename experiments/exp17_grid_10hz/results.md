# exp17 — resampling gate results

46 drivers × 49 channels. Limits and flag rules: README.md.

## Summary

| Check | 🟢 | 🟡 | 🔴 |
|---|--:|--:|--:|
| power_below_1hz | 31 | 12 | 0 |
| variance_retained | 41 | 2 | 0 |
| aliased_power | 15 | 0 | 0 |
| quantile_error | 10 | 33 | 0 |
| invented_values | 6 | 0 | 0 |
| events_on_time | 5 | 1 | 0 |
| lag_bins | 43 | 0 | 0 |
| longest_fill_ratio | 39 | 10 | 0 |

## Violations (🔴 first, then 🟡)

| | SPN | Method | Native Hz | Check | Limit | Median driver | Worst driver | Drivers breaking |
|---|--:|---|--:|---|--:|--:|--:|--:|
| 🟡 | 573 | step | 100 | events_on_time | 1 | 1.0000 | 0.9919 (G2S10) | 22% |
| 🟡 | 100 | interpolate | 1.9996 | longest_fill_ratio | 1 | 0.5039 | 3.9993 (G1S01) | 15% |
| 🟡 | 101 | interpolate | 1.9996 | longest_fill_ratio | 1 | 0.5039 | 3.9993 (G1S01) | 15% |
| 🟡 | 103 | interpolate | 0.9998 | longest_fill_ratio | 1 | 0.5017 | 3.5002 (G1S01) | 13% |
| 🟡 | 117 | interpolate | 1 | longest_fill_ratio | 1 | 0.5032 | 4.5198 (G1S08) | 11% |
| 🟡 | 118 | interpolate | 1 | longest_fill_ratio | 1 | 0.5032 | 4.5198 (G1S08) | 11% |
| 🟡 | 1087 | interpolate | 1 | longest_fill_ratio | 1 | 0.5023 | 11.0002 (G1S01) | 13% |
| 🟡 | 1088 | interpolate | 1 | longest_fill_ratio | 1 | 0.5023 | 11.0002 (G1S01) | 13% |
| 🟡 | 3216 | mean | 20.2429 | longest_fill_ratio | 1 | 0.1003 | 204.7544 (G1S03) | 41% |
| 🟡 | 3251 | interpolate | 1.9996 | longest_fill_ratio | 1 | 0.5033 | 1.5298 (G1S03) | 11% |
| 🟡 | 3610 | interpolate | 1.9996 | longest_fill_ratio | 1 | 0.5037 | 5.0271 (G1S05) | 15% |
| 🟡 | 100 | interpolate | 1.9996 | power_below_1hz | 0.98 | 0.9963 | 0.9691 (G1S15) | 17% |
| 🟡 | 101 | interpolate | 1.9996 | power_below_1hz | 0.98 | 0.9920 | 0.9546 (G1S15) | 26% |
| 🟡 | 102 | interpolate | 1.9996 | power_below_1hz | 0.98 | 0.9971 | 0.9584 (G1S15) | 20% |
| 🟡 | 103 | interpolate | 0.9998 | power_below_1hz | 0.98 | 0.9902 | 0.9599 (G2S11) | 28% |
| 🟡 | 117 | interpolate | 1 | power_below_1hz | 0.98 | 1.0076 | 0.9264 (G2S02) | 24% |
| 🟡 | 118 | interpolate | 1 | power_below_1hz | 0.98 | 1.0063 | 0.9252 (G2S02) | 24% |
| 🟡 | 157 | interpolate | 1.9996 | power_below_1hz | 0.98 | 0.9814 | 0.9539 (G3S03) | 43% |
| 🟡 | 1087 | interpolate | 1 | power_below_1hz | 0.98 | 1.0051 | 0.9255 (G2S02) | 24% |
| 🟡 | 1088 | interpolate | 1 | power_below_1hz | 0.98 | 1.0058 | 0.9282 (G2S02) | 24% |
| 🟡 | 3216 | mean | 20.2429 | power_below_1hz | 0.98 | 0.9988 | 0.9031 (G3S10) | 30% |
| 🟡 | 3251 | interpolate | 1.9996 | power_below_1hz | 0.98 | 1.0019 | 0.9508 (G3S15) | 11% |
| 🟡 | 3610 | interpolate | 1.9996 | power_below_1hz | 0.98 | 0.9985 | 0.9318 (G3S15) | 24% |
| 🟡 | 27 | interpolate | 10 | quantile_error | 0.01 | 0.0444 | 0.0821 (G3S09) | 100% |
| 🟡 | 91 | mean | 50 | quantile_error | 0.01 | 0.0055 | 0.0169 (G1S13) | 22% |
| 🟡 | 92 | mean | 50 | quantile_error | 0.01 | 0.0107 | 0.0231 (G1S13) | 59% |
| 🟡 | 100 | interpolate | 1.9996 | quantile_error | 0.01 | 0.0135 | 0.0198 (G1S14) | 98% |
| 🟡 | 101 | interpolate | 1.9996 | quantile_error | 0.01 | 0.0202 | 0.0332 (G1S08) | 100% |
| 🟡 | 102 | interpolate | 1.9996 | quantile_error | 0.01 | 0.0127 | 0.0196 (G3S07) | 89% |
| 🟡 | 103 | interpolate | 0.9998 | quantile_error | 0.01 | 0.0083 | 0.0202 (G3S14) | 28% |
| 🟡 | 117 | interpolate | 1 | quantile_error | 0.01 | 0.0114 | 0.0714 (G1S03) | 78% |
| 🟡 | 118 | interpolate | 1 | quantile_error | 0.01 | 0.0112 | 0.0637 (G1S03) | 85% |
| 🟡 | 157 | interpolate | 1.9996 | quantile_error | 0.01 | 0.0298 | 0.0689 (G2S08) | 98% |
| 🟡 | 184 | interpolate | 10 | quantile_error | 0.01 | 0.0402 | 0.1921 (G3S12) | 98% |
| 🟡 | 512 | mean | 50 | quantile_error | 0.01 | 0.0086 | 0.0277 (G3S15) | 28% |
| 🟡 | 513 | mean | 50 | quantile_error | 0.01 | 0.0100 | 0.0261 (G1S13) | 54% |
| 🟡 | 514 | mean | 50 | quantile_error | 0.01 | 0.0308 | 0.0600 (G3S05) | 100% |
| 🟡 | 526 | interpolate | 10 | quantile_error | 0.01 | 0.0023 | 0.2402 (G3S01) | 46% |
| 🟡 | 641 | interpolate | 10 | quantile_error | 0.01 | 0.0147 | 0.0685 (G1S13) | 89% |
| 🟡 | 905 | interpolate | 9.98004 | quantile_error | 0.01 | 0.0248 | 0.0322 (G3S06) | 100% |
| 🟡 | 906 | interpolate | 9.98004 | quantile_error | 0.01 | 0.0244 | 0.0338 (G3S17) | 100% |
| 🟡 | 907 | interpolate | 9.98004 | quantile_error | 0.01 | 0.0291 | 0.0385 (G3S07) | 100% |
| 🟡 | 908 | interpolate | 9.98004 | quantile_error | 0.01 | 0.0317 | 0.0398 (G3S04) | 100% |
| 🟡 | 1087 | interpolate | 1 | quantile_error | 0.01 | 0.0197 | 0.0749 (G1S01) | 100% |
| 🟡 | 1088 | interpolate | 1 | quantile_error | 0.01 | 0.0211 | 0.0849 (G1S01) | 100% |
| 🟡 | 1209 | interpolate | 10 | quantile_error | 0.01 | 0.0075 | 0.0152 (G3S09) | 20% |
| 🟡 | 1242 | interpolate | 10 | quantile_error | 0.01 | 0.0073 | 0.0114 (G3S17) | 13% |
| 🟡 | 1717 | interpolate | 10 | quantile_error | 0.01 | 0.0438 | 0.0563 (G1S08) | 100% |
| 🟡 | 2432 | mean | 50 | quantile_error | 0.01 | 0.0095 | 0.0261 (G1S17) | 37% |
| 🟡 | 2659 | mean | 20.2429 | quantile_error | 0.01 | 0.0212 | 0.0655 (G3S17) | 76% |
| 🟡 | 3216 | mean | 20.2429 | quantile_error | 0.01 | 0.0026 | 0.1675 (G1S08) | 37% |
| 🟡 | 3251 | interpolate | 1.9996 | quantile_error | 0.01 | 0.0163 | 0.0357 (G1S13) | 96% |
| 🟡 | 3357 | mean | 50 | quantile_error | 0.01 | 0.0175 | 0.0500 (G3S04) | 76% |
| 🟡 | 3610 | interpolate | 1.9996 | quantile_error | 0.01 | 0.0116 | 0.0204 (G2S01) | 76% |
| 🟡 | 5313 | interpolate | 10 | quantile_error | 0.01 | 0.0069 | 0.0520 (G3S12) | 28% |
| 🟡 | 5398 | mean | 50 | quantile_error | 0.01 | 0.0333 | 0.1000 (G3S06) | 100% |
| 🟡 | 907 | interpolate | 9.98004 | variance_retained | 0.95 | 0.9316 | 0.9078 (G1S05) | 100% |
| 🟡 | 908 | interpolate | 9.98004 | variance_retained | 0.95 | 0.9224 | 0.9015 (G2S04) | 100% |

## Step-channel changes shorter than one bin

Not representable on any 10 Hz grid; reported, not failed.

| SPN | Total over drivers |
|--:|--:|
| 523 | 0 |
| 524 | 1 |
| 573 | 58 |
| 574 | 3 |
| 2945 | 0 |
| 4816 | 0 |

Empty bins in averaged channels: median 0.000%, worst 7.258%.

## Every channel, medians over drivers

| SPN | Method | Hz | <1 Hz power | Variance | Aliased | Quantile err. | Invented | On time | Lag | Fill ratio |
|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 27 | interpolate | 10 | 1.0000 | 0.9919 | – | 0.0444 | – | – | 0.0000 | 0.1048 |
| 84 | interpolate | 10 | 1.0000 | 0.9999 | – | 0.0005 | – | – | 0.0000 | 0.1055 |
| 91 | mean | 50 | 0.9996 | 0.9989 | 0.0001 | 0.0055 | – | – | 0.0000 | 0.0274 |
| 92 | mean | 50 | 0.9995 | 0.9967 | 0.0003 | 0.0107 | – | – | 0.0000 | 0.0274 |
| 100 | interpolate | 1.9996 | 0.9963 | 0.9924 | – | 0.0135 | – | – | 0.0000 | 0.5039 |
| 101 | interpolate | 1.9996 | 0.9920 | 0.9861 | – | 0.0202 | – | – | 0.0000 | 0.5039 |
| 102 | interpolate | 1.9996 | 0.9971 | 0.9951 | – | 0.0127 | – | – | 0.0000 | 0.5039 |
| 103 | interpolate | 0.9998 | 0.9902 | 0.9908 | – | 0.0083 | – | – | 0.0000 | 0.5017 |
| 117 | interpolate | 1 | 1.0076 | 0.9991 | – | 0.0114 | – | – | 0.0000 | 0.5032 |
| 118 | interpolate | 1 | 1.0063 | 0.9990 | – | 0.0112 | – | – | 0.0000 | 0.5032 |
| 132 | mean | 20.2429 | 0.9999 | 0.9994 | 0.0000 | 0.0019 | – | – | 0.0000 | 0.0562 |
| 157 | interpolate | 1.9996 | 0.9814 | 0.9749 | – | 0.0298 | – | – | 0.0000 | 0.5036 |
| 161 | mean | 100 | 0.9998 | 0.9998 | 0.0000 | 0.0010 | – | – | 0.0000 | 0.0135 |
| 183 | interpolate | 10 | 1.0000 | 0.9950 | – | 0.0068 | – | – | 0.0000 | 0.1054 |
| 184 | interpolate | 10 | 1.0000 | 0.9939 | – | 0.0402 | – | – | 0.0000 | 0.1054 |
| 187 | interpolate | 10 | 1.0000 | 0.9992 | – | 0.0038 | – | – | 0.0000 | 0.1058 |
| 190 | mean | 50 | 0.9997 | 0.9994 | 0.0000 | 0.0019 | – | – | 0.0000 | 0.0277 |
| 191 | mean | 100 | 0.9999 | 0.9999 | 0.0000 | 0.0006 | – | – | 0.0000 | 0.0135 |
| 512 | mean | 50 | 0.9996 | 0.9987 | 0.0001 | 0.0086 | – | – | 0.0000 | 0.0277 |
| 513 | mean | 50 | 0.9996 | 0.9975 | 0.0002 | 0.0100 | – | – | 0.0000 | 0.0277 |
| 514 | mean | 50 | 0.9995 | 0.9934 | 0.0004 | 0.0308 | – | – | 0.0000 | 0.0278 |
| 523 | step | 10 | – | – | – | – | 0.0000 | 1.0000 | – | 0.1039 |
| 524 | step | 10 | – | – | – | – | 0.0000 | 1.0000 | – | 0.1039 |
| 526 | interpolate | 10 | 0.9999 | 0.9988 | – | 0.0023 | – | – | 0.0000 | 0.1039 |
| 573 | step | 100 | – | – | – | – | 0.0000 | 1.0000 | – | 0.0135 |
| 574 | step | 100 | – | – | – | – | 0.0000 | 1.0000 | – | 0.0135 |
| 641 | interpolate | 10 | 1.0000 | 0.9836 | – | 0.0147 | – | – | 0.0000 | 0.1067 |
| 904 | interpolate | 9.98004 | 1.0009 | 0.9999 | – | 0.0009 | – | – | 0.0000 | 0.1056 |
| 905 | interpolate | 9.98004 | 1.0001 | 0.9747 | – | 0.0248 | – | – | 0.0000 | 0.1056 |
| 906 | interpolate | 9.98004 | 1.0000 | 0.9744 | – | 0.0244 | – | – | 0.0000 | 0.1056 |
| 907 | interpolate | 9.98004 | 1.0002 | 0.9316 | – | 0.0291 | – | – | 0.0000 | 0.1056 |
| 908 | interpolate | 9.98004 | 0.9999 | 0.9224 | – | 0.0317 | – | – | 0.0000 | 0.1056 |
| 1087 | interpolate | 1 | 1.0051 | 0.9988 | – | 0.0197 | – | – | 0.0000 | 0.5023 |
| 1088 | interpolate | 1 | 1.0058 | 0.9988 | – | 0.0211 | – | – | 0.0000 | 0.5023 |
| 1209 | interpolate | 10 | 1.0000 | 0.9939 | – | 0.0075 | – | – | 0.0000 | 0.1063 |
| 1242 | interpolate | 10 | 1.0000 | 0.9973 | – | 0.0073 | – | – | 0.0000 | 0.1063 |
| 1717 | interpolate | 10 | 1.0000 | 0.9973 | – | 0.0438 | – | – | 0.0000 | 0.1066 |
| 2432 | mean | 50 | 0.9996 | 0.9976 | 0.0002 | 0.0095 | – | – | 0.0000 | 0.0277 |
| 2659 | mean | 20.2429 | 0.9998 | 0.9961 | 0.0002 | 0.0212 | – | – | 0.0000 | 0.0562 |
| 2945 | step | 10 | – | – | – | – | 0.0000 | 1.0000 | – | 0.1046 |
| 3216 | mean | 20.2429 | 0.9988 | 0.9997 | 0.0000 | 0.0026 | – | – | 0.0000 | 0.1003 |
| 3251 | interpolate | 1.9996 | 1.0019 | 0.9961 | – | 0.0163 | – | – | 0.0000 | 0.5033 |
| 3357 | mean | 50 | 0.9988 | 0.9874 | 0.0011 | 0.0175 | – | – | 0.0000 | 0.0274 |
| 3610 | interpolate | 1.9996 | 0.9985 | 0.9953 | – | 0.0116 | – | – | 0.0000 | 0.5037 |
| 4816 | step | 100 | – | – | – | – | 0.0000 | 1.0000 | – | 0.0135 |
| 5052 | mean | 50 | 1.0002 | 0.9992 | 0.0000 | 0.0045 | – | – | 0.0000 | 0.1023 |
| 5313 | interpolate | 10 | 1.0000 | 0.9946 | – | 0.0069 | – | – | 0.0000 | 0.1048 |
| 5398 | mean | 50 | 0.9993 | 0.9907 | 0.0006 | 0.0333 | – | – | 0.0000 | 0.0274 |
| 7319 | interpolate | 10 | 1.0000 | 0.9999 | – | 0.0005 | – | – | 0.0000 | 0.1045 |
