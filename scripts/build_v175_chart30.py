"""Build Chart 30: Controlled 5D ABSA Drivers & rev_adj 2020s Trade-Off (v1.75.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "30_v175_controlled_audits_and_mnar.png"

BG = "#0b1120"
PANEL = "#111a2e"
GRID = "#22304d"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
GREEN = "#34d399"
ROSE = "#fb7185"
AMBER = "#fbbf24"
INDIGO = "#818cf8"


def main() -> None:
    ew = json.loads((PUB / "east_west_absa_controlled.json").read_text(encoding="utf-8"))
    rv = json.loads((PUB / "rev_adj_2020s_ablation.json").read_text(encoding="utf-8"))
    mnar = json.loads((PUB / "mnar_sensitivity_bounds.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.8, 6.0), gridspec_kw={"width_ratios": [1.08, 1.12]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=9.2)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Left panel: Controlled ABSA interaction (2020s vs pre-2000) with franchise-cluster 95% CIs
    axes_order = ["animation", "sound", "pacing", "plot", "characters"]
    lbl_map = {"plot": "Plot", "animation": "Animation", "sound": "Sound", "characters": "Characters", "pacing": "Pacing"}
    inter = ew["interaction_2020s_vs_pre2000"]
    y_pos = np.arange(len(axes_order))
    ax1.axvline(0, color="#64748b", lw=1.1, ls="--", zorder=1)
    for i, a in enumerate(axes_order):
        r = inter[a]
        val = r["diff_2020s_vs_pre2000"]
        lo, hi = r["ci95_cluster_boot"]
        p_perm = r["p_perm_freedman_lane"]
        col = AMBER if p_perm < 0.05 else MUTED
        ax1.errorbar(
            val,
            i,
            xerr=[[val - lo], [hi - val]],
            fmt="o",
            color=col,
            ecolor=col,
            elinewidth=2.4,
            capsize=5,
            ms=8,
            zorder=3,
        )
        # Offset label cleanly above the bar so it never collides with CI caps
        ax1.text(
            val,
            i + 0.24,
            f"Δβ={val:+.3f}  (p_perm={p_perm:.3f})",
            ha="center",
            va="bottom",
            color=TEXT,
            fontsize=8.3,
            fontweight="bold",
        )

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([lbl_map[a] for a in axes_order], fontsize=9.8, fontweight="bold")
    ax1.set_ylim(-1.12, len(axes_order) - 0.15)
    ax1.set_xlim(-0.34, 0.36)
    ax1.set_xlabel("Controlled Δβ (2020s − pre-2000) ± 95% Franchise-Cluster CI", color=TEXT, fontsize=9.6)
    ax1.set_title("5D ABSA Drivers After Controls (adj R²: 0.131 → 0.574)", color=TEXT, fontsize=11.3, fontweight="bold", pad=11)
    ax1.grid(axis="x", color=GRID, lw=0.6, alpha=0.8)
    ax1.text(
        0.02,
        0.04,
        "Amber: p_perm < 0.05 | Gray: NS after controls\nCharacters NS (p=0.085); Animation borderline (p=0.035)",
        transform=ax1.transAxes,
        color=MUTED,
        fontsize=7.9,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": BG, "edgecolor": GRID, "alpha": 0.92},
    )

    # Right panel: rev_adj 6-variant trade-off (Δρ overall vs Δρ 2020s, vs production on_full)
    vars_list = rv["variants"]
    v_labels = {
        "on_full": "ON (prod)",
        "off_none": "OFF",
        "half_global": "0.5× all",
        "half_2020s": "0.5× 2020s",
        "off_2020s": "OFF 2020s",
        "era_centered": "Era-ctr",
    }
    ax2.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax2.axvline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    # Quadrant annotation
    ax2.text(0.0002, 0.0108, "Strictly dominates\n(none qualify)", color=GREEN, fontsize=7.6, alpha=0.85, va="top", ha="left")
    offsets = {
        "on_full": (10, -10, "left"),
        "off_none": (-12, 16, "right"),
        "half_global": (10, -12, "left"),
        "half_2020s": (-10, 11, "right"),
        "off_2020s": (10, 8, "left"),
        "era_centered": (10, 6, "left"),
    }
    for v in vars_list:
        dx = v["delta_rho_all_vs_on"]
        dy = v["delta_rho_2020s_vs_on"]
        name = v["variant"]
        col = INDIGO if name == "on_full" else (CYAN if dy > 0 else ROSE)
        sz = 95 if name == "on_full" else 75 + min(120, v["top100_churn_vs_on"] * 6)
        ax2.scatter(dx, dy, s=sz, color=col, edgecolor=TEXT, lw=0.9, zorder=3, alpha=0.92)
        ox, oy, ha = offsets.get(name, (6, 6, "left"))
        ax2.annotate(
            f"{v_labels.get(name, name)}\n(churn {v['top100_churn_vs_on']})",
            (dx, dy),
            xytext=(ox, oy),
            textcoords="offset points",
            fontsize=8.0,
            color=TEXT,
            fontweight="bold" if name in ("on_full", "off_2020s", "half_2020s") else "normal",
            ha=ha,
            va="center",
        )

    ax2.set_xlim(-0.0046, 0.0014)
    ax2.set_ylim(-0.0038, 0.0115)
    ax2.set_xlabel("Δ Spearman ρ vs East — Overall (n=3,492)", color=TEXT, fontsize=9.6)
    ax2.set_ylabel("Δ Spearman ρ vs East — 2020s (n=691)", color=TEXT, fontsize=9.6)
    ax2.set_title("rev_adj Policy Trade-Off: 2020s Gain vs Global Loss", color=TEXT, fontsize=11.3, fontweight="bold", pad=11)
    ax2.grid(color=GRID, lw=0.6, alpha=0.75)

    b_lo = min(mnar["mnar_bounds"][0]["top100_overlap_pct"], mnar["mnar_bounds"][-1]["top100_overlap_pct"])
    b_hi = max(mnar["mnar_bounds"][0]["top100_overlap_pct"], mnar["mnar_bounds"][-1]["top100_overlap_pct"])
    fig.suptitle(
        "AnimeTop Honest CQI v1.75 — Controlled ABSA Audits & rev_adj 2020s Trade-Off",
        color=TEXT,
        fontsize=13.5,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        f"Sources: east_west_absa_controlled.json (n={ew['n']}), rev_adj_2020s_ablation.json (B={rv['bootstrap_iters']}), mnar_sensitivity_bounds.json (±0.50 SD Top-100 overlap: {b_lo:.0f}–{b_hi:.0f}%)",
        ha="center",
        color=MUTED,
        fontsize=8.2,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 30 -> {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
