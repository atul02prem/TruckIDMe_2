# Exclusions audit — every exclusion re-measured from raw data

Produced by `QC/verify_exclusions.py`, from `data/raw_data/`, sharing no code with earlier QC; definitions in the script's docstring. 46 usable drivers for signals; all 49 for driver checks.

**49 🟢 · 6 🟡 · 1 🔴 · 1 ⚪ not verifiable here** over 57 exclusions.

## The three lists

- `config.EXCLUDE_SPNS`: 40 SPNs
- `build_tensors.EXCLUDED_SPNS`: 12 SPNs
- `exp17 GATE_EXCLUDED`: 1 SPNs
- **53 excluded SPNs in all**, no overlaps, every one assigned to a group below, none among the 49 model channels. ✅

## Not corroborated, or only partly (read first)

- 🟡 **SPN 110** (level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2): ρ with drive temperature +0.44; ρ with warm-up time +0.11; η² raw 0.078, window 0.100
- 🟡 **SPN 412** (level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2): ρ with drive temperature -0.49; ρ with warm-up time +0.34; η² raw 0.136, window 0.187
- 🟡 **SPN 3241** (level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2): ρ with drive temperature +0.23; ρ with warm-up time +0.45; η² raw 0.088, window 0.116
- 🟡 **SPN 4765** (level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2): ρ with drive temperature +0.23; ρ with warm-up time +0.45; η² raw 0.088, window 0.114
- 🟡 **SPN 108** (level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2): ρ with drive temperature -0.00; ρ with warm-up time -0.38; η² raw 0.743, window 0.802
- 🔴 **SPN 168** (level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2): ρ with drive temperature -0.21; ρ with warm-up time -0.06; η² raw 0.239, window 0.829
- 🟡 **SPN 986** (level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2): ρ with drive temperature +0.45; ρ with warm-up time -0.00; η² raw 0.100, window 0.427
- ⚪ **G1S04** (low CAN sampling rate): no file in data/raw_data: excluded upstream by the data provider (ORNL). Rests on their statement; cannot be re-measured here. Cohort pedal rate for reference: 50.0 Hz

## Drivers

| Driver | Basis | Re-measured | Flag |
|---|---|---|:-:|
| G1S04 | low CAN sampling rate | no file in data/raw_data: excluded upstream by the data provider (ORNL). Rests on their statement; cannot be re-measured here. Cohort pedal rate for reference: 50.0 Hz | ⚪ |
| G1S10 | canloggerTime defaulted to 2022-05-01; GPS rows duplicated | canloggerTime 2022-05-01, gpsTime 2024, CAN Time91 2024; duplicated GPS rows 50.0% (cohort median 0.0%) | 🟢 |
| G1S11 | canloggerTime defaulted to 2022-05-01; GPS rows duplicated | canloggerTime 2022-05-01, gpsTime 2024, CAN Time91 2024; duplicated GPS rows 50.0% (cohort median 0.0%) | 🟢 |
| G1S12 | canloggerTime defaulted to 2022-05-01; GPS rows duplicated | canloggerTime 2022-05-01, gpsTime 2024, CAN Time91 2024; duplicated GPS rows 50.0% (cohort median 0.0%) | 🟢 |

## 1a counters

Documented basis: cumulative counter: never decreases; η² = 1.000.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 245 | Total Vehicle Distance | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 244 | Trip Distance | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 918 | Trip Distance (High Resolution) | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 250 | Engine Total Fuel Used | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 182 | Engine Trip Fuel | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 247 | Engine Total Hours of Operation | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 235 | Engine Total Idle Hours | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 249 | Engine Total Revolutions | never decreases in 100.00% of changes; η² 1.000 | 🟢 |
| 236 | Engine Total Idle Fuel Used | never decreases in 100.00% of changes; η² 1.000 | 🟢 |

## 1a averages and levels

Documented basis: running average or trip-state level; η² 0.998–0.999.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 185 | Engine Average Fuel Economy | η² 0.999 | 🟢 |
| 1029 | Trip Average Fuel Rate | η² 0.999 | 🟢 |
| 96 | Fuel Level 1 | η² 0.998 | 🟢 |
| 1761 | Aftertreatment 1 Diesel Exhaust Fluid Tank Volume | η² 0.998 | 🟢 |

## 1b event signals

Documented basis: absent 83–92% of the drive (4206/4207 also protocol metadata).

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 898 | Engine Requested Speed/Speed Limit | silent 85.5% of the drive; 3406 distinct value(s) | 🟢 |
| 518 | Engine Requested Torque/Torque Limit | silent 85.5% of the drive; 122 distinct value(s) | 🟢 |
| 4191 | Engine Requested Torque (Fractional) | silent 85.5% of the drive; 1 distinct value(s) | 🟢 |
| 3544 | Time Remaining in Engine Operating State | silent 84.3% of the drive; 1 distinct value(s) | 🟢 |
| 4206 | Message Counter | silent 85.5% of the drive; 1 distinct value(s) | 🟢 |
| 4207 | Message Checksum | silent 85.5% of the drive; 1 distinct value(s) | 🟢 |

## 1c audit iteration 1

Documented basis: trip fingerprint: η² 0.937–0.986.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 3721 | Aftertreatment 1 Diesel Particulate Filter Time Since Last A | η² 0.937 | 🟢 |
| 5466 | Aftertreatment 1 Diesel Particulate Filter Soot Load Regener | η² 0.948 | 🟢 |
| 3031 | Aftertreatment 1 Diesel Exhaust Fluid Tank Temperature 1 | η² 0.986 | 🟢 |
| 171 | Ambient Air Temperature | η² 0.968 | 🟢 |
| 1172 | Engine Turbocharger 1 Compressor Intake Temperature | η² 0.941 | 🟢 |

## 1d thermal family

Documented basis: level set by the day (ambient + warm-up): physics; 9 of 16 have η² < 0.2.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 105 | Engine Intake Manifold 1 Temperature | ρ with drive temperature +0.86; ρ with warm-up time -0.08; η² raw 0.731, window 0.750 | 🟢 |
| 110 | Engine Coolant Temperature | ρ with drive temperature +0.44; ρ with warm-up time +0.11; η² raw 0.078, window 0.100 | 🟡 |
| 177 | Transmission Oil Temperature 1 | ρ with drive temperature +0.41; ρ with warm-up time +0.99; η² raw 0.378, window 0.370 | 🟢 |
| 412 | Engine Exhaust Gas Recirculation 1 Temperature | ρ with drive temperature -0.49; ρ with warm-up time +0.34; η² raw 0.136, window 0.187 | 🟡 |
| 1136 | Engine ECU Temperature | ρ with drive temperature +0.60; ρ with warm-up time +0.95; η² raw 0.569, window 0.568 | 🟢 |
| 3241 | Aftertreatment 1 Exhaust Temperature 1 | ρ with drive temperature +0.23; ρ with warm-up time +0.45; η² raw 0.088, window 0.116 | 🟡 |
| 3242 | Aftertreatment 1 Diesel Particulate Filter Intake Temperatur | ρ with drive temperature +0.31; ρ with warm-up time +0.58; η² raw 0.164, window 0.176 | 🟢 |
| 3246 | Aftertreatment 1 Diesel Particulate Filter Outlet Temperatur | ρ with drive temperature +0.34; ρ with warm-up time +0.74; η² raw 0.166, window 0.168 | 🟢 |
| 4360 | Aftertreatment 1 SCR Intake Temperature | ρ with drive temperature +0.25; ρ with warm-up time +0.89; η² raw 0.142, window 0.140 | 🟢 |
| 4363 | Aftertreatment 1 SCR Outlet Temperature | ρ with drive temperature +0.29; ρ with warm-up time +0.87; η² raw 0.127, window 0.124 | 🟢 |
| 4765 | Aftertreatment 1 Diesel Oxidation Catalyst Intake Temperatur | ρ with drive temperature +0.23; ρ with warm-up time +0.45; η² raw 0.088, window 0.114 | 🟡 |
| 5862 | Aftertreatment 1 SCR Intermediate Temperature | ρ with drive temperature +0.25; ρ with warm-up time +0.89; η² raw 0.142, window 0.141 | 🟢 |
| 108 | Barometric Pressure | ρ with drive temperature -0.00; ρ with warm-up time -0.38; η² raw 0.743, window 0.802 | 🟡 |
| 168 | Battery Potential / Power Input 1 | ρ with drive temperature -0.21; ρ with warm-up time -0.06; η² raw 0.239, window 0.829 | 🔴 |
| 975 | Engine Fan 1 Estimated Percent Speed | ρ with drive temperature +0.82; ρ with warm-up time -0.05; η² raw 0.319, window 0.594 | 🟢 |
| 986 | Engine Fan 1 Requested Percent Speed | ρ with drive temperature +0.45; ρ with warm-up time -0.00; η² raw 0.100, window 0.427 | 🟡 |

## S1 5015

Documented basis: one value in every sample.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 5015 | Momentary Engine Maximum Power Enable | 1 distinct value(s) in any drive | 🟢 |

## S1 sensor status

Documented basis: 'not available' 0–26% per drive, 57.7% of it in the first 10% of the drive (sensor warm-up).

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 3229 | Aftertreatment 1 Outlet Gas Sensor 1 at Temperature | 'not available' 0.0%–26.2% per drive; 56.7% of it in the first 10% | 🟢 |
| 3230 | Aftertreatment 1 Outlet NOx 1 Reading Stable | 'not available' 0.0%–26.2% per drive; 56.7% of it in the first 10% | 🟢 |
| 3231 | Aftertreatment 1 Outlet Wide-Range Percent Oxygen 1 Reading  | 'not available' 0.0%–26.2% per drive; 56.7% of it in the first 10% | 🟢 |
| 3232 | Aftertreatment 1 Outlet Gas Sensor 1 Heater Preliminary FMI | 'not available' 0.0%–26.2% per drive; 56.7% of it in the first 10% | 🟢 |

## S1 3239

Documented basis: dew point: meteorology (physics).

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 3239 | Aftertreatment 2 Intake Dew Point | 2 states; ρ with drive temperature +nan | 🟢 |

## S1 2978

Documented basis: parasitic losses: thermal load; window η² 0.665.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 2978 | Estimated Engine Parasitic Losses - Percent Torque | window η² 0.574 (raw 0.244) | 🟢 |

## S1 515

Documented basis: ECU setpoint, one value 99.22% of samples.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 515 | Engine's Desired Operating Speed | one value in 99.22% of samples | 🟢 |

## S1 4154

Documented basis: 9.31% of samples outside the legal 0–0.875% range.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 4154 | Actual Engine - Percent Torque (Fractional) | 9.31% of samples outside the legal range | 🟢 |

## S3 51

Documented basis: one value 98.35% of a typical drive.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 51 | Engine Throttle Valve 1 Position 1 | one value in 98.33% of samples | 🟢 |

## S3 3030

Documented basis: multi-second blackouts in every drive, median worst gap 6.26 s.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 3030 | Transmission Torque Converter Ratio | 5–25 gaps over 2 s per drive; median worst gap 6.26 s | 🟢 |

## S3 2979

Documented basis: 'not available' sentinel in 28.57% of samples.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 2979 | Vehicle Acceleration Rate Limit Status | 'not available' in 28.57% of samples | 🟢 |

## S7 3226

Documented basis: silent for long stretches, median longest gap 368 s.

| SPN | Signal | Re-measured | Flag |
|--:|---|---|:-:|
| 3226 | Aftertreatment 1 Outlet NOx 1 | median longest gap 368 s | 🟢 |
