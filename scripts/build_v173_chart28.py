"""Build Chart 28: East-West ABSA 5D drivers by era (v1.73.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
IN_PATH = ROOT / "public" / "data" / "east_west_absa_drivers.json"
OUT_PATH = ROOT / "docs" / "release_v140" / "28_v173_east_west_absa_drivers.png"

BG = "#0b1120"
PANEL = "#111a2e"
GRID = "#22304d"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
POS = "#34d399"
NEG = "#fb7185"
COLORS = {
    "plot": "#38bdf8",
    "animation": "#fb7185",
    "sound": "#a78bfa",
    "characters": "#34d399",
    "pacing": "#fbbf24",
}
LABELS = {
    "plot": "Plot",
    "animation": "Animation",
    "sound": "Sound",
    "characters": "Characters",
    "pacing": "Pacing",
}


def main() -> None:
    d = json.loads(IN_PATH.read_text(encoding="utf-8"))
    eras = d["by_era"]
    x_labels = [f"{e['era']}\n(n={e['n']})" for e in eras]
    xs = np.arange(len(eras))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.8), gridspec_kw={"width_ratios": [1.28, 1.0]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=9.5)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Left panel: standardized Ridge beta by era
    ax1.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    for ax_name in ("plot", "animation", "sound", "characters", "pacing"):
        ys = [e["axes"][ax_name]["beta"] for e in eras]
        ax1.plot(
            xs,
            ys,
            marker="o",
            lw=2.2,
            ms=6.5,
            color=COLORS[ax_name],
            label=LABELS[ax_name],
            zorder=3,
        )
        # Annotate 2020s end cleanly if large magnitude
        if abs(ys[-1]) >= 0.08 or ax_name in ("animation", "pacing"):
            off = -11 if ax_name == "animation" else (9 if ax_name in ("pacing", "plot") else 0)
            if off != 0:
                ax1.annotate(
                    f"{ys[-1]:+.2f}",
                    (xs[-1], ys[-1]),
                    xytext=(6, off * 0.4),
                    textcoords="offset points",
                    va="center",
                    fontsize=8.2,
                    fontweight="bold",
                    color=COLORS[ax_name],
                )
    ax1.set_xticks(xs)
    ax1.set_xticklabels(x_labels, fontsize=8.8)
    ax1.set_xlim(-0.25, len(eras) - 0.45)
    ax1.set_ylim(-0.44, 0.30)
    ax1.set_ylabel("Standardized Ridge β on (z_east − z_west)", color=TEXT, fontsize=10)
    ax1.set_title("Blind 5D ABSA Drivers Across Eras", color=TEXT, fontsize=11.5, fontweight="bold", pad=11)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.8)
    ax1.legend(loc="upper left", bbox_to_anchor=(0.01, 0.92), fontsize=8.0, frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TEXT, ncol=5, columnspacing=0.9, handlelength=1.4)
    ax1.text(0.02, 0.955, "Positive = East premium  |  Negative = West premium", transform=ax1.transAxes, color=MUTED, fontsize=8.0)

    # Right panel: 2020s - pre-2000 shift forest plot with 95% bootstrap CIs
    order = ["plot", "animation", "sound", "characters", "pacing"]
    shifts = d["shift_2020s_vs_pre2000"]
    order.sort(key=lambda k: shifts[k]["diff"])
    y_pos = np.arange(len(order))
    ax2.axvline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    for idx, k in enumerate(order):
        row = shifts[k]
        col = NEG if row["diff"] < 0 else POS
        lo, hi = row["ci95"]
        ax2.plot([lo, hi], [idx, idx], color=col, lw=3.0, alpha=0.85, zorder=2)
        ax2.scatter([row["diff"]], [idx], color=col, s=75, zorder=3, edgecolors=BG, linewidths=0.8)
        sig = "*" if row["significant_95"] else ""
        ha = "left" if row["diff"] >= 0 else "right"
        x_txt = hi + 0.02 if row["diff"] >= 0 else lo - 0.02
        ax2.text(x_txt, idx, f"{row['diff']:+.3f}{sig}", va="center", ha=ha, color=TEXT, fontsize=8.8, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([LABELS[k] for k in order], fontsize=9.8, fontweight="bold")
    all_vals = [v for k in order for v in shifts[k]["ci95"]]
    pad = 0.14
    ax2.set_xlim(min(all_vals) - pad, max(all_vals) + pad)
    ax2.set_xlabel("Δβ (2020s − pre-2000) ± 95% Bootstrap CI", color=TEXT, fontsize=10)
    ax2.set_title("Shift in Aspect Weight (2020s vs pre-2000)", color=TEXT, fontsize=11.5, fontweight="bold", pad=11)
    ax2.grid(axis="x", color=GRID, lw=0.6, alpha=0.8)

    fig.suptitle(
        "AnimeTop Honest CQI v1.73 — Why East−West Taste Flipped (Blind 2-Model ABSA)",
        color=TEXT,
        fontsize=13.5,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.015,
        f"Source: east_west_absa_drivers.json | n={d['total_2m_ew_titles']} 2M-ABSA titles | Ridge λ=1.0, 2,000× bootstrap CI | * p<0.05 (CI excludes 0)",
        ha="center",
        color=MUTED,
        fontsize=8.3,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 28 -> {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
