# Micro-Actuator

An open-source, compact robot actuator. It pairs a two-stage planetary gearbox (`54.54:1`, `7.385:1` per stage) with a BE4108 380KV brushless motor and an AS5047P 14-bit encoder, driven by an ESP32 running SimpleFOC.

![Exploded view of the Micro-Actuator](microexploded.jpeg)

| Stall torque (`17.2 A`) | No-load speed (`24 V`) | Gear ratio | Reflected inertia |
|---|---|---|---|
| up to `22 N·m` `[CALC]` | `15.5 rad/s` (`148 RPM`) `[CALC]` | `54.55 : 1` `[MEAS]` | `0.0235 kg·m²` `[MEAS]` |

**Build it:** [CAD assembly (STEP)](Micro%20Actuator%201-50.step)

Every number is tagged by source: `[MEAS]` measured on our bench, `[CALC]` calculated from measurements, `[DS]` from a datasheet.

> **Tested only at low current so far.** The bench driver, an ESP32 FOC 20A board, can sense `±1.65 A`, so the bench reached `1.44 A` and `6.69 rad/s`. Torque at `17.2 A` and higher speeds are calculated from the measured back-EMF and resistance. Treat `22 N·m` as an upper limit: friction that grows with load is not included, and on our [Macro-Actuator](https://github.com/Island-Machines/macro-actuator) it takes more than a third of the torque.

## Bench performance

![Six charts: back-EMF, friction against speed, wind-up under light load, reflected inertia, position steps, and wasted current on the bench driver](performance/charts/performance_overview.png)

### Specifications

| Metric | Value | Source | Notes |
|---|---|---|---|
| Gear ratio | `54.549 : 1` (nominal `54.538:1`) | `[MEAS]` | Camera check over 3 output turns, `+0.020%` |
| Back-EMF at the output | `0.8678 ± 0.0080 V/(rad/s)` | `[MEAS]` | Phase peak, `±0.25` to `±3.0 rad/s` (chart a). The motor measures `346.5 RPM/V` against `380` `[DS]` |
| Torque per amp at the output | `1.302 N·m/A` | `[CALC]` | `1.5 ×` back-EMF, per amp of peak phase current, before gearbox friction |
| Tested stall torque (`1.44 A`) | `1.55 N·m`, `1.88 N·m` before friction | `[CALC]` | From the measured current `[MEAS]` |
| Stall torque (`17.2 A`) | up to `22.06 N·m`, `22.39 N·m` before friction | `[CALC]` | Less the friction measured without load |
| Motor constant at the output | `2.38 N·m/√W` | `[CALC]` | `22.06 N·m` at `85.6 W` of copper loss in the `0.193 Ω` winding |
| Top speed on the bench (`24 V`) | `6.69 rad/s` (`63.9 RPM`) | `[MEAS]` | Counter-clockwise; `5.93 rad/s` clockwise. Set by the bench driver, not the motor (chart f) |
| Reflected inertia (`armature`) | `0.0235 kg·m²` | `[MEAS]` | Swings at `1.0`, `1.6` and `2.4 Hz`; a second method gives `0.0233` (chart d) |
| Friction without load (`frictionloss`) | `0.328 ± 0.015 N·m` | `[MEAS]` | `0.252 A`; 8 speeds from `0.25` to `4.0 rad/s`, both directions (chart b) |
| Viscous damping (`damping`) | `0.100 ± 0.007 N·m·s/rad` | `[MEAS]` | Same test |
| Torque ripple (`1.0 rad/s`) | `0.068 N·m` RMS | `[MEAS]` | `0.052 A`, both directions |
| Gearbox stiffness, light load | `39.8 N·m/rad` | `[MEAS]` | `0.65–1.88 N·m`, about `8%` of rated torque, on 3D-printed gears (chart c) |
| Repeatability (`1σ`, `60°`) | `±0.014°` and `±0.018°` | `[MEAS]` | Clockwise and counter-clockwise, 5 cycles by camera |
| Lost motion on reversal (`60°`) | `0.049°` | `[MEAS]` | Unloaded, by camera |
| Resistance at stall | `0.261 ± 0.013 Ω` | `[MEAS]` | Motor winding `0.193 Ω` `[DS]` plus driver and wires |
| Pole pairs, encoder | `11`, `16,384` counts per turn | `[DS]` | DengFOC AS5047P board over SPI |

### Torque and speed

![Calculated torque and power against speed at 24, 22.2 and 12 V with a 17.2 A limit, with the small area tested on the bench shaded](performance/charts/torque_speed_envelope.png)

| Supply | No-load speed | Corner speed (`17.2 A`) | Peak power |
|---|---|---|---|
| `24 V` | `15.53 rad/s` (`148.3 RPM`) | `10.79 rad/s` (`103.0 RPM`) | `226 W` |
| `22.2 V` (6S battery) | `14.36 rad/s` (`137.1 RPM`) | `9.59 rad/s` (`91.6 RPM`) | `202 W` |
| `12 V` | `7.73 rad/s` (`73.8 RPM`) | `2.80 rad/s` (`26.8 RPM`) | `66 W` |

All `[CALC]` from the measured back-EMF and resistance, less the friction measured without load.

### Position steps

Measured at `24 V` with SimpleFOC gains `P_angle = 8.0`, velocity `P = 0.08, I = 0.5` and current `P = 0.05, I = 10.0` (chart e). The motor speed limit is `80 rad/s` by default.

| Setup | Step | Rise (`10–90%`) | Settling (`2%`) | Overshoot | Peak speed | Peak current |
|---|---|---|---|---|---|---|
| Bare output, default speed limit | `90°` | `831 ms` | `1,200 ms` | `0.00%` | `1.72 rad/s` | `0.82 A` |
| Bare output, limit `250 rad/s` | `10°` | `170 ms` | `294 ms` | `0.00%` | `1.19 rad/s` | `0.73 A` |
| Bare output, limit `250 rad/s` | `30°` | `228 ms` | `804 ms` | `0.00%` | `2.41 rad/s` | `0.92 A` |
| Bare output, limit `250 rad/s` | `90°` | `378 ms` | over `1,100 ms` | `22.73%` | `4.12 rad/s` | `1.20 A` |
| `100 mm` arm, limit `600 rad/s` | `10°` | `186 ms` | `298 ms` | `0.37%` | `1.02 rad/s` | `1.25 A` |
| `100 mm` arm, limit `600 rad/s` | `30°` | `335 ms` | `633 ms` | `0.00%` | `1.57 rad/s` | `1.70 A` |
| `100 mm` arm, limit `600 rad/s` | `90°` | `662 ms` | `970 ms` | `1.05%` | `2.20 rad/s` | `1.93 A` |

Keep the default speed limit for large steps. With it raised, the slow current loop (`I = 10.0`) can't follow the back-EMF while braking, and the bare output overshoots by `23%`.

### Camera check

![Three charts: camera minus encoder angle over three output turns, camera error returning to 60 degrees, and gearbox twist against clamp tilt](performance/charts/optical_validation.png)

A fixed 1080p camera filmed the output, the housing screws and the test arm, so the results don't rely on the motor's encoder alone.

- **a: gear ratio.** Brass inserts followed over 3 output turns gave `54.549 : 1`. The two angles differ by `0.70°` RMS along the way.
- **b: repeatability.** Five returns to `60°` from each side. The gap between the two sides, `0.049°`, is the lost motion.
- **c: stiffness.** With the `100 mm` arm pressed on the desk at `1.88 N·m`, the gearbox twisted `2.09°` and the clamp tilted `0.56°`. After unloading, `0.81°` of twist remained.

## Simulation model

[simulation-model.json](performance/simulation-model.json) holds the measured values for robot simulators, in the format of [FOC Actuator Bench](https://github.com/Island-Machines/foc-actuator-bench). `armature`, `frictionloss` and `damping` are MuJoCo's names, and [Island Studio](https://github.com/Island-Machines/island-studio) uses the same three. Speeds are for a `22.2 V` battery; the file also has `24 V` and `12 V`.

```json
{
  "gear_ratio": 54.5493,
  "torque_constant": 1.3017,
  "peak_torque": 22.06,
  "no_load_speed": 14.3609,
  "corner_speed": 9.5883,
  "armature": 0.02352,
  "frictionloss": 0.3277,
  "damping": 0.1002,
  "stiffness": 39.8
}
```

## Files

| Path | Contents |
|---|---|
| [performance/bench-summary.json](performance/bench-summary.json) | Every result with its source tag |
| [performance/simulation-model.json](performance/simulation-model.json) | Simulation model for three voltages |
| [performance/plot_results.py](performance/plot_results.py) | Redraws the charts: `python performance/plot_results.py` (needs `matplotlib` and `numpy`) |
| [raw/friction_sweep_mt2.csv](performance/raw/friction_sweep_mt2.csv) | Speed, friction, back-EMF and d-axis current, 21 points |
| [raw/stall_1_45A.csv](performance/raw/stall_1_45A.csv) | Stall from `0` to `1.44 A` and back, with clamp tilt by camera |
| [raw/inertia_sine_3freq.csv](performance/raw/inertia_sine_3freq.csv) | Swings at 3 frequencies |
| [raw/step_response_bare_mt2.csv](performance/raw/step_response_bare_mt2.csv) | Position steps, bare output |
| [raw/step_response_arm.csv](performance/raw/step_response_arm.csv) | Position steps with the `100 mm` arm |
| [raw/optical_3rev_gear_ratio.csv](performance/raw/optical_3rev_gear_ratio.csv) | Camera and encoder angles over 3 output turns |
| [raw/optical_repeatability_bare.csv](performance/raw/optical_repeatability_bare.csv) | Five returns to `60°` from each side |

## Test conditions

- **Setup:** ESP32 FOC 20A board (IR2104 drivers, INA240 sensing on `0.02 Ω` shunts) at `24 V`, SimpleFOC 2.4.0 in `foc_current` mode at `7.02 kHz`. Tested on 15 December 2026.
- **Speed limit on the bench:** above about `550 Hz` electrical, the driver's timing lags and pushes current into the wrong axis (chart f), which trips its `1.65 A` limit past `6.69 rad/s`.
- **Not measured yet:** torque at the output with a force gauge, stall torque and stiffness above `2 N·m`, and heating (the bench board has no temperature sensors).

## License

Copyright (c) 2026 Island Machines.

This repository is licensed under the **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)** license for non-commercial, educational, and research use. See [LICENSE](LICENSE).

Commercial manufacturing, resale, or commercial derivative use requires a separate written commercial license from Island Machines. See [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) or contact **hello@islandmachines.dev**. No express or implied patent or industrial design rights are granted.

Contributions are governed by [CLA.md](CLA.md) (see [CONTRIBUTING.md](CONTRIBUTING.md)).

Building your own Micro actuator for non-commercial use? Please name your workshop as the maker. You can credit Island Machines™ and describe compatibility with Luma-1™ without implying official endorsement. See our [brand guidelines](https://github.com/Island-Machines/.github/blob/main/profile/README.md#brand-use).
