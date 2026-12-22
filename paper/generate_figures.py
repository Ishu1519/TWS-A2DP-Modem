#!/usr/bin/env python3
"""
generate_figures.py - Reproducible vector figure & metrics generator for the
TWS-A2DP-Modem engrXiv / Zenodo preprint.

Every analytical curve, attenuation figure, aliasing frequency, Goertzel power
ratio, and confidence interval in the paper is computed directly here and
exported to paper/figures/computed_metrics.json.
"""

from __future__ import annotations

import json
import math
import pathlib
import shutil

import matplotlib as mpl
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import beta as beta_dist

# ---------------------------------------------------------------------------
# Paths & global IEEE styling
# ---------------------------------------------------------------------------
PAPER_DIR = pathlib.Path(__file__).resolve().parent
REPO_DIR = PAPER_DIR.parent
FIG_DIR = PAPER_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Okabe-Ito colorblind-safe palette
OI_BLUE = "#0072B2"
OI_VERMILION = "#D55E00"
OI_GREEN = "#009E73"
OI_ORANGE = "#E69F00"
OI_SKY = "#56B4E9"
OI_PURPLE = "#CC79A7"
INK = "#1B2430"
MUTED = "#5C6672"
LIGHT_BG = "#F4F6F8"
GRID = "#D7DDE3"

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Liberation Sans", "Helvetica", "Arial"],
    "font.size": 8.0,
    "axes.titlesize": 8.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.2,
    "xtick.labelsize": 7.6,
    "ytick.labelsize": 7.6,
    "legend.fontsize": 7.2,
    "axes.edgecolor": "#4B5563",
    "axes.linewidth": 0.7,
    "xtick.major.width": 0.65,
    "ytick.major.width": 0.65,
    "grid.color": GRID,
    "grid.linewidth": 0.55,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.04,
})


def copy_bench_photos() -> dict:
    """Copy repo bench photos byte-for-byte into paper/figures/."""
    info = {}
    for fname in ("arduino_uno_setup.jpg", "esp32_reference_setup.jpg"):
        src = REPO_DIR / "docs" / "images" / fname
        dst = FIG_DIR / fname
        shutil.copy2(src, dst)
        info[fname] = {"src": str(src.relative_to(REPO_DIR)), "bytes": dst.stat().st_size}
    return info


# ---------------------------------------------------------------------------
# Helper functions (exact formulas)
# ---------------------------------------------------------------------------
def goertzel_power(samples: np.ndarray, coeff: float) -> float:
    s_prev = 0.0
    s_prev2 = 0.0
    for x in samples:
        s = float(x) + coeff * s_prev - s_prev2
        s_prev2 = s_prev
        s_prev = s
    power = s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2
    return max(power, 0.0)


def alias_freq(f_hz: float, fs_hz: float) -> float:
    """Fold f_hz into the first Nyquist zone [0, fs_hz/2]."""
    rem = f_hz % fs_hz
    return rem if rem <= fs_hz / 2.0 else fs_hz - rem


def afe_transfer(freqs_hz: np.ndarray, c_ac: float, r_s: float, r1: float, r2: float, c_lp: float) -> np.ndarray:
    """Exact nodal transfer function V_adc(jw) / V_in(jw) for passive 5-comp AFE."""
    w = 2.0 * np.pi * freqs_hz
    r_b = (r1 * r2) / (r1 + r2)
    z_c = 1.0 / (1j * w * c_ac)
    z_b = 1.0 / (1.0 / r_b + 1j * w * c_lp)
    return z_b / (z_c + r_s + z_b)


def clopper_pearson_95(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact two-sided Clopper-Pearson (1 - alpha) binomial confidence interval."""
    lo = 0.0 if k == 0 else float(beta_dist.ppf(alpha / 2.0, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return lo, hi


def clopper_pearson_bisection(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Pure-Python exact binomial CDF cross-check (no SciPy)."""
    def binom_cdf_upper(p: float, k_obs: int) -> float:
        # P(X >= k_obs)
        return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(k_obs, n + 1))

    def binom_cdf_lower(p: float, k_obs: int) -> float:
        # P(X <= k_obs)
        return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(0, k_obs + 1))

    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(80):
            mid = 0.5 * (a + b)
            if binom_cdf_upper(mid, k) < alpha / 2.0:
                a = mid
            else:
                b = mid
        lo = 0.5 * (a + b)

    if k == n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(80):
            mid = 0.5 * (a + b)
            if binom_cdf_lower(mid, k) < alpha / 2.0:
                b = mid
            else:
                a = mid
        hi = 0.5 * (a + b)

    return lo, hi


# ---------------------------------------------------------------------------
# Figure 1: End-to-End Architecture & Packet Frame Layout (7.16 in wide)
# ---------------------------------------------------------------------------
def make_fig1() -> None:
    fig = plt.figure(figsize=(7.16, 2.78))
    ax = fig.add_axes([0.005, 0.02, 0.99, 0.96])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)
    ax.axis("off")

    # Section A label
    ax.text(1.0, 37.8, "(a) End-to-End Signal Chain (One-Way Bluetooth A2DP Audio-to-Data Link)",
            fontsize=8.2, fontweight="bold", color=INK, va="center")

    blocks = [
        (1.0, 26.2, 11.4, 8.6, "Host TX\n(PC / Phone)", "44.1 kHz PCM\n3-FSK + Hann", "#E6F1F8", OI_BLUE),
        (15.0, 26.2, 11.4, 8.6, "BT A2DP\nLink", "SBC (8 subbands)\nSubband 0", "#E6F1F8", OI_BLUE),
        (29.0, 26.2, 12.2, 8.6, "Salvaged TWS\nEarbud", "SPK1 + GND\n(SPK2 floating)", "#FFF3E0", OI_ORANGE),
        (43.8, 26.2, 12.0, 8.6, "Analog Tap\n(SPK1 → ADC)", "Tested: 10 kΩ PD\nRec.: 5-comp AFE", "#FDECE4", OI_VERMILION),
        (58.4, 26.2, 12.4, 8.6, "MCU ADC\nSampling", "Uno: A0 @ 9.61 kHz\nESP: IO34 @ 5.81 kHz", "#E6F5F0", OI_GREEN),
        (73.4, 26.2, 12.0, 8.6, "Goertzel\n3-FSK Bank", "700 / 1100 /\n1700 Hz tones", "#E6F5F0", OI_GREEN),
        (88.0, 26.2, 11.0, 8.6, "Frame &\nCRC-8", "Poly 0x07\nCmd Dispatch", "#F3E8F2", OI_PURPLE),
    ]

    for x, y, w, h, title, sub, fc, ec in blocks:
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.9",
                             facecolor=fc, edgecolor=ec, linewidth=1.1)
        ax.add_patch(box)
        ax.text(x + w / 2, y + h * 0.65, title, ha="center", va="center",
                fontsize=7.2, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + h * 0.25, sub, ha="center", va="center",
                fontsize=5.65, color="#374151")

    for i in range(len(blocks) - 1):
        x1 = blocks[i][0] + blocks[i][2] + 0.35
        x2 = blocks[i + 1][0] - 0.35
        ym = blocks[i][1] + blocks[i][3] / 2
        arr = FancyArrowPatch((x1, ym), (x2, ym), arrowstyle="->", mutation_scale=8.5,
                              linewidth=1.1, color="#374151")
        ax.add_patch(arr)

    # BTL warning pill under TWS Earbud & Analog Tap
    ax.annotate("BTL driver: never ground SPK2", xy=(35.1, 25.8), xytext=(35.1, 22.1),
                ha="center", va="center", fontsize=6.3, fontweight="bold", color=OI_VERMILION,
                arrowprops=dict(arrowstyle="->", color=OI_VERMILION, lw=0.9, mutation_scale=8),
                bbox=dict(boxstyle="round,pad=0.25", fc="#FFF5F0", ec=OI_VERMILION, lw=0.75))

    # Divider line
    ax.plot([1.0, 99.0], [19.4, 19.4], color=GRID, linewidth=0.8, linestyle="--")

    # Section B: Packet Framing
    ax.text(1.0, 17.2, "(b) Packet Frame Structure  (N_trits = 19 + 6L;  6 trits/byte = 2 nibbles × 3 base-3 trits)",
            fontsize=8.2, fontweight="bold", color=INK, va="center")

    fields = [
        (1.0, 9.2, "Lead Carrier\n1700 Hz", "0.50 s TX\n(0.40 s lib)", "#ECEFF1", MUTED, True),
        (10.6, 14.0, "Preamble Sync\n[2, 0, 1, 0, 1, 2]", "6 trits", "#DCEBFA", OI_BLUE, False),
        (24.9, 12.2, "Length (L)\n1 byte", "6 trits\n32 B Uno / 64 B ESP", "#E6F5F0", OI_GREEN, False),
        (37.4, 30.0, "Payload  (L bytes: ASCII or raw binary)", "6 × L trits\n(e.g., HELLO = 30 trits)", "#FFF3E0", OI_ORANGE, False),
        (67.7, 11.8, "CRC-8-CCITT\nPoly 0x07", "6 trits\n(init 0x00)", "#F3E8F2", OI_PURPLE, False),
        (79.8, 9.2, "End\n[2]", "1 trit\n(1700 Hz)", "#FDECE4", OI_VERMILION, False),
        (89.4, 9.6, "Trail Carrier\n1700 Hz", "0.25 s TX\n(0.20 s lib)", "#ECEFF1", MUTED, True),
    ]

    fy, fh = 7.4, 7.6
    for x, w, label, sub, fc, ec, dashed in fields:
        ls = "--" if dashed else "-"
        box = FancyBboxPatch((x, fy), w, fh, boxstyle="round,pad=0.12,rounding_size=0.45",
                             facecolor=fc, edgecolor=ec, linewidth=1.0, linestyle=ls)
        ax.add_patch(box)
        ax.text(x + w / 2, fy + fh * 0.64, label, ha="center", va="center",
                fontsize=6.55 if not dashed else 6.1, fontweight="bold" if not dashed else "normal",
                color=INK if not dashed else "#374151")
        ax.text(x + w / 2, fy + fh * 0.22, sub, ha="center", va="center",
                fontsize=5.85, color="#374151")

    # Bracket showing core frame 19 + 6L trits
    bx1, bx2, by = 10.6, 89.0, 5.4
    ax.plot([bx1, bx1, bx2, bx2], [6.5, by, by, 6.5], color=INK, linewidth=0.9)
    ax.text((bx1 + bx2) / 2, 3.6,
            "Framed Packet = 19 + 6L trits  |  Uno: 180 ms tone + 140 ms gap = 320 ms/trit  |  ESP32: 120 ms tone + 20 ms gap = 140 ms/trit",
            ha="center", va="center", fontsize=6.45, color=INK, fontweight="bold")

    # Bottom timing note for base-3 encoding
    ax.text(50.0, 1.3,
            "Base-3 nibble encoding: N = 9·t₂ + 3·t₁ + t₀  (tᵢ ∈ {0, 1, 2} → 700, 1100, 1700 Hz); 16 valid nibbles of 27 possible states (11 unused).",
            ha="center", va="center", fontsize=6.35, color=MUTED)

    fig.savefig(FIG_DIR / "fig1_architecture_framing.pdf")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figure 2: Net Payload Throughput Curves (3.5 in wide)
# ---------------------------------------------------------------------------
def make_fig2() -> dict:
    L = np.arange(1, 33, dtype=float)
    n_trits = 19.0 + 6.0 * L
    bits = 8.0 * L

    t_uno = 0.32
    t_esp = 0.14
    lead_trail = 0.75  # modem_tx.py: 0.50 s lead + 0.25 s trail

    r_uno = bits / (n_trits * t_uno)
    r_esp = bits / (n_trits * t_esp)
    r_uno_tx = bits / (n_trits * t_uno + lead_trail)
    r_esp_tx = bits / (n_trits * t_esp + lead_trail)

    asym_uno = 8.0 / (6.0 * t_uno)
    asym_esp = 8.0 / (6.0 * t_esp)

    fig, ax = plt.subplots(figsize=(3.5, 2.52))
    ax.plot(L, r_esp, color=OI_BLUE, linewidth=1.7, label="ESP32 bare frame (140 ms/trit)")
    ax.plot(L, r_esp_tx, color=OI_BLUE, linewidth=1.1, linestyle=":", alpha=0.85,
            label="ESP32 + 0.75 s lead/trail")
    ax.axhline(asym_esp, color=OI_BLUE, linestyle="--", linewidth=0.9, alpha=0.65)
    ax.text(31.8, asym_esp + 0.22, f"ESP32 ceiling: {asym_esp:.2f} bps",
            ha="right", va="bottom", fontsize=6.3, color=OI_BLUE, fontweight="bold")

    ax.plot(L, r_uno, color=OI_VERMILION, linewidth=1.7, label="Uno bare frame (320 ms/trit)")
    ax.plot(L, r_uno_tx, color=OI_VERMILION, linewidth=1.1, linestyle=":", alpha=0.85,
            label="Uno + 0.75 s lead/trail")
    ax.axhline(asym_uno, color=OI_VERMILION, linestyle="--", linewidth=0.9, alpha=0.65)
    ax.text(31.8, asym_uno + 0.22, f"Uno ceiling: {asym_uno:.2f} bps",
            ha="right", va="bottom", fontsize=6.3, color=OI_VERMILION, fontweight="bold")

    # Key payload markers
    pts = [(4, "PING\n(4 B)"), (5, "HELLO\n(5 B)"), (7, "STATUS?\nRELAY=1 (7 B)"), (16, "16 B"), (32, "32 B")]
    for lp, lbl in pts:
        re_v = (8 * lp) / ((19 + 6 * lp) * t_esp)
        ru_v = (8 * lp) / ((19 + 6 * lp) * t_uno)
        ax.scatter([lp], [re_v], color=OI_BLUE, s=20, zorder=5, edgecolor="white", linewidth=0.45)
        ax.scatter([lp], [ru_v], color=OI_VERMILION, s=20, zorder=5, edgecolor="white", linewidth=0.45)

    # Clean non-overlapping callouts
    ax.annotate("PING (4 B)", xy=(4, 32 / (43 * t_esp)), xytext=(1.2, 7.65),
                fontsize=6.1, color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))
    ax.annotate("HELLO (5 B)", xy=(5, 40 / (49 * t_esp)), xytext=(5.6, 4.65),
                fontsize=6.1, color=INK, ha="left",
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))
    ax.annotate("7 B cmds", xy=(7, 56 / (61 * t_esp)), xytext=(11.2, 6.15),
                fontsize=6.1, color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))

    ax.set_xlim(0.5, 33.0)
    ax.set_ylim(0, 10.65)
    ax.set_xticks([1, 4, 8, 12, 16, 20, 24, 28, 32])
    ax.set_xlabel("Payload Length, L (bytes)")
    ax.set_ylabel("Net Payload Bitrate (bps)")
    ax.grid(True, axis="both")
    ax.legend(loc="lower right", frameon=True, framealpha=0.93, edgecolor=GRID, borderpad=0.35, labelspacing=0.25)

    fig.savefig(FIG_DIR / "fig2_throughput_curves.pdf")
    plt.close(fig)

    table = {}
    for lp in (4, 5, 7, 16, 32):
        nt = 19 + 6 * lp
        table[str(lp)] = {
            "trits": nt,
            "uno_time_s": round(nt * t_uno, 2),
            "uno_bps": round(8 * lp / (nt * t_uno), 2),
            "esp32_time_s": round(nt * t_esp, 2),
            "esp32_bps": round(8 * lp / (nt * t_esp), 2),
            "uno_tx_time_s": round(nt * t_uno + lead_trail, 2),
            "uno_tx_bps": round(8 * lp / (nt * t_uno + lead_trail), 2),
            "esp32_tx_time_s": round(nt * t_esp + lead_trail, 2),
            "esp32_tx_bps": round(8 * lp / (nt * t_esp + lead_trail), 2),
        }
    return {
        "asymptotic_uno_bps": round(asym_uno, 4),
        "asymptotic_esp32_bps": round(asym_esp, 4),
        "payload_table": table,
    }


# ---------------------------------------------------------------------------
# Figure 3: SBC Subband-0 Placement, Aliasing & Clipping Simulation (7.16 in)
# ---------------------------------------------------------------------------
def make_fig3() -> dict:
    fs_esp_nom = 5800.0
    fs_esp_act = 5814.0
    fs_uno_act = 9614.0
    sbc_sb0 = 44100.0 / 2.0 / 8.0  # 2756.25 Hz

    carriers = [700.0, 1100.0, 1700.0]

    # Exact alias calculations
    h3_1700 = 3.0 * 1700.0  # 5100 Hz
    h5_1700 = 5.0 * 1700.0  # 8500 Hz
    a_esp_h2 = alias_freq(2.0 * 1700.0, fs_esp_act)
    a_esp_h3 = alias_freq(h3_1700, fs_esp_act)
    a_uno_h3 = alias_freq(h3_1700, fs_uno_act)
    a_uno_h4 = alias_freq(4.0 * 1700.0, fs_uno_act)
    a_uno_h5 = alias_freq(h5_1700, fs_uno_act)

    # Exact ESP32 Goertzel coefficients from fsk_config.h / main.cpp
    n_esp = 256
    esp_coeffs = []
    esp_bins = []
    for f in carriers:
        k = round((n_esp * f) / fs_esp_nom)
        omega = (2.0 * math.pi * k) / n_esp
        esp_coeffs.append(2.0 * math.cos(omega))
        esp_bins.append(int(k))

    # Exact Uno Goertzel coefficients from packet_receiver.ino
    n_uno = 160
    uno_coeffs = [1.79447, 1.50482, 0.88785]

    # Excite with pure sine vs hard-clipped sign(sin) at 1700 Hz
    # Use a fixed starting phase=0 to match deterministic evaluation (also compute worst-case phase sweep in JSON)
    def eval_bins(fs: float, n: int, coeffs: list[float], phase: float = 0.0) -> dict:
        t = np.arange(n) / fs
        sine = np.sin(2.0 * np.pi * 1700.0 * t + phase)
        sq = np.sign(sine)
        sq[sq == 0] = 1.0

        p_sine = [goertzel_power(sine, c) for c in coeffs]
        p_sq = [goertzel_power(sq, c) for c in coeffs]

        def rel_db(powers: list[float]) -> list[float]:
            ref = max(powers[2], 1e-30)
            return [10.0 * math.log10(max(p, 1e-30) / ref) for p in powers]

        db_sine = rel_db(p_sine)
        db_sq = rel_db(p_sq)
        dom_sine = p_sine[2] / max(p_sine[0], p_sine[1], 1e-30)
        dom_sq = p_sq[2] / max(p_sq[0], p_sq[1], 1e-30)
        dom_sine_db = 10.0 * math.log10(dom_sine)
        dom_sq_db = 10.0 * math.log10(dom_sq)
        return {
            "powers_sine": p_sine,
            "powers_clipped": p_sq,
            "rel_db_sine": [round(v, 2) for v in db_sine],
            "rel_db_clipped": [round(v, 2) for v in db_sq],
            "dominance_ratio_sine": round(dom_sine, 2),
            "dominance_ratio_clipped": round(dom_sq, 2),
            "dominance_db_sine": round(dom_sine_db, 2),
            "dominance_db_clipped": round(dom_sq_db, 2),
            "dominance_loss_db": round(dom_sine_db - dom_sq_db, 2),
            "dominant_non_target_idx_clipped": int(0 if p_sq[0] >= p_sq[1] else 1),
        }

    esp_sim = eval_bins(fs_esp_act, n_esp, esp_coeffs, phase=0.0)
    esp_sim_5800 = eval_bins(fs_esp_nom, n_esp, esp_coeffs, phase=0.0)
    uno_sim = eval_bins(fs_uno_act, n_uno, uno_coeffs, phase=0.0)

    # Also evaluate phase sensitivity over 360 deg (worst-case dominance for clipped wave)
    phases = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    esp_sq_dom_min = min(eval_bins(fs_esp_act, n_esp, esp_coeffs, ph)["dominance_db_clipped"] for ph in phases)
    uno_sq_dom_min = min(eval_bins(fs_uno_act, n_uno, uno_coeffs, ph)["dominance_db_clipped"] for ph in phases)

    # Also evaluate exact 1700 Hz harmonic amplitudes for pure square wave (Fourier 4/(n*pi))
    fourier_3rd_db = 20.0 * math.log10(1.0 / 3.0)  # -9.54 dB
    fourier_5th_db = 20.0 * math.log10(1.0 / 5.0)  # -13.98 dB

    # Plot Figure 3
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.95),
                                    gridspec_kw={"width_ratios": [1.14, 1.0], "wspace": 0.34})

    # Panel (a): Spectrum & harmonic aliases
    ax1.axvspan(0, sbc_sb0, color="#E6F1F8", alpha=0.72, zorder=0, label="SBC Subband 0 (0–2756.25 Hz)")
    ax1.axvline(sbc_sb0, color=OI_BLUE, linestyle="--", linewidth=0.95, zorder=1)
    ax1.text(sbc_sb0 - 38, 1.18, "2756.25 Hz", ha="right", va="top", fontsize=5.6, color=OI_BLUE, rotation=90)

    # Active carriers
    c_heights = [0.95, 0.95, 0.95]
    ax1.vlines(carriers, 0, c_heights, color=INK, linewidth=2.2, zorder=3, label="Active carriers (700, 1100, 1700 Hz)")
    ax1.scatter(carriers, c_heights, color=INK, s=22, zorder=4)
    ax1.text(700 - 25, 0.99, "700 Hz", ha="right", va="bottom", fontsize=5.75, fontweight="bold", color=INK)
    ax1.text(1100, 0.99, "1100 Hz", ha="center", va="bottom", fontsize=5.75, fontweight="bold", color=INK)
    ax1.text(1700, 0.99, "1700 Hz", ha="center", va="bottom", fontsize=5.75, fontweight="bold", color=INK)

    # Folded harmonics (marker stems)
    ax1.vlines([a_esp_h3], 0, [0.58], color=OI_VERMILION, linewidth=1.75, linestyle="-", zorder=5,
               label=f"ESP32 alias: |5814−5100| = {a_esp_h3:.0f} Hz (3×1700)")
    ax1.scatter([a_esp_h3], [0.58], color=OI_VERMILION, marker="^", s=34, zorder=6)

    ax1.vlines([a_uno_h5], 0, [0.46], color=OI_GREEN, linewidth=1.75, linestyle="-", zorder=5,
               label=f"Uno alias: |9614−8500| = {a_uno_h5:.0f} Hz (5×1700)")
    ax1.scatter([a_uno_h5], [0.46], color=OI_GREEN, marker="s", s=30, zorder=6)

    ax1.vlines([a_esp_h2], 0, [0.34], color=OI_VERMILION, linewidth=1.1, linestyle=":", zorder=4)
    ax1.scatter([a_esp_h2], [0.34], color=OI_VERMILION, marker="^", s=20, zorder=5)
    ax1.text(a_esp_h2 - 35, 0.37, f"2×1700\n→{a_esp_h2:.0f} Hz\n(ESP32)", ha="center", va="bottom",
             fontsize=5.2, color=OI_VERMILION)

    ax1.vlines([a_uno_h4], 0, [0.24], color=OI_GREEN, linewidth=1.1, linestyle=":", zorder=4)
    ax1.scatter([a_uno_h4], [0.24], color=OI_GREEN, marker="s", s=19, zorder=5)
    ax1.text(a_uno_h4, 0.275, f"4×1700\n→{a_uno_h4:.0f} Hz\n(Uno)", ha="center", va="bottom",
             fontsize=5.2, color=OI_GREEN)

    # Callout arrows for the 14 Hz proximity
    ax1.annotate("14 Hz from\n700 Hz bin", xy=(a_esp_h3, 0.58), xytext=(70, 0.72),
                 fontsize=5.65, fontweight="bold", color=OI_VERMILION,
                 arrowprops=dict(arrowstyle="->", color=OI_VERMILION, lw=0.85, mutation_scale=8))
    ax1.annotate("14 Hz from\n1100 Hz bin", xy=(a_uno_h5, 0.46), xytext=(1250, 0.61),
                 fontsize=5.65, fontweight="bold", color=OI_GREEN,
                 arrowprops=dict(arrowstyle="->", color=OI_GREEN, lw=0.85, mutation_scale=8))

    ax1.set_xlim(0, 3120)
    ax1.set_ylim(0, 1.24)
    ax1.set_xlabel("Frequency (Hz)")
    ax1.set_ylabel("Normalized Schematic Level")
    ax1.set_title("(a) SBC Subband 0 & 1700 Hz Aliases", fontsize=8.0)
    ax1.set_yticks([0, 0.5, 1.0])
    ax1.grid(True, axis="x")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.23), ncol=1,
               frameon=False, fontsize=6.2, handlelength=1.8)

    # Panel (b): Simulated Goertzel power bins (dB rel. to 1700 Hz)
    x = np.arange(3)
    width = 0.20
    floor_db = -55.0

    def plot_bars(vals: list[float], offset: float, color: str, hatch: str, label: str) -> None:
        clipped_vals = [max(v, floor_db) for v in vals]
        # Draw bars downward from 0 dB down to val (relative dB <= 0)
        heights = [v - floor_db for v in clipped_vals]
        ax2.bar(x + offset, heights, width=width, bottom=floor_db, color=color,
                edgecolor="white", linewidth=0.4, hatch=hatch, label=label, zorder=3)

    plot_bars(esp_sim["rel_db_sine"], -1.5 * width, OI_SKY, "",
              f"ESP32 pure sine (dom={esp_sim['dominance_db_sine']:.1f} dB)")
    plot_bars(esp_sim["rel_db_clipped"], -0.5 * width, OI_VERMILION, "//",
              f"ESP32 clipped (dom={esp_sim['dominance_db_clipped']:.1f} dB)")
    plot_bars(uno_sim["rel_db_sine"], 0.5 * width, "#8FD3BF", "",
              f"Uno pure sine (dom={uno_sim['dominance_db_sine']:.1f} dB)")
    plot_bars(uno_sim["rel_db_clipped"], 1.5 * width, OI_GREEN, "..",
              f"Uno clipped (dom={uno_sim['dominance_db_clipped']:.1f} dB)")

    # ESP32 dominance gate threshold: -10 log10(2.2) = -3.42 dB relative to carrier
    gate_db = -10.0 * math.log10(2.2)
    ax2.axhline(gate_db, color=INK, linestyle="--", linewidth=0.95, zorder=4)
    ax2.text(0.45, gate_db + 1.3, f"ESP32 gate ({gate_db:.2f} dB)", ha="center", va="bottom",
             fontsize=5.55, color=INK, fontweight="bold")

    # Annotate exact clipped alias bins
    ax2.text(0 - 0.5 * width, esp_sim["rel_db_clipped"][0] + 1.2,
             f"{esp_sim['rel_db_clipped'][0]:.1f}", ha="center", va="bottom",
             fontsize=5.6, color=OI_VERMILION, fontweight="bold")
    ax2.text(1 + 1.5 * width, uno_sim["rel_db_clipped"][1] + 1.2,
             f"{uno_sim['rel_db_clipped'][1]:.1f}", ha="center", va="bottom",
             fontsize=5.6, color=OI_GREEN, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(["700 Hz\n(Sym 0)", "1100 Hz\n(Sym 1)", "1700 Hz\n(Sym 2)"])
    ax2.set_ylim(floor_db, 5.5)
    ax2.set_ylabel("Goertzel Power rel. to 1700 Hz (dB)")
    ax2.set_title("(b) Goertzel Bins: Sine vs. Hard-Clipped", fontsize=8.0)
    ax2.grid(True, axis="y")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.23), ncol=1,
               frameon=False, fontsize=6.2, handlelength=1.8)

    fig.subplots_adjust(bottom=0.31)
    fig.savefig(FIG_DIR / "fig3_sbc_aliasing.pdf")
    plt.close(fig)

    return {
        "sbc_subband0_hz": sbc_sb0,
        "esp32_fs_nominal_hz": fs_esp_nom,
        "esp32_fs_actual_hz": fs_esp_act,
        "esp32_goertzel_bins": esp_bins,
        "esp32_goertzel_coeffs": [round(c, 5) for c in esp_coeffs],
        "uno_fs_actual_hz": fs_uno_act,
        "uno_goertzel_coeffs": uno_coeffs,
        "esp32_alias_2x1700_hz": round(a_esp_h2, 2),
        "esp32_alias_3x1700_hz": round(a_esp_h3, 2),
        "esp32_alias_3x1700_offset_from_700_hz": round(abs(a_esp_h3 - 700.0), 2),
        "uno_alias_3x1700_hz": round(a_uno_h3, 2),
        "uno_alias_4x1700_hz": round(a_uno_h4, 2),
        "uno_alias_5x1700_hz": round(a_uno_h5, 2),
        "uno_alias_5x1700_offset_from_1100_hz": round(abs(a_uno_h5 - 1100.0), 2),
        "square_wave_3rd_harmonic_db": round(fourier_3rd_db, 2),
        "square_wave_5th_harmonic_db": round(fourier_5th_db, 2),
        "esp32_gate_ratio": 2.2,
        "esp32_gate_db": round(10.0 * math.log10(2.2), 2),
        "esp32_sim_at_5814hz_n256": esp_sim,
        "esp32_sim_at_5800hz_n256": esp_sim_5800,
        "uno_sim_at_9614hz_n160": uno_sim,
        "esp32_clipped_min_dominance_db_over_phase": round(esp_sq_dom_min, 2),
        "uno_clipped_min_dominance_db_over_phase": round(uno_sq_dom_min, 2),
    }


# ---------------------------------------------------------------------------
# Figure 4: Recommended 5-Component Passive AFE Schematic & Transfer Function
# ---------------------------------------------------------------------------
def draw_resistor_h(ax, x0, x1, y, amp=1.1, label=None, label_pos="top", color=INK):
    L = x1 - x0
    lead = L * 0.2
    xs = [x0, x0 + lead]
    ys = [y, y]
    n_zig = 6
    zig_w = (L - 2 * lead) / n_zig
    for i in range(n_zig):
        xm = x0 + lead + (i + 0.5) * zig_w
        xs.append(xm)
        ys.append(y + (amp if i % 2 == 0 else -amp))
    xs += [x1 - lead, x1]
    ys += [y, y]
    ax.plot(xs, ys, color=color, linewidth=1.15)
    if label:
        dy = 3.2 if label_pos == "top" else -3.3
        ax.text((x0 + x1) / 2, y + dy, label, ha="center", va="center", fontsize=5.65, color=INK)


def draw_resistor_v(ax, x, y0, y1, amp=1.0, label=None, side="right", color=INK):
    L = y1 - y0
    lead = L * 0.2
    ys = [y0, y0 + lead]
    xs = [x, x]
    n_zig = 6
    zig_h = (L - 2 * lead) / n_zig
    for i in range(n_zig):
        ym = y0 + lead + (i + 0.5) * zig_h
        ys.append(ym)
        xs.append(x + (amp if i % 2 == 0 else -amp))
    ys += [y1 - lead, y1]
    xs += [x, x]
    ax.plot(xs, ys, color=color, linewidth=1.15)
    if label:
        dx = 1.8 if side == "right" else -1.8
        ha = "left" if side == "right" else "right"
        ax.text(x + dx, (y0 + y1) / 2, label, ha=ha, va="center", fontsize=5.9, color=INK)


def draw_cap_h(ax, x0, x1, y, gap=0.9, plate_h=2.0, label=None, label_pos="bottom", color=INK):
    xm = (x0 + x1) / 2
    ax.plot([x0, xm - gap / 2], [y, y], color=color, linewidth=1.15)
    ax.plot([xm + gap / 2, x1], [y, y], color=color, linewidth=1.15)
    ax.plot([xm - gap / 2, xm - gap / 2], [y - plate_h / 2, y + plate_h / 2], color=color, linewidth=1.4)
    ax.plot([xm + gap / 2, xm + gap / 2], [y - plate_h / 2, y + plate_h / 2], color=color, linewidth=1.4)
    if label:
        dy = -(plate_h / 2 + 2.3) if label_pos == "bottom" else (plate_h / 2 + 2.2)
        ax.text(xm, y + dy, label, ha="center", va="center", fontsize=5.65, color=INK)


def draw_cap_v(ax, x, y0, y1, gap=0.85, plate_w=2.4, label=None, side="right", color=INK):
    ym = (y0 + y1) / 2
    ax.plot([x, x], [y0, ym - gap / 2], color=color, linewidth=1.15)
    ax.plot([x, x], [ym + gap / 2, y1], color=color, linewidth=1.15)
    ax.plot([x - plate_w / 2, x + plate_w / 2], [ym - gap / 2, ym - gap / 2], color=color, linewidth=1.4)
    ax.plot([x - plate_w / 2, x + plate_w / 2], [ym + gap / 2, ym + gap / 2], color=color, linewidth=1.4)
    if label:
        dx = 1.65 if side == "right" else -1.65
        ha = "left" if side == "right" else "right"
        ax.text(x + dx, ym, label, ha=ha, va="center", fontsize=5.2, color=INK)


def draw_gnd(ax, x, y, w=2.6, color=INK):
    ax.plot([x, x], [y, y - 0.9], color=color, linewidth=1.05)
    ax.plot([x - w / 2, x + w / 2], [y - 0.9, y - 0.9], color=color, linewidth=1.2)
    ax.plot([x - w * 0.32, x + w * 0.32], [y - 1.55, y - 1.55], color=color, linewidth=1.0)
    ax.plot([x - w * 0.14, x + w * 0.14], [y - 2.15, y - 2.15], color=color, linewidth=0.85)


def make_fig4() -> dict:
    c_ac = 1.0e-6
    r_s = 4700.0
    c_lp = 22e-9
    c_lp_bad = 100e-9

    # Uno (5 V) and ESP32 (3.3 V)
    r1_uno, r2_uno, vcc_uno = 15000.0, 15000.0, 5.0
    r1_esp, r2_esp, vcc_esp = 22000.0, 15000.0, 3.3

    rb_uno = (r1_uno * r2_uno) / (r1_uno + r2_uno)
    rb_esp = (r1_esp * r2_esp) / (r1_esp + r2_esp)

    vbias_uno = vcc_uno * r2_uno / (r1_uno + r2_uno)
    vbias_esp = vcc_esp * r2_esp / (r1_esp + r2_esp)

    req_uno = (r_s * rb_uno) / (r_s + rb_uno)
    req_esp = (r_s * rb_esp) / (r_s + rb_esp)

    fc_hp_uno = 1.0 / (2.0 * np.pi * (r_s + rb_uno) * c_ac)
    fc_hp_esp = 1.0 / (2.0 * np.pi * (r_s + rb_esp) * c_ac)
    fc_lp_uno = 1.0 / (2.0 * np.pi * req_uno * c_lp)
    fc_lp_esp = 1.0 / (2.0 * np.pi * req_esp * c_lp)
    fc_lp_uno_100n = 1.0 / (2.0 * np.pi * req_uno * c_lp_bad)
    fc_lp_esp_100n = 1.0 / (2.0 * np.pi * req_esp * c_lp_bad)

    # Unpowered ESD clamp-diode current at 4.2 V peak
    i_clamp_4v2_ideal_ma = (4.2 / r_s) * 1e3
    i_clamp_4v2_vd03_ma = ((4.2 - 0.3) / r_s) * 1e3

    freqs = np.logspace(1, 6, 1200)
    h_uno = 20.0 * np.log10(np.abs(afe_transfer(freqs, c_ac, r_s, r1_uno, r2_uno, c_lp)))
    h_esp = 20.0 * np.log10(np.abs(afe_transfer(freqs, c_ac, r_s, r1_esp, r2_esp, c_lp)))
    h_esp_100n = 20.0 * np.log10(np.abs(afe_transfer(freqs, c_ac, r_s, r1_esp, r2_esp, c_lp_bad)))

    def eval_pts(r1, r2, clp):
        test_f = np.array([700.0, 1100.0, 1700.0, 5100.0, 8500.0, 250000.0, 1000000.0])
        mags = 20.0 * np.log10(np.abs(afe_transfer(test_f, c_ac, r_s, r1, r2, clp)))
        ref700 = mags[0]
        return {f"{int(f)}Hz": {"abs_db": round(float(m), 2), "rel_700hz_db": round(float(m - ref700), 2)}
                for f, m in zip(test_f, mags)}

    pts_uno = eval_pts(r1_uno, r2_uno, c_lp)
    pts_esp = eval_pts(r1_esp, r2_esp, c_lp)
    pts_esp_100n = eval_pts(r1_esp, r2_esp, c_lp_bad)

    fig = plt.figure(figsize=(7.16, 3.12))
    fig.suptitle("Recommended Design — Analytical Model, Not Yet Bench-Verified",
                 fontsize=8.3, fontweight="bold", color=OI_VERMILION, y=0.985)

    # Panel (a): Vector Schematic Comparison
    ax1 = fig.add_axes([0.01, 0.05, 0.49, 0.86])
    ax1.set_xlim(0, 58)
    ax1.set_ylim(0, 46)
    ax1.axis("off")

    # Top box: Legacy Tested Tap
    legacy_bg = FancyBboxPatch((0.8, 30.8), 56.2, 13.4, boxstyle="round,pad=0.3,rounding_size=0.8",
                               facecolor="#F8FAFC", edgecolor=MUTED, linewidth=0.85)
    ax1.add_patch(legacy_bg)
    ax1.text(2.0, 42.6, "(a1) Legacy Tested Bench Tap (Repo Photos)", fontsize=6.9, fontweight="bold", color=INK, va="center")

    tws1 = FancyBboxPatch((2.2, 33.2), 11.2, 7.6, boxstyle="round,pad=0.15,rounding_size=0.5",
                          facecolor="#FFF3E0", edgecolor=OI_ORANGE, linewidth=0.9)
    ax1.add_patch(tws1)
    ax1.text(7.8, 38.0, "TWS\nSPK1", ha="center", va="center", fontsize=6.0, fontweight="bold", color=INK)
    ax1.text(7.8, 34.6, "GND", ha="center", va="center", fontsize=5.7, color=INK)
    # SPK2 floating
    ax1.plot([13.5, 19.2], [39.3, 39.3], color=OI_VERMILION, lw=0.9, ls=":")
    ax1.text(19.8, 39.3, "SPK2: NC (float)", ha="left", va="center", fontsize=5.5, color=OI_VERMILION, fontweight="bold")
    # SPK1 direct to ADC
    ax1.plot([13.5, 42.0], [37.0, 37.0], color=INK, lw=1.15)
    ax1.scatter([33.5], [37.0], color=INK, s=11, zorder=5)
    draw_resistor_v(ax1, 33.5, 32.8, 37.0, amp=0.85, label="10 kΩ", side="left")
    ax1.plot([13.5, 42.0], [32.8, 32.8], color=INK, lw=1.05)
    ax1.scatter([33.5], [32.8], color=INK, s=11, zorder=5)
    mcu1 = FancyBboxPatch((42.0, 32.0), 13.6, 7.2, boxstyle="round,pad=0.15,rounding_size=0.5",
                          facecolor="#E6F5F0", edgecolor=OI_GREEN, linewidth=0.9)
    ax1.add_patch(mcu1)
    ax1.text(48.8, 36.8, "MCU ADC", ha="center", va="center", fontsize=6.1, fontweight="bold", color=INK)
    ax1.text(48.8, 34.5, "A0 / IO34", ha="center", va="center", fontsize=5.6, color="#374151")
    ax1.text(48.8, 32.8, "GND", ha="center", va="center", fontsize=5.4, color="#374151")

    # Bottom box: Recommended 5-component passive AFE
    rec_bg = FancyBboxPatch((0.8, 1.0), 56.2, 28.0, boxstyle="round,pad=0.3,rounding_size=0.8",
                            facecolor="#FFFBF7", edgecolor=OI_VERMILION, linewidth=1.0)
    ax1.add_patch(rec_bg)
    ax1.text(2.0, 27.3, "(a2) Recommended 5-Component Passive AFE",
             fontsize=6.7, fontweight="bold", color=OI_VERMILION, va="center")

    tws2 = FancyBboxPatch((2.2, 10.6), 9.6, 10.6, boxstyle="round,pad=0.15,rounding_size=0.5",
                          facecolor="#FFF3E0", edgecolor=OI_ORANGE, linewidth=0.95)
    ax1.add_patch(tws2)
    ax1.text(7.0, 17.6, "TWS\nSPK1", ha="center", va="center", fontsize=6.0, fontweight="bold", color=INK)
    ax1.text(7.0, 12.2, "GND", ha="center", va="center", fontsize=5.7, color=INK)
    # SPK2 NC
    ax1.plot([11.9, 15.8], [20.5, 20.5], color=OI_VERMILION, lw=0.95, ls=":")
    ax1.text(16.2, 20.5, "SPK2: NC (float)", ha="left", va="center", fontsize=5.3, color=OI_VERMILION, fontweight="bold")

    # Main signal rail y = 16.0
    sy = 16.0
    ax1.plot([11.9, 13.8], [sy, sy], color=INK, lw=1.15)
    draw_cap_h(ax1, 13.8, 19.6, sy, gap=0.85, plate_h=2.7, label="C_ac\n1 µF", label_pos="bottom")
    ax1.plot([19.6, 21.8], [sy, sy], color=INK, lw=1.15)
    draw_resistor_h(ax1, 21.8, 30.8, sy, amp=1.05, label="R_s\n4.7 kΩ", label_pos="bottom")
    ax1.plot([30.8, 45.2], [sy, sy], color=INK, lw=1.15)

    # Junction nodes at x=33.8 (bias divider) and x=39.4 (C_lp)
    ax1.scatter([33.8, 39.1], [sy, sy], color=INK, s=13, zorder=5)

    # VCC bar above R1
    ax1.plot([31.8, 35.8], [24.7, 24.7], color=OI_BLUE, lw=1.4)
    ax1.text(33.8, 25.8, "VCC (5V/3.3V)", ha="center", va="center", fontsize=5.2, color=OI_BLUE, fontweight="bold")
    draw_resistor_v(ax1, 33.8, sy, 24.7, amp=0.9, label="R1", side="right")

    # R2 to GND
    draw_resistor_v(ax1, 33.8, 6.2, sy, amp=0.9, label="R2", side="right")
    draw_gnd(ax1, 33.8, 6.2, w=2.5)

    # C_lp to GND
    draw_cap_v(ax1, 39.1, 6.2, sy, gap=0.8, plate_w=2.0, label="C_lp\n22 nF", side="right")
    draw_gnd(ax1, 39.1, 6.2, w=2.5)

    # TWS GND -> common GND
    ax1.plot([11.9, 14.5], [11.6, 11.6], color=INK, lw=1.05)
    ax1.plot([14.5, 14.5], [11.6, 6.2], color=INK, lw=1.05)
    draw_gnd(ax1, 14.5, 6.2, w=2.5)

    # MCU block
    mcu2 = FancyBboxPatch((45.2, 10.6), 10.8, 10.6, boxstyle="round,pad=0.15,rounding_size=0.5",
                          facecolor="#E6F5F0", edgecolor=OI_GREEN, linewidth=0.95)
    ax1.add_patch(mcu2)
    ax1.text(50.6, 17.2, "MCU ADC", ha="center", va="center", fontsize=5.9, fontweight="bold", color=INK)
    ax1.text(50.6, 14.6, "A0 / IO34", ha="center", va="center", fontsize=5.4, color="#374151")
    ax1.text(50.6, 12.2, "GND", ha="center", va="center", fontsize=5.2, color="#374151")
    ax1.plot([50.6, 50.6], [10.6, 6.2], color=INK, lw=1.05)
    draw_gnd(ax1, 50.6, 6.2, w=2.5)

    # Small values note at bottom of schematic box
    ax1.text(28.9, 2.3,
             "Uno (5 V): R1=15k, R2=15k (2.50 V)  |  ESP32 (3.3 V): R1=22k, R2=15k (1.34 V)",
             ha="center", va="center", fontsize=5.0, color=INK, fontweight="bold")

    # Panel (b): Bode magnitude plot
    ax2 = fig.add_axes([0.565, 0.17, 0.42, 0.72])
    ax2.axvspan(700, 1700, color="#E6F5F0", alpha=0.85, zorder=0, label="3-FSK passband (700–1700 Hz)")
    ax2.semilogx(freqs, h_uno, color=OI_GREEN, linewidth=1.6, label="Uno 5-comp (22 nF)")
    ax2.semilogx(freqs, h_esp, color=OI_BLUE, linewidth=1.6, linestyle="-", label="ESP32 5-comp (22 nF)")
    ax2.semilogx(freqs, h_esp_100n, color=OI_VERMILION, linewidth=1.2, linestyle="--",
                 label="ESP32 w/ 100 nF (tilt!)")

    # Vertical reference lines (labels placed cleanly at top whitespace)
    for fv, lbl, col, dx in [(5100, "5.1 kHz", MUTED, -400), (8500, "8.5 kHz", MUTED, 1500), (250000, "250 kHz", OI_ORANGE, 0)]:
        ax2.axvline(fv, color=col, linestyle=":", linewidth=0.85, zorder=1)
        ax2.text(fv + dx, -1.2, lbl, ha="center", va="top", fontsize=5.2, color=col, rotation=90)

    ax2.set_xlim(10, 1e6)
    ax2.set_ylim(-52, 2)
    ax2.set_xlabel("Frequency (Hz)")
    ax2.set_ylabel("|H(jω)| Magnitude (dB)")
    ax2.set_title("(b) Exact Nodal RC Transfer Function")
    ax2.grid(True, which="major")
    ax2.legend(loc="lower left", frameon=True, framealpha=0.92, edgecolor=GRID, fontsize=6.1, borderpad=0.3)

    fig.savefig(FIG_DIR / "fig4_recommended_afe.pdf")
    plt.close(fig)

    return {
        "c_ac_uf": 1.0,
        "r_s_ohm": r_s,
        "c_lp_nf": 22.0,
        "i_clamp_4v2_ideal_ma": round(i_clamp_4v2_ideal_ma, 3),
        "i_clamp_4v2_vd03_ma": round(i_clamp_4v2_vd03_ma, 3),
        "uno": {
            "r1_kohm": 15.0,
            "r2_kohm": 15.0,
            "rb_kohm": round(rb_uno / 1e3, 3),
            "r_eq_kohm": round(req_uno / 1e3, 3),
            "v_bias_v": round(vbias_uno, 3),
            "fc_hp_hz": round(fc_hp_uno, 2),
            "fc_lp_hz": round(fc_lp_uno, 1),
            "fc_lp_100nf_hz": round(fc_lp_uno_100n, 1),
            "response_22nf": pts_uno,
        },
        "esp32": {
            "r1_kohm": 22.0,
            "r2_kohm": 15.0,
            "rb_kohm": round(rb_esp / 1e3, 3),
            "r_eq_kohm": round(req_esp / 1e3, 3),
            "v_bias_v": round(vbias_esp, 3),
            "fc_hp_hz": round(fc_hp_esp, 2),
            "fc_lp_hz": round(fc_lp_esp, 1),
            "fc_lp_100nf_hz": round(fc_lp_esp_100n, 1),
            "response_22nf": pts_esp,
            "response_100nf": pts_esp_100n,
        },
    }


# ---------------------------------------------------------------------------
# Figure 5: Exact Clopper-Pearson 95% Confidence Intervals vs Sample Size
# ---------------------------------------------------------------------------
def make_fig5() -> dict:
    # Verify SciPy beta.ppf against pure-Python binomial CDF bisection
    cp_4_4_sp = clopper_pearson_95(4, 4)
    cp_4_4_py = clopper_pearson_bisection(4, 4)
    assert abs(cp_4_4_sp[0] - cp_4_4_py[0]) < 1e-10 and abs(cp_4_4_sp[1] - cp_4_4_py[1]) < 1e-10

    ns = np.unique(np.round(np.logspace(np.log10(2), np.log10(1000), 160)).astype(int))
    lo_100 = np.array([clopper_pearson_95(n, n)[0] for n in ns])
    lo_95 = np.array([clopper_pearson_95(round(0.95 * n), n)[0] for n in ns])
    hi_95 = np.array([clopper_pearson_95(round(0.95 * n), n)[1] for n in ns])

    fig, ax = plt.subplots(figsize=(3.5, 2.52))
    ax.fill_between(ns, lo_100 * 100, 100.0, color=OI_BLUE, alpha=0.18, label="95% CI: 0 errors (k = N)")
    ax.plot(ns, lo_100 * 100, color=OI_BLUE, linewidth=1.65)
    ax.fill_between(ns, lo_95 * 100, hi_95 * 100, color=OI_ORANGE, alpha=0.16,
                    label="95% CI: 95% obs. (k ≈ 0.95N)")
    ax.plot(ns, lo_95 * 100, color=OI_ORANGE, linewidth=1.15, linestyle="--")
    ax.plot(ns, hi_95 * 100, color=OI_ORANGE, linewidth=1.15, linestyle="--")
    ax.axhline(95.0, color=MUTED, linestyle=":", linewidth=0.9, label="95% PDR threshold")

    # Key markers
    lo_200, hi_200 = clopper_pearson_95(200, 200)
    lo_500, hi_500 = clopper_pearson_95(500, 500)
    lo_200_95, hi_200_95 = clopper_pearson_95(190, 200)
    lo_500_95, hi_500_95 = clopper_pearson_95(475, 500)

    # Plot Uno 4/4 pilot interval
    ax.plot([4, 4], [cp_4_4_sp[0] * 100, 100.0], color=OI_VERMILION, linewidth=2.2, zorder=5)
    ax.scatter([4], [cp_4_4_sp[0] * 100], color=OI_VERMILION, s=26, zorder=6)
    ax.annotate(f"Uno pilot: 4/4\n[{cp_4_4_sp[0]*100:.1f}%, 100%]",
                xy=(4.15, cp_4_4_sp[0] * 100 + 0.5), xytext=(6.8, 50.0),
                fontsize=5.8, fontweight="bold", color=OI_VERMILION,
                arrowprops=dict(arrowstyle="->", color=OI_VERMILION, lw=0.85, mutation_scale=8))

    # Plot N=200 and N=500 target lower bounds (0 errors)
    ax.scatter([200, 500], [lo_200 * 100, lo_500 * 100], color=OI_GREEN, s=24, zorder=6, edgecolor="white", lw=0.45)
    ax.annotate(f"N=200\n≥{lo_200*100:.1f}%", xy=(200, lo_200 * 100 - 0.5), xytext=(95, 76.5),
                fontsize=6.0, color=OI_GREEN, fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="->", color=OI_GREEN, lw=0.85, mutation_scale=8))
    ax.annotate(f"N=500\n≥{lo_500*100:.1f}%", xy=(500, lo_500 * 100 - 0.5), xytext=(440, 74.0),
                fontsize=6.0, color=OI_GREEN, fontweight="bold", ha="center",
                arrowprops=dict(arrowstyle="->", color=OI_GREEN, lw=0.85, mutation_scale=8))

    ax.set_xscale("log")
    ax.set_xlim(2, 1000)
    ax.set_ylim(30, 102.5)
    ax.set_xlabel("Packets Tested, N (log scale)")
    ax.set_ylabel("Exact 95% Clopper–Pearson CI (%)")
    ax.grid(True, which="major")
    ax.legend(loc="lower right", frameon=True, framealpha=0.93, edgecolor=GRID, fontsize=6.2, borderpad=0.32)

    fig.savefig(FIG_DIR / "fig5_confidence_power.pdf")
    plt.close(fig)

    # Exact one-sided 95% Poisson upper bound for 0 false positives: -ln(0.05) / T_hours
    lam_95 = -math.log(0.05)
    fp_10m_per_hr = lam_95 / (10.0 / 60.0)
    fp_4h_per_hr = lam_95 / 4.0

    return {
        "cp_4_4_scipy": [round(cp_4_4_sp[0], 4), round(cp_4_4_sp[1], 4)],
        "cp_4_4_bisection": [round(cp_4_4_py[0], 4), round(cp_4_4_py[1], 4)],
        "cp_200_200": [round(lo_200, 4), round(hi_200, 4)],
        "cp_500_500": [round(lo_500, 4), round(hi_500, 4)],
        "cp_190_200": [round(lo_200_95, 4), round(hi_200_95, 4)],
        "cp_475_500": [round(lo_500_95, 4), round(hi_500_95, 4)],
        "poisson_0_events_95_upper_count": round(lam_95, 4),
        "poisson_0_fp_10min_per_hr": round(fp_10m_per_hr, 2),
        "poisson_0_fp_4hr_per_hr": round(fp_4h_per_hr, 2),
    }


def main() -> None:
    metrics = {
        "bench_photos": copy_bench_photos(),
        "throughput": (make_fig1(), make_fig2())[1],
        "aliasing_and_clipping": make_fig3(),
        "recommended_afe": make_fig4(),
        "confidence_intervals": make_fig5(),
    }
    out_path = FIG_DIR / "computed_metrics.json"
    out_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"[OK] Generated 5 vector PDFs + copied 2 bench photos + wrote {out_path}")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
