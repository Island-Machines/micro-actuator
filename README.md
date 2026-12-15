# Micro-Actuator

A compact, open-source robotic actuator featuring a 54.54:1 (`7.385²:1`) two-stage planetary gearbox paired with a BE4108 380KV brushless motor and an AS5047P 14-bit SPI magnetic encoder, bench-tested on an ESP32 FOC 20A SimpleFOC controller.

![Exploded view of the Micro-Actuator](microexploded.jpeg)

Download the CAD assembly at [Micro Actuator 1-50.step](Micro%20Actuator%201-50.step).

## Bench Performance

![Micro-Actuator 54.54:1 bench performance overview](performance/charts/performance_overview.png)

All figures below are tagged by source: `[MEAS]` bench-measured, `[CALC]` derived from measured values, and `[DS]` from component specifications.

> **Bench controller note:** Bench characterization was performed at `24.0 V` on an `ESP32 FOC 20A` (`IR2104` + `INA240`, `0.02 Ω` inline shunts, `50 V/V` gain, SimpleFOC `2.4.0` `MT2 foc_current` at `7.02 kHz` loop rate). The inline shunt stage limits measured phase current to `±1.65 A` (`1.485 A` firmware cap), and uncompensated `d`-axis phase lag above `~550 Hz` electrical caps continuous ESP32 speed at `6.69 rad/s`. Rated `17.2 A` (`Isla JD-1`) stall torque and `22.2 V` (6S) speed envelopes below are projected `[CALC]` directly from measured back-EMF (`Ke`) and effective stall resistance (`R_eff`).

### Specifications

| Metric | Value | Source | Conditions / Notes |
|---|---|---|---|
| Gear ratio | `54.549 : 1` (nominal `54.538:1`) | `[MEAS]` | Optical 3-revolution flat brass-insert check (`7.385²:1`, `+0.020%`) |
| Back-EMF constant ($K_{e,\text{out}}$, SVPWM peak) | `0.8678 ± 0.0080 V/(rad/s)` | `[MEAS]` | Bidirectional `MT2` sweep (`±0.25–±3.0 rad/s`, `KV_meas = 346.5 RPM/V` vs `380 KV` `[DS]`) |
| Output torque constant ($K_{\text{out}}$) | `1.302 N·m/A` | `[CALC]` | `1.5 × K_e,out` per amplitude-invariant FOC peak `I_q` amp (`K_t,mot = 0.02387 N·m/A`) |
| Bench verified stall torque (`1.443 A`) | `1.88 N·m` em (`1.55 N·m` net) | `[MEAS]` / `[CALC]` | Blocked desk stall at `1.443 A` (`0.60 W` motor copper loss, `ESP32 FOC 20A` shunt cap) |
| Projected rated stall torque (`17.2 A`) | `22.06 N·m` net (`22.39 N·m` em) | `[CALC]` | Scaled to `17.2 A` `Isla JD-1` continuous current minus `0.33 N·m` Coulomb friction |
| Motor constant (output) | `2.38 N·m/√W` | `[CALC]` | `22.06 N·m` net stall torque at `85.6 W` motor copper loss (`1.5 × I² × 0.193 Ω`) |
| Bench continuous speed (`ESP32 FOC 20A`, `24 V`) | `6.69 rad/s` (`63.9 RPM`) | `[MEAS]` | `7.02 kHz` `MT2` loop (`5.93 rad/s` CW / `6.69 rad/s` CCW before `I_d` hits `1.65 A` limit) |
| Projected no-load speed (`24.0 V`) | `15.53 rad/s` (`148.3 RPM`) | `[CALC]` | From measured `K_e,out` and `R_eff` under SVPWM (`13.86 V` phase peak) |
| Projected no-load speed (`22.2 V` 6S) | `14.36 rad/s` (`137.1 RPM`) | `[CALC]` | From measured `K_e,out` and `R_eff` under SVPWM (`12.82 V` phase peak) |
| Projected corner speed (`22.2 V` 6S, `17.2 A`) | `9.59 rad/s` (`91.6 RPM`) | `[CALC]` | Full `22.06 N·m` net torque up to corner speed (`202 W` peak mechanical power) |
| Reflected inertia (`armature`) | `0.0235 kg·m²` | `[MEAS]` | 3-frequency sinusoidal swing (`1.0 / 1.6 / 2.4 Hz`, time-domain OLS `0.0233 kg·m²`) |
| Coulomb friction (`frictionloss`) | `0.328 ± 0.015 N·m` | `[MEAS]` | `1.49%` of projected `22.06 N·m` rated torque (`0.252 A` across `0.25–4.0 rad/s`) |
| Viscous damping (`damping`) | `0.100 ± 0.007 N·m·s/rad` | `[MEAS]` | Bidirectional `MT2` steady-speed sweep (`16` points, `0.25–4.0 rad/s`) |
| Torque ripple (`1.0 rad/s`) | `0.068 N·m` RMS (`0.052 A`) | `[MEAS]` | Bidirectional steady-speed telemetry at `1.0 rad/s` |
| Low-load torsional stiffness (`0.65–1.88 N·m`) | `39.8 N·m/rad` (`0.69 N·m/deg`) | `[MEAS]` | Internal motor-to-flange wind-up (`2.09°` at `1.88 N·m`, `0.81°` post-load settle) |
| Bare optical repeatability (`1σ`, `60°`) | `±0.014°` CW / `±0.018°` CCW | `[MEAS]` | Housing-referenced 2D NCC optical tracking over `5` bidirectional cycles |
| Bare optical unloaded lost motion (`60°`) | `0.049°` (`2.95 arcmin`) | `[MEAS]` | Bidirectional CW vs CCW arrival offset on bare output flange |
| Effective stall resistance ($R_{\text{eff}}$) | `0.261 ± 0.013 Ω` | `[MEAS]` | Blocked-stall `dV_q/dI_q` slope (`0.193 Ω` motor phase `[DS]` + driver/lead resistance) |
| Pole pairs / encoder | `11` pole pairs / `16,384 CPR` | `[DS]` | `BE4108 380KV` + `DengFOC AS5047P` 14-bit SPI (`4 MHz`) |

### Torque-Speed Envelope

![Torque-speed and mechanical output power envelope](performance/charts/torque_speed_envelope.png)

| Supply voltage | No-load speed | Corner speed (`17.2 A`) | Peak mech. power (`17.2 A`) | Basis |
|---|---|---|---|---|
| `24.0 V` (bench supply) | `15.53 rad/s` (`148.3 RPM`) | `10.79 rad/s` (`103.0 RPM`) | `226 W` | `[CALC]` from measured `K_e,out` & `R_eff` (`6.69 rad/s` `[MEAS]` on 7 kHz ESP32) |
| `22.2 V` (6S LiPo) | `14.36 rad/s` (`137.1 RPM`) | `9.59 rad/s` (`91.6 RPM`) | `202 W` | `[CALC]` from measured `K_e,out` & `R_eff` |
| `12.0 V` | `7.73 rad/s` (`73.8 RPM`) | `2.80 rad/s` (`26.7 RPM`) | `66 W` | `[CALC]` from measured `K_e,out` & `R_eff` |

### Closed-Loop Position Step Response

Measured at `24.0 V` with SimpleFOC firmware gains (`P_angle = 8.0`, `PID_velocity P = 0.08, I = 0.5`, `PID_current P = 0.05, I = 10.0`, `LPF_angle Tf = 0.015 s`):

| Configuration | Step | Rise time (`10–90%`) | Settling time (`2%`) | Overshoot | Peak output speed | Peak current |
|---|---|---|---|---|---|---|
| Bare output flange (`MT2`, `1.45 A`, `MLV=250`) | `10°` | `170 ms` | `294 ms` | `0.00%` | `1.19 rad/s` | `0.73 A` |
| Bare output flange (`MT2`, `1.45 A`, `MLV=250`) | `30°` | `228 ms` | `804 ms` | `0.00%` | `2.41 rad/s` | `0.92 A` |
| Bare output flange (`MT2`, `1.45 A`, `MLV=250`) | `90°` | `378 ms` | `>1,100 ms` | `22.73%` | `4.12 rad/s` | `1.20 A` |
| Bare output flange (`MT2`, `1.45 A`, `MLV=80` default) | `90°` | `831 ms` | `1,200 ms` | `0.00%` | `1.72 rad/s` | `0.82 A` |
| `100 mm` PLA arm (`1.485 A`, `MLV=600`) | `10° / 30° / 90°` | `186 / 335 / 662 ms` | `298 / 633 / 970 ms` | `0.37 / 0.00 / 1.05%` | `1.02 / 1.57 / 2.20 rad/s` | `1.25–1.93 A` |

> **Current-loop tuning note:** The `22.7%` overshoot on the fast bare `90°` step (`MLV = 250`) is caused by the conservative current-loop integral gain (`PID_current_q.I = 10.0`) lagging back-EMF during rapid deceleration; under the default `MLV = 80 rad/s` firmware velocity cap, overshoot is `0.00%`.

### External Optical Verification

![External 1080p optical bench validation](performance/charts/optical_validation.png)

A fixed 1080p camera (DJI Osmo Pocket 3) recorded the output flange, housing screws, and `100 mm` test arm across all static tests:

- **Gear ratio (`3` full revolutions, `1080°`):** Ellipse-deprojected tracking of the flush brass inserts on the bare output hub measured **`54.549 : 1`** vs nominal `54.538:1` (`7.385²:1`, **`+0.020%`**) with `0.70°` cyclic RMS residual.
- **Repeatability and unloaded lost motion:** Housing-referenced 2D normalized cross-correlation across `5` bidirectional cycles at `60°` measured **`±0.014°`** (CW) and **`±0.018°`** (CCW) `1σ` repeatability with **`0.049°` (`2.95 arcmin`)** unloaded bidirectional lost motion.
- **Stall compliance separation:** Pressing the `100 mm` test arm against the desk up to `-1.443 A` (`1.88 N·m` em) produced `2.09°` of internal motor-to-flange twist (`39.8 N·m/rad` low-load stiffness in the `0.65–1.88 N·m` seating band, `-0.81°` unload residual), while optical registration separated `0.56°` of clamp/housing pitch and `-0.06 px` arm-tip shift.

### Thermal and High-Current Scope

No driver or motor NTC thermistors are fitted on the `ESP32 FOC 20A` bench board (`PIN_DRIVER_NTC = -1`, `PIN_MOTOR_NTC = -1`), and the `0.02 Ω` × `50 V/V` inline current sensors saturate at `±1.65 A` (`1.485 A` software limit). High-torque stall stiffness (`>2 N·m`), continuous thermal derating at `17.2 A`, and external load-cell torque verification remain to be measured once mounted on the target `Isla JD-1` driver.

## Simulation Model (MuJoCo / Isla Studio)

Ready-to-use actuator parameters for `22.2 V` (6S) operation are exported in [performance/simulation-model.json](performance/simulation-model.json) (compatible with [FOC Actuator Bench](https://github.com/Island-Machines/foc-actuator-bench) and [Isla Studio](https://github.com/Island-Machines/isla-studio)):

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

## Raw Data and Files

| Path | Contents |
|---|---|
| [performance/plot_results.py](performance/plot_results.py) | Reproducible `matplotlib` script to regenerate the performance plots from raw CSV/JSON |
| [performance/simulation-model.json](performance/simulation-model.json) | Simulation-ready model (`22.2 V`, `24.0 V`, `12.0 V`, and `24.0 V` bench envelopes) |
| [performance/bench-summary.json](performance/bench-summary.json) | Complete structured summary of all tests with source tags |
| [performance/raw/friction_sweep_mt2.csv](performance/raw/friction_sweep_mt2.csv) | Bidirectional `MT2` (`foc_current`) speed, friction, `I_d`, and back-EMF sweep (`21` points) |
| [performance/raw/stall_1_45A.csv](performance/raw/stall_1_45A.csv) | `0 → -1.44 A → 0` desk stall load/unload loop with optical housing-pitch separation and `V_q/I_q` |
| [performance/raw/inertia_sine_3freq.csv](performance/raw/inertia_sine_3freq.csv) | `1.0 / 1.6 / 2.4 Hz` sinusoidal torque-excitation telemetry for reflected inertia (`armature`) |
| [performance/raw/step_response_bare_mt2.csv](performance/raw/step_response_bare_mt2.csv) | Bare output `10°`, `30°`, `90°`, and `90° (MLV=80)` closed-loop step responses (`MT2`) |
| [performance/raw/step_response_arm.csv](performance/raw/step_response_arm.csv) | `100 mm` test-arm `10°`, `30°`, `90°`, and `90° (MLV=80)` closed-loop step responses |
| [performance/raw/optical_3rev_gear_ratio.csv](performance/raw/optical_3rev_gear_ratio.csv) | 3-revolution (`0–1080°`) optical brass-insert vs encoder gear-ratio tracking |
| [performance/raw/optical_repeatability_bare.csv](performance/raw/optical_repeatability_bare.csv) | `5×` bidirectional `60°` optical repeatability and unloaded lost-motion measurements |
