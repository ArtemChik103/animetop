"""Build Chart 31: Controlled Sequel Decay, Remake Audit & rev_adj Age Curve (v1.76.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "31_v176_sequel_remake_and_rev_age.png"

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
    sq = json.loads((PUB / "franchise_sequel_controlled.json").read_text(encoding="utf-8"))
    rm = json.loads((PUB / "remake_comparison_audit.json").read_text(encoding="utf-8"))
    ag = json.loads((PUB / "rev_adj_age_curve.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(17.2, 6.2), gridspec_kw={"width_ratios": [1.0, 1.15, 1.05]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.6)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: Controlled Sequel Decay (n=563, 216 franchises)
    keys = [("d_mal", "Δ MAL", GREEN), ("d_cqi_no_rev", "Δ CQI\n(no rev)", CYAN), ("d_cqi_ex_funnel", "Δ CQI\n(ex-funnel)", AMBER), ("d_cqi", "Δ CQI\n(full)", ROSE)]
    xs = np.arange(len(keys))
    ax1.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    for i, (k, _, col) in enumerate(keys):
        t = sq["targets"][k]
        v = t["adj_mean_centered"]
        lo, hi = t["adj_cluster_ci95"]
        ax1.errorbar(i, v, yerr=[[v - lo], [hi - v]], fmt="o", color=col, ecolor=col, elinewidth=2.6, capsize=5, ms=8.5, zorder=3)
        offset_y = 0.025 if v >= 0 else -0.028
        va = "bottom" if v >= 0 else "top"
        ax1.text(i, (hi if v >= 0 else lo) + offset_y, f"{v:+.3f}", ha="center", va=va, color=TEXT, fontsize=8.5, fontweight="bold")
    ax1.set_xticks(xs)
    ax1.set_xticklabels([lbl for _, lbl, _ in keys], fontsize=8.5, fontweight="bold")
    ax1.set_ylim(-0.34, 0.22)
    ax1.set_ylabel("Adjusted Paired Δ (Sequel − Own S1)", color=TEXT, fontsize=9.3)
    ax1.set_title(f"Controlled Sequel Decay (n={sq['n_pairs']})", color=TEXT, fontsize=10.8, fontweight="bold", pad=10)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 2: Remake - Original (16 pairs, top 12 shown cleanly sorted by d_cqi)
    pairs = rm["pairs"]
    y_p = np.arange(len(pairs))
    dcqi = [p["d_cqi"] for p in pairs]
    cols = [GREEN if v >= 0 else ROSE for v in dcqi]
    ax2.axvline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax2.barh(y_p, dcqi, color=cols, height=0.64, alpha=0.88, zorder=2)
    short_names = [
        p["franchise"]
        .replace("Legend of the Galactic Heroes", "LoGH")
        .replace("Evangelion (TV vs 1.0)", "Eva vs 1.0")
        .replace("Berserk (97 vs Memorial)", "Berserk 97/22")
        .replace("Fullmetal Alchemist", "FMA")
        .replace("Dragon Quest: Dai", "DQ: Dai")
        .replace("Hunter x Hunter", "HxH")
        for p in pairs
    ]
    ax2.set_yticks(y_p)
    ax2.set_yticklabels(short_names, fontsize=7.9, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(-1.45, 1.55)
    for i, p in enumerate(pairs):
        v = p["d_cqi"]
        ha = "left" if v >= 0 else "right"
        ax2.text(v + (0.04 if v >= 0 else -0.04), i, f"{v:+.2f}", va="center", ha=ha, color=TEXT, fontsize=7.4, fontweight="bold")
    ax2.set_xlabel("Δ CQI (Remake − Original)", color=TEXT, fontsize=9.3)
    s_rm = rm["summary"]
    ax2.set_title(f"16 Iconic Remakes (win: CQI {s_rm['remake_win_rate_cqi_pct']:.0f}% vs MAL {s_rm['remake_win_rate_mal_pct']:.0f}%)", color=TEXT, fontsize=10.6, fontweight="bold", pad=10)
    ax2.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    # Panel 3: rev_adj Age Curve
    bks = ag["buckets"]
    bx = np.arange(len(bks))
    by = [b["delta_rho_on_minus_off"] for b in bks]
    blo = [b["delta_rho_on_minus_off"] - b["ci95_delta_rho"][0] for b in bks]
    bhi = [b["ci95_delta_rho"][1] - b["delta_rho_on_minus_off"] for b in bks]
    ax3.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    for i, b in enumerate(bks):
        col = ROSE if b["hurts_sig"] else (GREEN if by[i] > 0 else INDIGO)
        ax3.errorbar(i, by[i], yerr=[[blo[i]], [bhi[i]]], fmt="o", color=col, ecolor=col, elinewidth=2.4, capsize=4, ms=7.5, zorder=3)
    ax3.plot(bx, by, color=CYAN, lw=1.5, alpha=0.7, zorder=2)
    ax3.annotate(
        "3–5y (2022–24)\n−0.0176*",
        xy=(1, by[1]),
        xytext=(1.65, -0.0285),
        color=ROSE,
        fontsize=8.0,
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": ROSE, "lw": 1.1},
    )
    lbls = [b["bucket"].split(" ")[0] for b in bks]
    ax3.set_xticks(bx)
    ax3.set_xticklabels(lbls, fontsize=8.3, fontweight="bold")
    ax3.set_ylim(-0.039, 0.018)
    ax3.set_ylabel("Δ Spearman ρ vs East (MAL+rev − MAL)", color=TEXT, fontsize=9.1)
    ax3.set_title("rev_adj Age Curve (Crossover: 6–10y)", color=TEXT, fontsize=10.8, fontweight="bold", pad=10)
    ax3.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    fig.suptitle(
        "AnimeTop Honest CQI v1.76 — Controlled Sequel Decay, Remakes & rev_adj Age Curve",
        color=TEXT,
        fontsize=13.8,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        f"Sources: franchise_sequel_controlled.json (n={sq['n_pairs']}, {sq['unique_franchises']} IPs), remake_comparison_audit.json (n={rm['n_pairs']}, mean ΔCQI={s_rm['mean_d_cqi']:+.3f} / ΔMAL={s_rm['mean_d_mal']:+.3f}), rev_adj_age_curve.json (B={ag['bootstrap_iters']})",
        ha="center",
        color=MUTED,
        fontsize=8.1,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 31 -> {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
