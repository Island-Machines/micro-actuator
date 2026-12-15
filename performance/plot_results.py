#!/usr/bin/env python3
"""Generate publication-style bench performance plots for the Micro-Actuator.

Reads raw telemetry CSVs and bench-summary.json under ``performance/`` and writes
300 DPI white-background matplotlib figures into ``performance/charts/``.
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

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
CHARTS = ROOT / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

with (ROOT / "bench-summary.json").open() as f:
    SUMMARY = json.load(f)

K_OUT = SUMMARY["electromagnetic_and_torque"]["output_torque_constant_Nm_per_A"]["value"]
KE_OUT = SUMMARY["electromagnetic_and_torque"]["back_emf_output_V_per_rad_s"]["value"]
R_EFF = SUMMARY["hardware"]["effective_stall_resistance_ohm"]["value"]
TAU_C = SUMMARY["friction_and_dynamics"]["coulomb_friction_Nm"]["value"]
DAMPING = SUMMARY["friction_and_dynamics"]["viscous_damping_Nms_per_rad"]["value"]
IC_A = SUMMARY["friction_and_dynamics"]["coulomb_friction_Nm"]["current_A"]
BI_A = SUMMARY["friction_and_dynamics"]["viscous_damping_Nms_per_rad"]["current_A_per_rad_s"]
ARMATURE = SUMMARY["friction_and_dynamics"]["reflected_inertia_armature_kgm2"]["value"]
STIFFNESS = SUMMARY["friction_and_dynamics"]["low_load_gearbox_stiffness_Nm_per_rad"]["value"]

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.labelsize": 9,
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": "#d9d9d9",
    "grid.linestyle": "-",
    "grid.linewidth": 0.6,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.edgecolor": "#cccccc",
    "legend.fontsize": 7.8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
})


def load_csv(name: str) -> list[dict[str, str]]:
    with (RAW / name).open() as f:
        return list(csv.DictReader(f))


def envelope_curve(vbus: float, i_lim: float, r_use: float = R_EFF, n: int = 300):
    vpk = vbus / math.sqrt(3.0)
    w_nl = max(0.0, (vpk - r_use * IC_A) / (KE_OUT + r_use * BI_A))
    ws = np.linspace(0.0, w_nl, n)
    i_v = np.maximum(0.0, (vpk - KE_OUT * ws) / r_use)
    i_act = np.minimum(i_lim, i_v)
    tau = np.maximum(0.0, i_act * K_OUT - TAU_C - DAMPING * ws)
    pwr = tau * ws
    return ws, tau, pwr


def plot_performance_overview() -> None:
    fric = load_csv("friction_sweep_mt2.csv")
    stall = load_csv("stall_1_45A.csv")
    steps_bare = load_csv("step_response_bare_mt2.csv")

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.8), dpi=300)
    fig.suptitle(
        "Micro-Actuator (54.54:1 Two-Stage Planetary, BE4108 380KV) — Bench Characterization",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    # Panel 1: Torque-speed envelope (Isla JD-1 17.2 A projected + ESP32 FOC 20A bench points)
    ax = axes[0, 0]
    w24, t24, _ = envelope_curve(24.0, 17.2)
    w22, t22, _ = envelope_curve(22.2, 17.2)
    w12, t12, _ = envelope_curve(12.0, 17.2)
    ax.plot(w24, t24, color="#1f77b4", lw=2.0, label="24.0 V, 17.2 A [CALC]")
    ax.plot(w22, t22, color="#d62728", lw=1.8, ls="--", label="22.2 V (6S), 17.2 A [CALC]")
    ax.plot(w12, t12, color="#666666", lw=1.4, ls=":", label="12.0 V, 17.2 A [CALC]")
    # Bench measured operating points (1.44 A stall & 6.69 rad/s continuous MT2 speed)
    ax.scatter([0.0], [1.551], color="#2ca02c", s=45, zorder=5, label="Bench stall 1.44 A [MEAS/CALC]")
    ax.scatter([6.691], [0.0], color="#ff7f0e", marker="D", s=40, zorder=5, label="ESP32 7 kHz ceiling 6.69 rad/s [MEAS]")
    ax.set_title("1. Torque-Speed Envelope")
    ax.set_xlabel("Output speed (rad/s)")
    ax.set_ylabel("Net output torque (N·m)")
    ax.set_xlim(-0.4, 16.8)
    ax.set_ylim(-0.8, 35.5)
    ax.legend(loc="upper right", fontsize=7.3)

    # Panel 2: Bidirectional Friction & Viscous Damping
    ax = axes[0, 1]
    cw = [r for r in fric if float(r["cmd_out_rad_s"]) > 0 and abs(float(r["cmd_out_rad_s"])) <= 4.0]
    ccw = [r for r in fric if float(r["cmd_out_rad_s"]) < 0 and abs(float(r["cmd_out_rad_s"])) <= 4.0]
    ax.errorbar(
        [abs(float(r["meas_out_rad_s"])) for r in cw],
        [abs(float(r["torque_nm"])) for r in cw],
        yerr=[float(r["torque_ripple_std_nm"]) for r in cw],
        fmt="o", color="#1f77b4", markersize=4.5, capsize=2.5, lw=1.0, label="CW (+dir) ±1σ [MEAS]",
    )
    ax.errorbar(
        [abs(float(r["meas_out_rad_s"])) for r in ccw],
        [abs(float(r["torque_nm"])) for r in ccw],
        yerr=[float(r["torque_ripple_std_nm"]) for r in ccw],
        fmt="s", color="#ff7f0e", markersize=4.2, capsize=2.5, lw=1.0, label="CCW (-dir) ±1σ [MEAS]",
    )
    wf = np.linspace(0.0, 4.3, 100)
    ax.plot(wf, TAU_C + DAMPING * wf, color="#d62728", lw=1.8, label=f"Fit: {TAU_C:.3f} + {DAMPING:.3f}·ω")
    ax.set_title("2. Friction & Viscous Damping (MT2)")
    ax.set_xlabel("Output speed |ω| (rad/s)")
    ax.set_ylabel("Friction torque (N·m)")
    ax.set_xlim(0.0, 4.35)
    ax.set_ylim(0.0, 1.15)
    ax.legend(loc="upper left")

    # Panel 3: Low-Load Blocked Stall Stiffness & Hysteresis (0 -> 1.45 -> 0 A)
    ax = axes[0, 2]
    load = [r for r in stall if r["phase"] == "load"]
    unload = [r for r in stall if r["phase"] == "unload"]
    ld_x = [abs(float(r["enc_deflect_deg"])) for r in load]
    ld_y = [abs(float(r["torque_em_nm"])) for r in load]
    ul_x = [abs(float(r["enc_deflect_deg"])) for r in unload]
    ul_y = [abs(float(r["torque_em_nm"])) for r in unload]
    ax.plot(ld_x, ld_y, "-o", color="#1f77b4", ms=4.5, lw=1.8, label="Load (0 → 1.44 A) [MEAS]")
    ax.plot([ld_x[-1]] + ul_x, [ld_y[-1]] + ul_y, "--s", color="#d62728", ms=4.0, lw=1.5, label="Unload (1.44 → 0 A) [MEAS]")
    # Linear fit reference on load 0.50..1.45 A
    xfit = np.linspace(0.35, 2.15, 50)
    slope_deg = STIFFNESS * math.pi / 180.0
    # anchor through midpoint of load[2..6]
    xm = float(np.mean(ld_x[2:]))
    ym = float(np.mean(ld_y[2:]))
    ax.plot(xfit, ym + slope_deg * (xfit - xm), ":", color="#222222", lw=1.4, label=f"Slope: {STIFFNESS:.1f} N·m/rad")
    ax.set_title("3. Blocked Stall Wind-up (0–1.88 N·m)")
    ax.set_xlabel("Internal motor-to-flange twist (deg)")
    ax.set_ylabel("Electromagnetic torque (N·m)")
    ax.set_xlim(-0.08, 2.35)
    ax.set_ylim(-0.05, 2.15)
    ax.legend(loc="upper left")

    # Panel 4: Reflected Inertia (Armature) across 3 Frequencies
    ax = axes[1, 0]
    pf = SUMMARY["friction_and_dynamics"]["reflected_inertia_armature_kgm2"]["per_frequency"]
    freqs = [d["freq_hz"] for d in pf]
    j_harm = [d["armature_harmonic_kgm2"] for d in pf]
    j_ols = [d["armature_ols_kgm2"] for d in pf]
    ax.plot(freqs, j_harm, "o-", color="#1f77b4", ms=6, lw=1.8, label=f"Harmonic (mean {ARMATURE:.4f} kg·m²)")
    ax.plot(freqs, j_ols, "s--", color="#2ca02c", ms=5.5, lw=1.4, label=f"Time OLS (mean {SUMMARY['friction_and_dynamics']['reflected_inertia_armature_kgm2']['ols_mean_kgm2']:.4f} kg·m²)")
    ax.axhline(0.030, color="#888888", ls=":", lw=1.3, label="Prior estimate 0.030 kg·m² [ASSUMED]")
    for fr, jv in zip(freqs, j_harm):
        dy_pt = 8 if fr < 1.2 else -13
        ax.annotate(f"{jv:.4f}", (fr, jv), textcoords="offset points", xytext=(0, dy_pt), ha="center", fontsize=7.5)
    ax.set_title("4. Reflected Inertia (Armature)")
    ax.set_xlabel("Sinusoidal excitation frequency (Hz)")
    ax.set_ylabel("Reflected inertia (kg·m²)")
    ax.set_xlim(0.75, 2.65)
    ax.set_ylim(0.014, 0.036)
    ax.legend(loc="lower left")

    # Panel 5: Bare Output Closed-Loop Position Step Response (MT2)
    ax = axes[1, 1]
    styles = [
        ("10deg", "#2ca02c", "-", "10° (170 ms rise, 0% ov)"),
        ("30deg", "#1f77b4", "-", "30° (228 ms rise, 0% ov)"),
        ("90deg_mlv80", "#ff7f0e", "--", "90° MLV=80 (831 ms, 0% ov)"),
        ("90deg", "#d62728", "-", "90° MLV=250 (378 ms, 23% ov)"),
    ]
    for sname, col, ls, lbl in styles:
        sr = [r for r in steps_bare if r["step_name"] == sname]
        ts = np.array([float(r["t_s"]) * 1000.0 for r in sr])
        ys = np.array([float(r["enc_deg"]) for r in sr])
        ax.plot(ts, ys, color=col, ls=ls, lw=1.7, label=lbl)
    ax.set_title("5. Bare Closed-Loop Steps (MT2, 1.45 A)")
    ax.set_xlabel("Elapsed time (ms)")
    ax.set_ylabel("Output angle (deg)")
    ax.set_xlim(0, 1250)
    ax.set_ylim(-5, 118)
    ax.legend(loc="lower right", fontsize=7.2)

    # Panel 6: Back-EMF Linearity & High-Speed d-Axis Phase-Lag Margin
    ax = axes[1, 2]
    all_w = np.array([abs(float(r["meas_out_rad_s"])) for r in fric])
    all_v = np.array([float(r["vmag_v"]) for r in fric])
    all_iq = np.array([abs(float(r["iq_mean_a"])) for r in fric])
    all_id = np.array([abs(float(r["id_mean_a"])) for r in fric])
    bemf = all_v - R_EFF * all_iq
    ax.scatter(all_w, bemf, color="#1f77b4", s=26, label="|V| − R·Iq [MEAS]")
    wline = np.linspace(0.0, 6.8, 100)
    ax.plot(wline, KE_OUT * wline, "--", color="#1f77b4", lw=1.4, label=f"Ke = {KE_OUT:.3f} V/(rad/s) (347 KV)")
    ax.set_title("6. Back-EMF & ESP32 d-Axis Current")
    ax.set_xlabel("Output speed |ω| (rad/s)")
    ax.set_ylabel("Phase-peak back-EMF (V)", color="#1f77b4")
    ax.tick_params(axis="y", labelcolor="#1f77b4")
    ax.set_xlim(0.0, 7.1)
    ax.set_ylim(0.0, 10.2)

    ax2 = ax.twinx()
    ax2.grid(False)
    ax2.scatter(all_w, all_id, color="#d62728", marker="^", s=24, alpha=0.85, label="|Id| phase-lag current [MEAS]")
    ax2.set_ylabel("Measured |Id| (A)", color="#d62728")
    ax2.tick_params(axis="y", labelcolor="#d62728")
    ax2.set_ylim(0.0, 1.05)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.2)

    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.945])
    fig.savefig(CHARTS / "performance_overview.png", dpi=300)
    plt.close(fig)


def plot_torque_speed_envelope() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.5), dpi=300)
    fig.suptitle(
        "Micro-Actuator (54.54:1) — Projected Torque-Speed & Mechanical Power Envelopes (17.2 A Rated)",
        fontsize=11.5,
        fontweight="bold",
        y=0.98,
    )

    curves = [
        (24.0, 17.2, "#1f77b4", "-", "24.0 V (bench supply, 17.2 A) [CALC]"),
        (22.2, 17.2, "#d62728", "--", "22.2 V (6S LiPo, 17.2 A) [CALC]"),
        (12.0, 17.2, "#555555", ":", "12.0 V (17.2 A) [CALC]"),
    ]
    for vb, ilim, col, ls, lbl in curves:
        ws, tau, pwr = envelope_curve(vb, ilim)
        ax1.plot(ws, tau, color=col, ls=ls, lw=2.0, label=lbl)
        ax2.plot(ws, pwr, color=col, ls=ls, lw=2.0, label=f"{vb:.1f} V (peak {pwr.max():.0f} W)")

    # Bench verified limits overlay
    w_b, t_b, p_b = envelope_curve(24.0, 1.443)
    ax1.fill_between(w_b[w_b <= 6.691], 0, t_b[w_b <= 6.691], color="#2ca02c", alpha=0.18, label="ESP32 FOC 20A bench window (≤1.44 A, ≤6.69 rad/s) [MEAS]")
    ax1.scatter([0.0], [1.551], color="#2ca02c", s=45, zorder=5)
    ax1.scatter([6.691], [0.0], color="#ff7f0e", marker="D", s=42, zorder=5)

    ax1.set_title("Net Output Torque vs. Speed")
    ax1.set_xlabel("Output speed (rad/s)")
    ax1.set_ylabel("Net output torque (N·m)")
    ax1.set_xlim(-0.3, 16.5)
    ax1.set_ylim(-0.8, 29.5)
    ax1.legend(loc="upper right", fontsize=7.6)

    ax2.set_title("Mechanical Output Power vs. Speed")
    ax2.set_xlabel("Output speed (rad/s)")
    ax2.set_ylabel("Mechanical output power (W)")
    ax2.set_xlim(-0.3, 16.5)
    ax2.set_ylim(-5.0, 255.0)
    ax2.legend(loc="upper right", fontsize=8.0)

    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.93])
    fig.savefig(CHARTS / "torque_speed_envelope.png", dpi=300)
    plt.close(fig)


def plot_optical_validation() -> None:
    r3 = load_csv("optical_3rev_gear_ratio.csv")
    rep = load_csv("optical_repeatability_bare.csv")
    stall = load_csv("stall_1_45A.csv")

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13.2, 4.3), dpi=300)
    fig.suptitle(
        "External 1080p Optical Validation (DJI Osmo Pocket 3)",
        fontsize=11.8,
        fontweight="bold",
        y=0.98,
    )

    # Panel 1: 3-Revolution Gear Ratio (0..1080 deg)
    fwd = r3[:37]
    enc = np.array([float(r["enc_deg"]) for r in fwd])
    opt = np.array([float(r["opt_deg"]) for r in fwd])
    err = opt - enc
    ax1.plot(enc, err, "-o", color="#1f77b4", ms=3.5, lw=1.3, label="Optical − Encoder residual")
    ax1.axhline(0.0, color="#666666", lw=0.9, ls="--")
    ax1.set_title("1. 3-Rev Ratio Residual (54.549:1)")
    ax1.set_xlabel("Encoder output angle (deg, 3 revs)")
    ax1.set_ylabel("Optical − Encoder (deg)")
    ax1.set_xlim(-20, 1100)
    ax1.set_ylim(-2.7, 2.25)
    ax1.text(
        0.04, 0.05,
        f"Measured: 54.549:1 (+0.020%)\nNominal: 54.538:1 (7.385²:1)\nCyclic RMS: {SUMMARY['gear_ratio_and_accuracy']['optical_3rev_cyclic_rms_deg']['value']:.2f}°",
        transform=ax1.transAxes, fontsize=7.4,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#cccccc"),
    )
    ax1.legend(loc="upper left", fontsize=7.5)

    # Panel 2: Bare 5x Bidirectional Optical Repeatability at 60 deg
    cw_idx = [1, 2, 3, 4, 5]
    cw_val = [float(r["opt_rel_deg"]) for r in rep if r["direction"] == "cw"]
    ccw_val = [float(r["opt_rel_deg"]) for r in rep if r["direction"] == "ccw"]
    ax2.plot(cw_idx, cw_val, "o-", color="#1f77b4", ms=5.5, lw=1.5, label=f"CW approach (1σ = {np.std(cw_val, ddof=1):.3f}°)")
    ax2.plot(cw_idx, ccw_val, "s-", color="#d62728", ms=5.5, lw=1.5, label=f"CCW approach (1σ = {np.std(ccw_val, ddof=1):.3f}°)")
    ax2.axhline(np.mean(cw_val), color="#1f77b4", ls=":", lw=1.1)
    ax2.axhline(np.mean(ccw_val), color="#d62728", ls=":", lw=1.1)
    gap = abs(np.mean(ccw_val) - np.mean(cw_val))
    ax2.set_title(f"2. Bare 5× Repeatability (60°)")
    ax2.set_xlabel("Bidirectional cycle #")
    ax2.set_ylabel("Housing-referenced optical error (deg)")
    ax2.set_xticks(cw_idx)
    ax2.set_ylim(-0.095, 0.065)
    ax2.text(
        0.04, 0.08,
        f"Unloaded lost motion:\n{gap:.4f}° ({gap*60:.2f} arcmin)",
        transform=ax2.transAxes, fontsize=7.8,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#cccccc"),
    )
    ax2.legend(loc="upper right", fontsize=7.4)

    # Panel 3: Blocked Stall Optical Compliance Separation
    load = [r for r in stall if r["phase"] == "load"]
    tq = [abs(float(r["torque_em_nm"])) for r in load]
    enc_d = [abs(float(r["enc_deflect_deg"])) for r in load]
    hse_d = [abs(float(r["opt_housing_pitch_deg"])) for r in load]
    ax3.plot(tq, enc_d, "o-", color="#1f77b4", ms=5, lw=1.8, label="Internal twist (encoder) [MEAS]")
    ax3.plot(tq, hse_d, "s--", color="#ff7f0e", ms=4.5, lw=1.5, label="Housing / clamp pitch (optical) [MEAS]")
    ax3.set_title("3. Stall Compliance Separation")
    ax3.set_xlabel("Electromagnetic stall torque (N·m)")
    ax3.set_ylabel("Deflection (deg)")
    ax3.set_xlim(-0.05, 2.0)
    ax3.set_ylim(-0.08, 2.35)
    ax3.text(
        0.04, 0.52,
        "At 1.88 N·m (1.44 A):\n• Internal twist: 2.09°\n• Clamp/arm pitch: 0.56°\n• Arm tip shift: −0.06 px",
        transform=ax3.transAxes, fontsize=7.6,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#cccccc"),
    )
    ax3.legend(loc="upper left", fontsize=7.3)

    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.92])
    fig.savefig(CHARTS / "optical_validation.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    plot_performance_overview()
    plot_torque_speed_envelope()
    plot_optical_validation()
    print("Generated all 3 plain matplotlib charts in", CHARTS)
