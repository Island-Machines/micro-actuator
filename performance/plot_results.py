#!/usr/bin/env python3
"""Draw the Micro-Actuator charts from the raw CSV and JSON data.

Usage (needs matplotlib and numpy):
    python performance/plot_results.py
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patheffects import withStroke

PERF_DIR = Path(__file__).resolve().parent
RAW_DIR = PERF_DIR / "raw"
CHARTS_DIR = PERF_DIR / "charts"

RED, INK, GREY, LIGHT = "#C8161B", "#111111", "#6B6B6B", "#A8A8A8"  # one accent; the rest is told apart by shade and dash
DASHED = (0, (4, 3))

plt.rcParams.update({
    "figure.constrained_layout.use": True,
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": LIGHT,
    "axes.labelcolor": "#444444",
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#E6E6E6",
    "grid.linewidth": 0.7,
    "xtick.color": "#444444",
    "ytick.color": "#444444",
    "lines.linewidth": 2.0,
    "lines.markersize": 6.5,
    "savefig.dpi": 300,
})


def load_csv(name: str) -> list[dict[str, str]]:
    with open(RAW_DIR / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def column(rows: list[dict[str, str]], name: str) -> np.ndarray:
    return np.array([float(r[name]) for r in rows])


def label(ax, text: str, x: float, y: float, dx: float = 7, dy: float = 0, ha: str = "left", color: str = INK) -> None:
    """Text next to a point (offset in points), with a white edge so lines never cut through it."""
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=8.5,
                color=color, path_effects=[withStroke(linewidth=3, foreground="white")])


def frame(ax, title: str, xlabel: str, ylabel: str, xlim: tuple, ylim: tuple) -> None:
    ax.set(xlabel=xlabel, ylabel=ylabel, xlim=xlim, ylim=ylim)
    ax.set_title(title)


def plot_overview(summary: dict) -> None:
    electric, motion = summary["electromagnetic_and_torque"], summary["friction_and_dynamics"]
    fig, axes = plt.subplots(3, 2, figsize=(9, 10.4))
    fig.get_layout_engine().set(h_pad=0.12, w_pad=0.08)
    sweep = load_csv("friction_sweep_mt2.csv")
    command = column(sweep, "cmd_out_rad_s")
    speed = np.abs(column(sweep, "meas_out_rad_s"))

    # (a) Back-EMF: the torque constant comes from its slope
    ax = axes[0, 0]
    resistance = summary["hardware"]["effective_stall_resistance_ohm"]["value"]
    voltage = column(sweep, "vmag_v") - resistance * np.abs(column(sweep, "iq_mean_a"))
    slope = electric["back_emf_output_V_per_rad_s"]["value"]
    fitted = np.abs(command) <= 3.0
    ax.plot([0, 3], [0, 3 * slope], color=INK, linewidth=1.4)
    ax.plot([3, 7], [3 * slope, 7 * slope], color=INK, linewidth=1.4, linestyle=DASHED)
    ax.plot(speed[fitted], voltage[fitted], "o", color=RED, markeredgecolor="white")
    ax.plot(speed[~fitted], voltage[~fitted], "o", color="white", markeredgecolor=RED, markeredgewidth=1.4)
    label(ax, f"fit up to 3 rad/s:\n{slope:.3f} V per rad/s", 2.6, 2.6 * slope, 9, -14)
    label(ax, "hollow: the bench driver lags\nhere, so not in the fit", 0.25, 8.4, 0, 0)
    frame(ax, "(a) Back-EMF", "Output speed (rad/s)", "Phase voltage, peak (V)", (0, 7), (0, 10))

    # (b) Friction without load
    ax = axes[0, 1]
    torque, noise = np.abs(column(sweep, "torque_nm")), column(sweep, "torque_ripple_std_nm")
    for sign, marker, color in ((1, "o", RED), (-1, "s", INK)):
        keep = (command * sign > 0) & (np.abs(command) <= 4.0)
        ax.errorbar(speed[keep] - 0.03 * sign, torque[keep], yerr=noise[keep], fmt=marker, color=color,
                    markeredgecolor="white", ecolor=LIGHT, elinewidth=1.4, capsize=3)
    coulomb, viscous = motion["coulomb_friction_Nm"]["value"], motion["viscous_damping_Nms_per_rad"]["value"]
    ax.plot([0, 4.3], [coulomb, coulomb + viscous * 4.3], color=INK, linewidth=1.4)
    label(ax, f"fit: {coulomb:.2f} + {viscous:.3f} × speed", 1.35, 0.24, 0, 0)
    label(ax, "circles: clockwise\nsquares: counter-clockwise", 0.12, 1.08, 0, 0, "left", GREY)
    frame(ax, "(b) Friction without load", "Output speed (rad/s)", "Friction torque (N·m)", (0, 4.4), (0, 1.2))

    # (c) Wind-up against a stop
    ax = axes[1, 0]
    stall = load_csv("stall_1_45A.csv")
    load, twist = np.abs(column(stall, "torque_em_nm")), np.abs(column(stall, "enc_deflect_deg"))
    peak = int(np.argmax(load))
    ax.plot(twist[:peak + 1], load[:peak + 1], "-o", color=RED, markeredgecolor="white")
    ax.plot(twist[peak:], load[peak:], color=RED, linewidth=1.5, linestyle=DASHED)
    stiffness = motion["low_load_gearbox_stiffness_Nm_per_rad"]["value"]
    label(ax, f"about {stiffness:.0f} N·m/rad", twist[4], load[4], -9, 7, "right")
    label(ax, "solid: loading\ndashed: unloading", 2.36, 0.2, 0, 0, "right", GREY)
    frame(ax, "(c) Wind-up against a stop, light load", "Gearbox twist (deg)", "Torque from motor current (N·m)", (0, 2.4), (0, 2.1))

    # (d) Reflected inertia
    ax = axes[1, 1]
    result = motion["reflected_inertia_armature_kgm2"]
    swings = result["per_frequency"]
    hz = [s["freq_hz"] for s in swings]
    ax.axhline(result["value"], color=INK, linewidth=1.2, linestyle=DASHED)
    ax.plot(hz, [s["armature_ols_kgm2"] for s in swings], "s", color=GREY, markeredgecolor="white")
    ax.plot(hz, [s["armature_harmonic_kgm2"] for s in swings], "o", color=RED, markeredgecolor="white")
    label(ax, "harmonic method", hz[0], swings[0]["armature_harmonic_kgm2"], 9, 0)
    label(ax, "least-squares method", hz[0], swings[0]["armature_ols_kgm2"], 9, 4)
    label(ax, f"mean, harmonic: {result['value']:.4f} kg·m²", 2.58, result["value"], 0, 8, "right")
    frame(ax, "(d) Reflected inertia", "Swing frequency (Hz)", "Inertia (kg·m²)", (0.8, 2.6), (0.020, 0.027))

    # (e) Position steps
    ax = axes[2, 0]
    rows, results = load_csv("step_response_bare_mt2.csv"), summary["step_responses"]["bare_mt2_foc_current"]
    for case, color, style, text, x, y in (("90deg", RED, "-", "90°, raised\nspeed limit", 20, 103), ("90deg_mlv80", RED, DASHED, "90°, default", 880, 62),
                                           ("30deg", INK, "-", "30°", 915, 29.5), ("10deg", GREY, "-", "10°", 820, 10)):
        points = [r for r in rows if r["step_name"] == case]
        ax.plot(column(points, "t_s") * 1000, column(points, "enc_deg"), color=color, linestyle=style)
        label(ax, f"{text}: {results[case]['rise_10_90_ms']:.0f} ms rise", x, y, 0, 0)
    frame(ax, "(e) Position steps, bare output", "Time (ms)", "Output angle (deg)", (0, 1500), (-4, 120))

    # (f) Why the bench stops at 6.7 rad/s
    ax = axes[2, 1]
    ax.axhline(0, color=INK, linewidth=1.0)
    ax.plot(speed, column(sweep, "id_mean_a"), "o", color=RED, markeredgecolor="white")
    top = summary["speed_envelopes"]["bench_esp32_continuous_ccw_rad_s"]["value"]
    ax.axvline(top, color=INK, linewidth=1.2, linestyle=DASHED)
    label(ax, f"bench limit: {top:.2f} rad/s", top, -0.32, -7, 0, "right")
    label(ax, "ideally 0", 0.15, 0.05, 0, 3)
    frame(ax, "(f) Wasted current on the bench driver", "Output speed (rad/s)", "d-axis current (A)", (0, 7), (-0.4, 0.9))

    fig.savefig(CHARTS_DIR / "performance_overview.png")
    plt.close(fig)


def envelope(summary: dict, volts: float, amps: float) -> tuple[np.ndarray, np.ndarray, int]:
    """Output speed, torque (less the friction measured without load) and where full current ends."""
    electric, motion = summary["electromagnetic_and_torque"], summary["friction_and_dynamics"]
    peak = volts / math.sqrt(3)
    emf, resistance = electric["back_emf_output_V_per_rad_s"]["value"], summary["hardware"]["effective_stall_resistance_ohm"]["value"]
    coulomb, viscous = motion["coulomb_friction_Nm"], motion["viscous_damping_Nms_per_rad"]
    no_load = (peak - resistance * coulomb["current_A"]) / (emf + resistance * viscous["current_A_per_rad_s"])
    corner = min((peak - resistance * amps) / emf, no_load)
    speed = np.union1d(np.linspace(0, no_load, 200), [corner])
    current = np.minimum(amps, (peak - emf * speed) / resistance)
    torque = current * electric["output_torque_constant_Nm_per_A"]["value"] - coulomb["value"] - viscous["value"] * speed
    return speed, np.maximum(torque, 0), int(np.searchsorted(speed, corner))


def plot_torque_speed(summary: dict) -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 4.1))
    fig.get_layout_engine().set(w_pad=0.08)
    amps = summary["speed_envelopes"]["envelope_24V_17_2A"]["current_limit_A"]
    for volts, text, color, style, side in ((24.0, "24 V", RED, "-", 1), (22.2, "22.2 V\n(6S)", INK, (0, (5, 2.5)), -1), (12.0, "12 V", GREY, "-", -1)):
        speed, torque, corner = envelope(summary, volts, amps)
        power = speed * torque
        best = int(np.argmax(power))
        for ax, values in ((left, torque), (right, power)):
            ax.plot(speed[:corner + 1], values[:corner + 1], color=LIGHT, zorder=1.5)  # one shared line up to the last corner
            ax.plot(speed[corner:], values[corner:], color=color, linestyle=style)
        right.plot(speed[best], power[best], "o", color=color, markeredgecolor="white")
        dx, dy, ha = (0, -30, "center") if volts == 12 else (-8, 6, "right")
        label(right, f"{text.splitlines()[0]}: {power[best]:.0f} W", speed[best], power[best], dx, dy, ha)
        label(left, text, np.interp(-11, -torque[corner:], speed[corner:]), 11, 7 * side, 0, "left" if side > 0 else "right")
    speed, torque, _ = envelope(summary, 24.0, summary["electromagnetic_and_torque"]["bench_verified_stall_current_A"]["value"])
    inside = speed <= summary["speed_envelopes"]["bench_esp32_continuous_ccw_rad_s"]["value"]
    left.fill_between(speed[inside], 0, torque[inside], color=RED, alpha=0.35, linewidth=0)
    label(left, "tested on the bench", 0.2, torque[0], 0, 9)
    frame(left, f"Calculated torque, {amps:g} A limit", "Output speed (rad/s)", "Torque (N·m)", (0, 17), (0, 25))
    frame(right, "Calculated mechanical power", "Output speed (rad/s)", "Power (W)", (0, 17), (0, 260))
    fig.savefig(CHARTS_DIR / "torque_speed_envelope.png")
    plt.close(fig)


def plot_optical() -> None:
    fig, (ratio, repeat, stall) = plt.subplots(1, 3, figsize=(9, 3.6))
    fig.get_layout_engine().set(w_pad=0.08)

    turns = load_csv("optical_3rev_gear_ratio.csv")[:37]  # the way out; the rest is the way back
    angle = column(turns, "enc_deg")
    ratio.axhline(0, color=INK, linewidth=1.0)
    ratio.plot(angle / 360, column(turns, "opt_deg") - angle, color=RED, linewidth=1.5)
    frame(ratio, "(a) Camera minus encoder", "Output turns", "Difference (deg)", (0, 3), (-2, 2))

    rows = load_csv("optical_repeatability_bare.csv")
    for way, marker, color, text, side in (("cw", "o", RED, "clockwise", 0.045), ("ccw", "s", INK, "counter-clockwise", -0.038)):
        values = column([r for r in rows if r["direction"] == way], "opt_rel_deg")
        repeat.axhline(values.mean(), color=color, linewidth=1.2, linestyle=DASHED)
        repeat.plot(range(1, len(values) + 1), values, marker, color=color, markeredgecolor="white")
        label(repeat, f"{text}\n1σ = {values.std(ddof=1):.3f}°", 3, values.mean() + side, 0, 0, "center")
    frame(repeat, "(b) Returning to 60°", "Cycle", "Camera error (deg)", (0.5, 5.5), (-0.1, 0.08))
    repeat.set_xticks(range(1, 6))

    loading = [r for r in load_csv("stall_1_45A.csv") if r["phase"] == "load"]
    torque = np.abs(column(loading, "torque_em_nm"))
    for name, marker, color, text in (("enc_deflect_deg", "o", RED, "gearbox\ntwist"), ("opt_housing_pitch_deg", "s", INK, "clamp tilt")):
        values = np.abs(column(loading, name))
        stall.plot(torque, values, "-" + marker, color=color, markeredgecolor="white")
        label(stall, text, torque[-3], values[-3], -8, 9, "right")
    frame(stall, "(c) Pressed on a stop", "Torque (N·m)", "Angle (deg)", (0, 2), (0, 2.3))
    fig.savefig(CHARTS_DIR / "optical_validation.png")
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(exist_ok=True)
    summary = json.loads((PERF_DIR / "bench-summary.json").read_text(encoding="utf-8"))
    plot_overview(summary)
    plot_torque_speed(summary)
    plot_optical()
    print(f"Charts saved in {CHARTS_DIR}")


if __name__ == "__main__":
    main()
