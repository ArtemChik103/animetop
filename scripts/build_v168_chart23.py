"""
Generate Chart 23 (`docs/release_v140/23_v168_missing_platform_bias.png`):
- Left panel: Mean Honest CQI CI-95 width & Delta(CQI-MAL) by observed platform count (obs=2..5)
- Right panel: Impact of missing each platform (Delta(CQI-MAL) missing - observed, 2000x bootstrap 95% CI,
  comparing full catalog vs modern 2010+ cohort)

Reads exclusively from public/data/missing_platform_bias_report.json.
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
OUT = ROOT / "docs" / "release_v140" / "23_v168_missing_platform_bias.png"

BG = "#0b0f19"
PANEL = "#111827"
GRID = "#1e293b"
TXT = "#e2e8f0"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
EMERALD = "#34d399"
ROSE = "#fb7185"
AMBER = "#fbbf24"


def main() -> None:
    rep = json.loads((PUB / "missing_platform_bias_report.json").read_text(encoding="utf-8"))
    by_obs = rep["by_obs_count"]
    per_plat = rep["per_platform_missing_impact"]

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

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.5), gridspec_kw={"width_ratios": [1.0, 1.25]})
    fig.patch.set_facecolor(BG)

    # Left panel: CI-95 width and Delta(CQI-MAL) by obs count
    ks = ["2", "3", "4", "5"]
    x = np.arange(len(ks))
    w = 0.36
    ci_means = [float(by_obs[k]["ci95_width"]["mean"]) for k in ks]
    deltas = [float(by_obs[k]["delta_vs_mal"]["mean"]) for k in ks]
    ns = [int(by_obs[k]["n"]) for k in ks]

    b1 = ax1.bar(x - w / 2, ci_means, width=w, color=CYAN, label="Mean 95% CI width", zorder=3)
    b2 = ax1.bar(x + w / 2, deltas, width=w, color=EMERALD, label="Mean Δ(CQI − MAL)", zorder=3)
    ax1.axhline(0, color=MUTED, linewidth=0.9, zorder=2)
    ax1.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{k}/5\n(n={n:,})" for k, n in zip(ks, ns, strict=True)], fontsize=9.2, fontweight="bold")
    ax1.set_ylim(min(min(deltas) - 0.14, -0.05), max(max(ci_means), max(deltas)) * 1.26)
    ax1.set_ylabel("Rating Points")
    ax1.set_title("Uncertainty & Calibration Shift by Platform Coverage", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax1.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.6)
    for bar in b1:
        v = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 0.02, f"{v:.2f}", ha="center", va="bottom", fontsize=8.1, color=CYAN, fontweight="bold")
    for bar in b2:
        v = bar.get_height()
        va = "bottom" if v >= 0 else "top"
        off = 0.02 if v >= 0 else -0.02
        ax1.text(bar.get_x() + bar.get_width() / 2, v + off, f"{v:+.2f}", ha="center", va=va, fontsize=8.1, color=EMERALD, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right panel: Forest plot of Delta(CQI-MAL) [missing - observed] with 95% bootstrap CI
    plat_names = {"bangumi": "Bangumi", "filmarks": "Filmarks", "anidb": "AniDB"}
    labels = [plat_names.get(p["platform"], p["platform"].title()) for p in per_plat]
    y = np.arange(len(labels))
    all_d = [float(p["delta_diff_missing_minus_obs"]["diff"]) for p in per_plat]
    all_lo = [all_d[i] - float(p["delta_diff_missing_minus_obs"]["ci95"][0]) for i, p in enumerate(per_plat)]
    all_hi = [float(p["delta_diff_missing_minus_obs"]["ci95"][1]) - all_d[i] for i, p in enumerate(per_plat)]

    mod_d = [float(p["modern_2010p_delta_diff"]["diff"]) for p in per_plat]
    mod_lo = [mod_d[i] - float(p["modern_2010p_delta_diff"]["ci95"][0]) for i, p in enumerate(per_plat)]
    mod_hi = [float(p["modern_2010p_delta_diff"]["ci95"][1]) - mod_d[i] for i, p in enumerate(per_plat)]

    ax2.axvline(0, color=MUTED, linewidth=1.0, linestyle="--", zorder=2)
    ax2.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax2.errorbar(all_d, y - 0.14, xerr=[all_lo, all_hi], fmt="o", color=AMBER, ecolor=AMBER, elinewidth=2.2, capsize=4, markersize=7, label="All catalog (1960–2026)", zorder=4)
    ax2.errorbar(mod_d, y + 0.14, xerr=[mod_lo, mod_hi], fmt="s", color=ROSE, ecolor=ROSE, elinewidth=2.2, capsize=4, markersize=6.5, label="Modern (2010–2026)", zorder=4)

    for i, (ad, md) in enumerate(zip(all_d, mod_d, strict=True)):
        miss_n = int(per_plat[i]["missing_n"])
        ax2.text(ad + all_hi[i] + 0.014, i - 0.14, f"{ad:+.3f} (miss={miss_n:,})", ha="left", va="center", fontsize=7.6, color=AMBER, fontweight="bold")
        ax2.text(md + mod_hi[i] + 0.014, i + 0.14, f"{md:+.3f}", ha="left", va="center", fontsize=7.6, color=ROSE, fontweight="bold")

    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=9.8, fontweight="bold")
    ax2.set_ylim(len(labels) - 0.45, -0.58)
    all_min = min(all_d[i] - all_lo[i] for i in range(len(per_plat)))
    all_max = max(all_d[i] + all_hi[i] for i in range(len(per_plat)))
    mod_min = min(mod_d[i] - mod_lo[i] for i in range(len(per_plat)))
    mod_max = max(mod_d[i] + mod_hi[i] for i in range(len(per_plat)))
    lo_x = min(all_min, mod_min) - 0.08
    hi_x = max(all_max, mod_max) + 0.16
    ax2.set_xlim(lo_x, hi_x)
    ax2.set_xlabel("Mean Δ(CQI − MAL): Missing − Observed (95% Bootstrap CI)")
    ax2.set_title("Missing-Platform Shift (2,000× Seeded Bootstrap)", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax2.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle(
        "AnimeTop Honest CQI v1.68 — Missing-Platform Observation Bias Audit",
        fontsize=14,
        fontweight="bold",
        color=TXT,
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        f"Source: missing_platform_bias_report.json (n={int(rep['total_titles']):,}, seed=42, B=2,000) | "
        f"CI width ratio obs2/obs5 = {rep['obs2_vs_obs5_ci_width_ratio']}x | Zero synthetic imputation",
        ha="center",
        fontsize=8.2,
        color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 23 -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
