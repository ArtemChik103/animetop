"""
Generate Chart 24 (`docs/release_v140/24_v169_rev_sensitivity_and_classic_gaps.png`):
- Left panel: Top-100 churn (%) & mean |rev_adj| when disabling review retention (rev_adj ON vs OFF) by era
- Right panel: Pre-2000 high-CQI classics missing Filmarks / AniDB / Bangumi (Top-10 gap shortlist)

Reads exclusively from public/data/rev_sensitivity_and_classic_gaps.json.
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
OUT = ROOT / "docs" / "release_v140" / "24_v169_rev_sensitivity_and_classic_gaps.png"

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
    rep = json.loads((PUB / "rev_sensitivity_and_classic_gaps.json").read_text(encoding="utf-8"))
    by_era = rep["by_era"]
    gaps = rep["classic_pre2000_missing_top50"][:10]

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

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.6), gridspec_kw={"width_ratios": [1.0, 1.3]})
    fig.patch.set_facecolor(BG)

    # Left panel: rev_adj sensitivity by era
    era_keys = ["pre_2001", "2001_2009", "2010_2019", "2020_2026"]
    era_labels = ["<2001", "2001–09", "2010–19", "2020–26"]
    churn = [float(by_era[k]["top_k_churn_pct"]) for k in era_keys]
    active = [float(by_era[k]["active_rev_adj_pct"]) for k in era_keys]
    x = np.arange(len(era_keys))
    w = 0.36

    b1 = ax1.bar(x - w / 2, churn, width=w, color=AMBER, label="Top-100 churn (%)", zorder=3)
    b2 = ax1.bar(x + w / 2, active, width=w, color=CYAN, label="Active |rev_adj|≥0.01 (%)", zorder=3)
    ax1.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{lbl}\n(n={by_era[k]['n']})" for lbl, k in zip(era_labels, era_keys, strict=True)], fontsize=9.0, fontweight="bold")
    ax1.set_ylim(0, max(max(churn), max(active)) * 1.24)
    ax1.set_ylabel("Share of Era (%)")
    ax1.set_title("Review-Retention Sensitivity (rev_adj ON vs OFF)", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    ax1.legend(loc="upper left", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.4)
    for bar in b1:
        v = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 1.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.9, color=AMBER, fontweight="bold")
    for bar in b2:
        v = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 1.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.9, color=CYAN, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right panel: Top-10 pre-2000 classics missing Filmarks/AniDB/Bangumi
    names = []
    cqis = []
    colors = []
    miss_tags = []
    code_map = {"bangumi": "BGM", "filmarks": "FIL", "anidb": "ANI"}
    for g in gaps:
        nm = str(g["en"])
        if len(nm) > 30:
            nm = nm[:27] + "..."
        names.append(f"{nm} ({g['year']})")
        cqis.append(float(g["cqi_rank"]))
        mp = g["missing_platforms"]
        miss_tags.append("/".join(code_map.get(p, p[:3].upper()) for p in mp))
        colors.append(ROSE if len(mp) >= 2 else EMERALD)

    y = np.arange(len(names))
    ax2.barh(y, cqis, color=colors, height=0.62, zorder=3)
    ax2.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(names, fontsize=8.3)
    ax2.set_ylim(len(names) - 0.35, -0.65)
    min_c = min(cqis)
    max_c = max(cqis)
    ax2.set_xlim(max(6.0, min_c - 0.38), max_c + 0.34)
    ax2.set_xlabel("Honest CQI (miss tags: BGM / FIL / ANI)")
    ax2.set_title("Top-10 Pre-2000 Classics Missing East Platforms", fontsize=11.6, fontweight="bold", pad=12, color=TXT)
    for i, (c, tag) in enumerate(zip(cqis, miss_tags, strict=True)):
        ax2.text(c + 0.03, i, f"{c:.2f}  [-{tag}]", va="center", ha="left", fontsize=7.6, color=TXT, fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle(
        "AnimeTop Honest CQI v1.69 — Review-Adjustment Sensitivity & Classic Gap Shortlist",
        fontsize=14,
        fontweight="bold",
        color=TXT,
        y=0.98,
    )
    ov = rep["overall"]
    fig.text(
        0.5,
        0.015,
        f"Source: rev_sensitivity_and_classic_gaps.json | Global ρ(ON, OFF)={ov['spearman_rho']}, "
        f"Top-100 churn={ov['top_k_churn_count']}/100 | Pre-2000 classics w/ gaps: {rep['classic_pre2000_missing_count']}",
        ha="center",
        fontsize=8.2,
        color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 24 -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
