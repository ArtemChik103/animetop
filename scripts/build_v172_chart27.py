"""
Generate Chart 27 (`docs/release_v140/27_v172_east_west_decade_flip.png`):
- Left panel: 60-year East-West Z-gap trajectory (1960s-2020s) for All, Standalone, Sequel, and obs=5
- Right panel: 1990s vs 2020s cultural gap shift across Top-5 genres (Drama, Action, Comedy, Fantasy, Sci-Fi)

Reads exclusively from public/data/east_west_decade_shift.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = ROOT / "docs" / "release_v140" / "27_v172_east_west_decade_flip.png"

BG = "#0b0f19"
PANEL = "#111827"
GRID = "#1e293b"
TXT = "#e2e8f0"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
EMERALD = "#34d399"
AMBER = "#fbbf24"
ROSE = "#fb7185"


def main() -> None:
    rep = json.loads((PUB / "east_west_decade_shift.json").read_text(encoding="utf-8"))
    decs = rep["by_decade"]
    gs = rep["genre_shifts_1990s_to_2020s"]

    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TXT,
        "xtick.color": MUTED,
        "ytick.color": TXT,
        "text.color": TXT,
        "font.family": "DejaVu Sans",
    })

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.8), gridspec_kw={"width_ratios": [1.28, 1.0]})
    fig.patch.set_facecolor(BG)

    # Left: decade trajectories
    x = np.arange(len(decs))
    labels = [f"{d['decade']}\n(n={d['n']})" for d in decs]
    m_all = np.array([float(d["all"]["mean"]) for d in decs])
    lo_all = m_all - np.array([float(d["all"]["ci95"][0]) for d in decs])
    hi_all = np.array([float(d["all"]["ci95"][1]) for d in decs]) - m_all
    m_st = np.array([float(d["standalone"]["mean"]) for d in decs])
    m_o5 = np.array([float(d["obs5"]["mean"]) if d["obs5"]["n"] >= 5 else np.nan for d in decs])
    m_sq = np.array([float(d["sequel"]["mean"]) if d["sequel"]["n"] >= 5 else np.nan for d in decs])

    ax1.axhline(0.0, color=MUTED, linestyle="--", linewidth=1.1, zorder=1)
    ax1.errorbar(x, m_all, yerr=[lo_all, hi_all], fmt="o-", color=CYAN, ecolor=CYAN, elinewidth=1.8, capsize=4, linewidth=2.4, markersize=7, label="All titles ± 95% CI", zorder=4)
    ax1.plot(x, m_st, "s--", color=EMERALD, linewidth=1.7, markersize=5.5, label="Standalone only", zorder=3)
    ax1.plot(x, m_o5, "^:", color=AMBER, linewidth=1.8, markersize=6, label="obs=5 only (n≥5)", zorder=3)
    ax1.plot(x, m_sq, "d-.", color=ROSE, linewidth=1.6, markersize=5.5, label="Sequel only (n≥5)", zorder=3)
    ax1.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.3, fontweight="bold")
    ax1.set_ylim(-0.48, 1.25)
    ax1.set_ylabel("Mean (z_east − z_west)")
    ax1.set_title("60-Year East−West Cultural Gap Reversal", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax1.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=7.9)
    ax1.text(0, m_all[0] + hi_all[0] + 0.05, f"{m_all[0]:+.2f}", ha="center", va="bottom", fontsize=7.6, color=CYAN, fontweight="bold")
    ax1.text(3, m_all[3] + hi_all[3] + 0.05, f"{m_all[3]:+.2f}", ha="center", va="bottom", fontsize=7.6, color=CYAN, fontweight="bold")
    ax1.text(6, m_all[6] - lo_all[6] - 0.06, f"{m_all[6]:+.2f}", ha="center", va="top", fontsize=7.6, color=CYAN, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: Top-5 genres dumbbell 1990s -> 2020s
    y = np.arange(len(gs))
    g_names = [g["genre"] for g in gs]
    v90 = [float(g["mean_1990s"]) for g in gs]
    v20 = [float(g["mean_2020s"]) for g in gs]
    ax2.axvline(0.0, color=MUTED, linestyle="--", linewidth=1.0, zorder=1)
    for i, (a, b) in enumerate(zip(v90, v20, strict=True)):
        ax2.plot([a, b], [i, i], color=AMBER, linewidth=3.2, alpha=0.85, zorder=2)
        ax2.scatter([a], [i], color=EMERALD, s=90, zorder=4, label="1990s" if i == 0 else None)
        ax2.scatter([b], [i], color=ROSE, s=90, zorder=4, label="2020s" if i == 0 else None)
        ax2.text(a + 0.04, i, f"{a:+.2f}", va="center", ha="left", fontsize=7.7, color=EMERALD, fontweight="bold")
        ax2.text(b - 0.04, i, f"{b:+.2f}", va="center", ha="right", fontsize=7.7, color=ROSE, fontweight="bold")
    ax2.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(g_names, fontsize=9.2, fontweight="bold")
    ax2.set_ylim(len(gs) - 0.4, -0.6)
    ax2.set_xlim(-0.55, 1.32)
    ax2.set_xlabel("Mean (z_east − z_west)")
    ax2.set_title("1990s → 2020s Shift by Core Genre", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax2.legend(loc="lower right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    sh_a = rep["shift_2020s_vs_1990s_all"]
    sh_s = rep["shift_2020s_vs_1990s_standalone"]
    sh_5 = rep["shift_2020s_vs_1990s_obs5"]
    fig.suptitle(
        "AnimeTop Honest CQI v1.72 — East−West Taste Flip (1960s–2020s)",
        fontsize=14,
        fontweight="bold",
        color=TXT,
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        f"Source: east_west_decade_shift.json | n={rep['total_titles_with_ew']} | "
        f"2020s−1990s: all={sh_a['diff']:+.3f} {sh_a['ci95']}, standalone={sh_s['diff']:+.3f}, obs=5={sh_5['diff']:+.3f}",
        ha="center",
        fontsize=8.1,
        color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 27 -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
