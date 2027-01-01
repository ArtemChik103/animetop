"""
Generate Chart 25 (`docs/release_v140/25_v170_studio_source_selection.png`):
- Left panel: Mean Reading -> Anime delta across source_cqi quartiles (Q1..Q4) with 95% bootstrap CIs
- Right panel: Studios (n >= 4 unique franchises) ranked by selection-adjusted adaptation lift

Reads exclusively from public/data/studio_source_selection_bias.json.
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
OUT = ROOT / "docs" / "release_v140" / "25_v170_studio_source_selection.png"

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
    rep = json.loads((PUB / "studio_source_selection_bias.json").read_text(encoding="utf-8"))
    qs = rep["source_quartiles"]
    studios = rep["studios"]
    ols = rep["ols_delta_on_source"]
    g_mean = float(rep["global_mean_delta_cqi"])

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

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.8), gridspec_kw={"width_ratios": [1.0, 1.32]})
    fig.patch.set_facecolor(BG)

    # Left panel: source_cqi quartiles vs mean delta_cqi (with 95% bootstrap CI)
    q_labels = [f"{q['quartile']}\nsrc≈{q['mean_source_cqi']:.2f}\n(n={q['n']})" for q in qs]
    q_means = np.array([float(q["mean_delta_cqi"]) for q in qs])
    err_lo = q_means - np.array([float(q["delta_ci95"][0]) for q in qs])
    err_hi = np.array([float(q["delta_ci95"][1]) for q in qs]) - q_means
    x = np.arange(len(qs))

    ax1.axhline(g_mean, color=AMBER, linestyle="--", linewidth=1.3, label=f"Global mean ({g_mean:+.3f})", zorder=2)
    ax1.errorbar(x, q_means, yerr=[err_lo, err_hi], fmt="o-", color=CYAN, ecolor=CYAN, elinewidth=2.0, capsize=6, markersize=8.5, linewidth=2.0, zorder=4, label="Quartile mean ± 95% CI")
    ax1.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(q_labels, fontsize=8.4, fontweight="bold")
    ax1.set_ylim(-0.44, -0.05)
    ax1.set_ylabel("Mean Δ(Anime CQI − Source CQI)")
    ax1.set_title("Source-Strength Quartiles vs Adaptation Δ", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax1.legend(loc="lower right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.2)
    for i, m in enumerate(q_means):
        ax1.text(i, m + err_hi[i] + 0.014, f"{m:+.3f}", ha="center", va="bottom", fontsize=8.2, color=TXT, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right panel: Top-7 and Bottom-4 studios by selection-adjusted lift
    shown = studios[:7] + studios[-4:]
    names = [f"{s['studio']} (n={s['n_franchises']})" for s in shown]
    lifts = [float(s["selection_adjusted_lift"]) for s in shown]
    sels = [float(s["selection_bias"]) for s in shown]
    colors = [EMERALD if v >= 0 else ROSE for v in lifts]
    y = np.arange(len(shown))

    ax2.axvline(0.0, color=MUTED, linewidth=1.0, zorder=2)
    ax2.barh(y, lifts, color=colors, height=0.62, zorder=3)
    ax2.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(names, fontsize=8.2)
    ax2.set_ylim(len(shown) - 0.35, -0.65)
    ax2.set_xlim(-0.44, 0.43)
    ax2.set_xlabel("Selection-Adjusted Lift (OLS Residual vs Global Δ)")
    ax2.set_title("Studio Execution Lift vs Source Selection (n≥4 IP)", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    for i, (lv, sv) in enumerate(zip(lifts, sels, strict=True)):
        if lv >= 0:
            ax2.text(lv + 0.012, i, f"{lv:+.3f} (sel {sv:+.2f})", va="center", ha="left", fontsize=7.4, color=TXT, fontweight="bold")
        else:
            ax2.text(lv - 0.012, i, f"{lv:+.3f} (sel {sv:+.2f})", va="center", ha="right", fontsize=7.4, color=TXT, fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle(
        "AnimeTop Honest CQI v1.70 — Studio Source-Selection Bias vs Execution Lift",
        fontsize=14,
        fontweight="bold",
        color=TXT,
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        f"Source: studio_source_selection_bias.json | dedup_n={rep['franchise_dedup_pairs']} IP pairs | "
        f"OLS slope={ols['slope']} (R²={ols['r2']}, ρ(src,Δ)={ols['spearman_source_vs_delta']}, ρ(src,anime)={ols['spearman_source_vs_anime']})",
        ha="center",
        fontsize=8.1,
        color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 25 -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
