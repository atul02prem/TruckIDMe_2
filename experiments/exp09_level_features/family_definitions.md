# exp09 — channel families for the level-feature breakdown

Fixed **before any family result**. Each of the 50 model channels is assigned
by **what sets its value**, following the causal chain

```
driver request → engine response → driveline → vehicle motion
                       ↑
        engine condition, aftertreatment state, air-brake supply
        (set by history and conditions, not by the current request)
```

**Citations.** `L###` is the line in `pdftotext -layout
DriverIDSQLiteCSVDataDictionary.pdf` (the dataset's own data dictionary, in the
repo root) where the SPN's definition starts. Quoted text is from that
definition. Statements marked *(reasoning)* are engineering reasoning, not in
the dictionary, and are the judgment calls a reviewer can contest.

## Correction to exp05's `actuated11`

exp05 treated 11 channels as driver-actuated. By the dictionary, only three
are clearly operator inputs (91, 512, 7319); two are gear (523, 524), driver-set
only on a manual transmission, which is not verified; and six are not driver
actions:

| SPN | Dictionary | Why it is not a driver action |
|---|---|---|
| 117 | "Gage pressure of air in the primary, or **supply side**, of the air brake system" (L315) | reservoir supply pressure |
| 118 | "… in the secondary, or service side, of the air brake system" (L320) | system pressure, not pedal input |
| 1087 | "pneumatic pressure in the primary service brake **circuit or reservoir**" (L681) | reservoir pressure |
| 1088 | "… secondary service brake **circuit or reservoir**" (L687) | reservoir pressure |
| 2945 | "Signal from **transmission control unit** indicating which shift console … it currently considers as the active shift selector input" (L83) | controller state |
| 574 | "ACTIVE during the entire time that **the transmission controls the vehicle** during a shift" (L751) | controller state |

The exp05 finding ("11 actuated < 11 random") therefore tested a mixed set, not
driver commands. See the note at the end.

## Families

### 1. `driver_request` (4) — set by the operator

| SPN | Dictionary | Reason |
|---|---|---|
| 91 | "ratio of actual position of the **operator's** … request input device (most commonly an accelerator pedal)" (L72) | direct operator input |
| 512 | "The requested torque output of the engine **by the driver** … operator (via the accelerator pedal), cruise control and/or road speed limit governor" (L337) | operator request; includes cruise and the speed governor |
| 7319 | "the vehicle speed that the cruise control algorithm is currently using as its cruise control **set point**" (L331) | operator-chosen set point |
| 187 | "Rotational velocity **selected by operator** for device used to transmit engine power to auxiliary equipment" (L651) | operator-set; *(reasoning)* likely near-constant in this study |

### 2. `engine_response` (17) — the engine realising the request

| SPN | Dictionary | Reason |
|---|---|---|
| 92 | "ratio of actual engine percent torque … to maximum indicated torque available at the current engine speed" (L487) | delivered load |
| 513 | "The calculated output torque of the engine" (L92) | delivered torque |
| 2432 | "requested torque output of the engine by all **dynamic internal inputs**, including smoke control, noise control and … governing" (L374) | the engine controller's own demand |
| 190 | "Actual engine speed" (L528) | |
| 183 | "Amount of fuel consumed by engine per unit of time" (L447) | |
| 184 | "Current fuel economy at current vehicle velocity" (L452) | |
| 1242 | "Estimate of the power developed by the engine" (L614) | |
| 102 | "gage pressure measurement of the air intake manifold" (L465) | air path (boost) |
| 103 | "Rotational velocity of rotor in the turbocharger" (L575) | air path |
| 132 | "Mass flow rate of fresh air entering the engine air intake" (L458) | air path |
| 641 | "Actuator that controls the variable geometry turbocharger geometry" (L580) | air-path control command |
| 157 | "gage pressure of fuel in the primary … metering rail" (L441) | fuel system |
| 5313 | "commanded set point value for the engine fuel rail gage pressure" (L326) | fuel-system command |
| 27 | "position of the exhaust gas recirculation valve" (L412) | EGR control |
| 2659 | "Flow rate of gas through the EGR system" (L399) | EGR flow |
| 1209 | "Gage pressure of the exhaust gases as measured at the turbine intake of the turbocharger" (L391) | engine-out exhaust |
| 3216 | "combined NO and NO2 in the exhaust … located at the **intake of the SCR** system" (L384) | engine-out NOx, *before* aftertreatment |

### 3. `engine_condition` (6) — losses and limits, not delivered output

| SPN | Dictionary | Reason |
|---|---|---|
| 514 | "torque required by the basic engine itself … frictional and thermodynamic loss … losses of fuel, oil and cooling pumps" (L643) | engine losses; *(reasoning)* friction falls as oil warms, so it tracks warm-up and ambient temperature |
| 5398 | "estimated amount of torque loss due to the engine air handling system" (L597) | pumping loss |
| 3357 | "maximum amount of torque that the engine can immediately deliver … shall take into consideration **all engine torque derates**" (L120) | a limit; *(reasoning)* derates depend on conditions |
| 1717 | "maximum amount of torque that the retarder can immediately deliver" (L132) | a limit |
| 100 | "Gage pressure of oil in engine lubrication system" (L481) | *(reasoning)* varies with oil temperature and viscosity |
| 101 | "gage pressure inside engine crankcase" (L369) | engine condition |

### 4. `driveline` (10) — transmission controller and shafts

| SPN | Dictionary | Reason |
|---|---|---|
| 161 | "Rotational velocity of the primary shaft transferring power into the first transmission" (L706) | |
| 191 | "Calculated speed of the transmission 1 output shaft" (L713) | |
| 5052 | "Rotational velocity of the input to a transmission's master clutch or torque converter" (L724) | |
| 526 | "Actual ratio of input shaft speed to output shaft speed" (L718) | |
| 523 | "The gear currently engaged in the transmission" (L731) | *(reasoning)* driver-chosen only on a manual transmission; the transmission type is **not verified** |
| 524 | "The gear that the transmission will attempt to achieve during the current shift" (L745) | as 523 |
| 574 | "ACTIVE during the entire time that **the transmission controls the vehicle** during a shift" (L751) | controller state |
| 573 | "whether the torque converter lockup is engaged" (L765) | controller state |
| 4816 | "whether … the torque converter lock up clutch is transitioning" (L774) | controller state |
| 2945 | "Signal from **transmission control unit** …" (L83) | controller state |

### 5. `vehicle_motion` (6) — how the truck moves

| SPN | Dictionary | Reason |
|---|---|---|
| 84 | "Speed of the vehicle as calculated from wheel or tailshaft speed" (L815) | outcome of driving and road |
| 904 | "The average speed of the two front wheels" (L605) | |
| 905 | "speed of the front axle, left wheel relative to the front axle speed" (L657) | *(reasoning)* relative wheel speeds reflect cornering and tyre radius |
| 906 | as 905, right wheel (L663) | |
| 907 | as 905, rear axle left wheel (L669) | |
| 908 | as 905, rear axle right wheel (L675) | |

### 6. `aftertreatment_state` (3) — downstream of the engine

| SPN | Dictionary | Reason |
|---|---|---|
| 3251 | "Exhaust differential pressure measured between the intake and exhaust of a **diesel particulate filter**" (L162) | *(reasoning)* rises with accumulated soot: history, not the current request |
| 3610 | "diesel particulate filter outlet gage pressure" (L175) | as 3251 |
| 3226 | "NO and NO2 in the exhaust **exiting the aftertreatment system**" (L236) | *(reasoning)* set by SCR conversion, which depends on catalyst temperature and reductant dosing |

### 7. `air_brake_supply` (4) — air system, not pedal application

117 (L315), 118 (L320), 1087 (L681), 1088 (L687): see the correction table.
*(reasoning)* Reservoir pressure cycles with the compressor governor and falls
with air use, so it reflects braking only indirectly.

**Check:** 4 + 17 + 6 + 10 + 6 + 3 + 4 = 50.

## Pre-registered reading

Metric: 46-way closed set, LDA + centroid, **inner validation**, 4 windows.
Control: five random channel sets of the same size from all 50. "Beats" means
by ≥ 2pp at ≥ 3 of 4 windows.

- **A — driving supported** if `driver_request` alone beats its size-matched
  random control.
- **B — state supported** if `state` = `engine_condition` + `aftertreatment_state`
  (9 channels) alone beats its size-matched random control, **or** dropping
  `state` from `level_only` costs ≥ 2pp.
- Every family alone and every family dropped is also reported.

This attributes accuracy to families; it cannot prove a leak. With one drive
per driver, no family can be cleared of the day by this design (C1).

## Note for exp05 and the deck

exp05's `actuated11` and the deck's wording "11 the driver commands" (slides
`space`, `exp05`) describe a set that is 3 operator inputs, 2 gear channels and
6 brake-air supply or transmission-controller channels. The exp05 result stands as measured; its
label should read "11 pedal, brake-air and transmission channels".
