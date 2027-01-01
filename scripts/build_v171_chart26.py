"""
Generate Chart 26 (`docs/release_v140/26_v171_genre_adaptation_matrix.png`):
- Left panel: Mean Δ(Anime CQI − Source CQI) by anime genre (n >= 8) with 95% bootstrap CIs
- Right panel: Adaptation Δ by source category (manga, light_novel, web_novel, manhwa, manhua)

Reads exclusively from public/data/genre_adaptation_matrix.json.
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
OUT = ROOT / "docs" / "release_v140" / "26_v171_genre_adaptation_matrix.png"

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
    rep = json.loads((PUB / "genre_adaptation_matrix.json").read_text(encoding="utf-8"))
    genres = rep["by_genre"]
    cats = rep["by_source_category"]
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

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 6.9), gridspec_kw={"width_ratios": [1.45, 1.0]})
    fig.patch.set_facecolor(BG)

    # Left: genre forest plot
    g_names = [f"{r['genre']} (n={r['n']})" for r in genres]
    g_vals = np.array([float(r["mean_delta_cqi"]) for r in genres])
    g_lo = g_vals - np.array([float(r["delta_ci95"][0]) for r in genres])
    g_hi = np.array([float(r["delta_ci95"][1]) for r in genres]) - g_vals
    y = np.arange(len(genres))

    ax1.axvline(0.0, color=MUTED, linewidth=0.9, zorder=1)
    ax1.axvline(g_mean, color=AMBER, linestyle="--", linewidth=1.2, label=f"Global mean ({g_mean:+.3f})", zorder=2)
    for i in range(len(genres)):
        col = EMERALD if g_vals[i] >= g_mean else ROSE
        ax1.errorbar(g_vals[i], i, xerr=[[g_lo[i]], [g_hi[i]]], fmt="o", color=col, ecolor=col, elinewidth=1.8, capsize=4, markersize=7, zorder=4)
        ax1.text(g_vals[i] + g_hi[i] + 0.015, i, f"{g_vals[i]:+.3f}", va="center", ha="left", fontsize=7.5, color=TXT, fontweight="bold")
    ax1.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(g_names, fontsize=8.3)
    ax1.set_ylim(len(genres) - 0.35, -0.65)
    min_x = float((g_vals - g_lo).min())
    max_x = float((g_vals + g_hi).max())
    ax1.set_xlim(min_x - 0.06, max(0.18, max_x + 0.14))
    ax1.set_xlabel("Mean Δ(Anime CQI − Source CQI) ± 95% Bootstrap CI")
    ax1.set_title("Adaptation Δ by Anime Genre (n≥8 pairs)", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax1.legend(loc="lower right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right: source category bars with CI
    cat_labels_map = {
        "manga": "Manga",
        "light_novel": "Light Novel",
        "web_novel": "Web Novel",
        "manhwa": "Manhwa",
        "manhua": "Manhua",
    }
    c_names = [f"{cat_labels_map.get(r['reading_category'], r['reading_category'])}\n(n={r['n']})" for r in cats]
    c_vals = np.array([float(r["mean_delta_cqi"]) for r in cats])
    c_lo = c_vals - np.array([float(r["delta_ci95"][0]) for r in cats])
    c_hi = np.array([float(r["delta_ci95"][1]) for r in cats]) - c_vals
    x = np.arange(len(cats))

    ax2.axhline(0.0, color=MUTED, linewidth=0.9, zorder=1)
    ax2.axhline(g_mean, color=AMBER, linestyle="--", linewidth=1.2, zorder=2)
    bar_cols = [CYAN if r["n"] >= 10 else MUTED for r in cats]
    ax2.bar(x, c_vals, color=bar_cols, width=0.56, zorder=3, alpha=0.88)
    ax2.errorbar(x, c_vals, yerr=[c_lo, c_hi], fmt="none", ecolor=TXT, elinewidth=1.6, capsize=5, zorder=4)
    for i, m in enumerate(c_vals):
        y_txt = (m - c_lo[i] - 0.03) if m < 0 else (m + c_hi[i] + 0.03)
        va = "top" if m < 0 else "bottom"
        ax2.text(i, y_txt, f"{m:+.3f}\n({cats[i]['anime_beats_source_pct']}%↑)", ha="center", va=va, fontsize=7.5, color=TXT, fontweight="bold")
    ax2.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax2.set_xticks(x)
    ax2.set_xticklabels(c_names, fontsize=8.4, fontweight="bold")
    ymin_c = float(min((c_vals - c_lo).min(), -0.55))
    ymax_c = float(max((c_vals + c_hi).max(), 0.15))
    ax2.set_ylim(ymin_c - 0.16, ymax_c + 0.16)
    ax2.set_ylabel("Mean Δ(Anime CQI − Source CQI)")
    ax2.set_title("Adaptation Δ by Source Medium", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle(
        "AnimeTop Honest CQI v1.71 — Genre & Source-Medium Adaptation Matrix",
        fontsize=14,
        fontweight="bold",
        color=TXT,
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        f"Source: genre_adaptation_matrix.json | pairs={rep['total_unique_pairs']} | "
        f"2,000× seeded bootstrap 95% CIs | Global mean Δ={g_mean:+.4f}",
        ha="center",
        fontsize=8.2,
        color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 26 -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
