"""Build Chart 37: Apples-to-Apples Live Review-Sort Mechanics (n=115), Reading Cross-Corpus Contrast & ABSA Ceiling (v1.82.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "37_v182_review_mechanics_and_reading_ceiling.png"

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
    mech = json.loads((PUB / "review_sort_mechanics_v182.json").read_text(encoding="utf-8"))
    mixed = json.loads((PUB / "rev_adj_newest_vs_suggested.json").read_text(encoding="utf-8"))
    ceil = json.loads((PUB / "reading_absa_ceiling_v182.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18.2, 6.4), gridspec_kw={"width_ratios": [1.28, 1.15, 0.92]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.1)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: Live HTML Apples-to-Apples vs Mixed Legacy Jikan (newest - suggested)
    bks = mech["anime_live_buckets"]
    mix_bks = mixed["buckets"]
    bx = np.arange(len(bks))
    live_ns = [b["newest_minus_suggested"] for b in bks]
    mix_ns = [b["mean_newest_minus_helpful"] for b in mix_bks]
    live_lo = [b["newest_minus_suggested"] - b["ci95_newest_minus_suggested"][0] for b in bks]
    live_hi = [b["ci95_newest_minus_suggested"][1] - b["newest_minus_suggested"] for b in bks]

    ax1.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax1.errorbar(
        bx - 0.10,
        live_ns,
        yerr=[live_lo, live_hi],
        fmt="-o",
        ms=7,
        lw=2.3,
        capsize=4,
        color=CYAN,
        ecolor="#7dd3fc",
        label=f"Live HTML only (n={mech['total_live_paired_anime']} pairs)",
        zorder=3,
    )
    ax1.plot(
        bx + 0.10,
        mix_ns,
        "--s",
        ms=5.8,
        lw=1.9,
        color=AMBER,
        alpha=0.92,
        label="Mixed live + legacy Jikan (v1.81)",
        zorder=2,
    )
    for i, (lv, mv) in enumerate(zip(live_ns, mix_ns, strict=True)):
        ax1.text(i - 0.10, lv + live_hi[i] + 0.045, f"{lv:+.2f}", ha="center", va="bottom", color=CYAN, fontsize=7.5, fontweight="bold")
        y_off = -0.09 if mv < 0.15 else -0.08
        if i <= 1:
            ax1.text(i + 0.16, mv - 0.20, f"{mv:+.2f}", ha="center", va="top", color=AMBER, fontsize=7.0, fontweight="bold")
        else:
            ax1.text(i + 0.10, mv + y_off, f"{mv:+.2f}", ha="center", va="top", color=AMBER, fontsize=7.1, fontweight="bold")
    ax1.set_xticks(bx)
    ax1.set_xticklabels([f"{b['bucket'].split(' ')[0]}\n(n={b['n_live_paired']})" for b in bks], fontsize=7.6, fontweight="bold")
    ax1.set_ylim(-0.72, 1.48)
    ax1.set_ylabel("newest − suggested (stars, 1–10)", color=TEXT, fontsize=8.8)
    ax1.set_title("Live HTML Exposes Scraper-Era Confound", color=TEXT, fontsize=10.1, fontweight="bold", pad=10)
    ax1.legend(loc="lower left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.3)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 2: Why sort=suggested drops everywhere — ≤4★ Share doubles across ALL 5 eras!
    w = 0.34
    n_low4 = [b["newest_low4_pct"] for b in bks]
    s_low4 = [b["suggested_low4_pct"] for b in bks]
    ax2.bar(bx - w / 2, n_low4, width=w, color=GREEN, alpha=0.88, label="sort=newest (% ≤4★)", zorder=2)
    ax2.bar(bx + w / 2, s_low4, width=w, color=ROSE, alpha=0.88, label="sort=suggested (% ≤4★)", zorder=2)
    for i, (nl, sl) in enumerate(zip(n_low4, s_low4, strict=True)):
        ax2.text(i - w / 2, nl + 0.6, f"{nl:.1f}%", ha="center", va="bottom", color=GREEN, fontsize=6.9, fontweight="bold")
        ax2.text(i + w / 2, sl + 0.6, f"{sl:.1f}%", ha="center", va="bottom", color=ROSE, fontsize=6.9, fontweight="bold")
    ax2.set_xticks(bx)
    ax2.set_xticklabels([b["bucket"].split(" ")[0] for b in bks], fontsize=7.6, fontweight="bold")
    ax2.set_ylim(0, 40.5)
    ax2.set_ylabel("Reviews Rated ≤4★ (%)", color=TEXT, fontsize=8.8)
    ax2.set_title("sort=suggested Nearly Doubles ≤4★ Reviews", color=TEXT, fontsize=10.1, fontweight="bold", pad=10)
    ax2.legend(loc="upper center", ncol=2, facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.2)
    ax2.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)
    # Inset note for Reading cross-corpus flat shift
    rd_txt = "Reading cross-corpus (n=138): 6–10y −0.30★ | 11–15y −0.28★ | 16+y −0.28★"
    ax2.text(0.5, 0.79, rd_txt, transform=ax2.transAxes, ha="center", va="center", color="#cbd5e1", fontsize=6.7, bbox={"boxstyle": "round,pad=0.3", "facecolor": BG, "edgecolor": GRID, "alpha": 0.92})

    # Panel 3: Reading ABSA Honest Local Ceiling (877 / 1,024)
    cats = ["Scored\n(2M/1M)", "No ABSA:\nmanhua", "No ABSA:\nmanhwa", "No ABSA:\nweb_novel", "No ABSA:\nLN + manga"]
    no_cat = ceil["no_absa_by_category"]
    vals = [
        ceil["reading_with_absa"],
        no_cat.get("manhua", 0),
        no_cat.get("manhwa", 0),
        no_cat.get("web_novel", 0),
        no_cat.get("light_novel", 0) + no_cat.get("manga", 0),
    ]
    cols = [GREEN, ROSE, AMBER, INDIGO, MUTED]
    cx = np.arange(len(cats))
    ax3.barh(cx, vals, color=cols, height=0.58, alpha=0.88, zorder=2)
    for i, v in enumerate(vals):
        ax3.text(v + max(vals) * 0.02, i, str(v), va="center", ha="left", color=TEXT, fontsize=8.0, fontweight="bold")
    ax3.set_yticks(cx)
    ax3.set_yticklabels(cats, fontsize=7.8, fontweight="bold")
    ax3.invert_yaxis()
    ax3.set_xlim(0, max(vals) * 1.18)
    ax3.set_xlabel("Reading Edition Titles", color=TEXT, fontsize=8.8)
    ax3.set_title(f"Reading ABSA Ceiling ({ceil['reading_with_absa']}/{ceil['reading_total']} = {ceil['reading_coverage_pct']}%)", color=TEXT, fontsize=9.8, fontweight="bold", pad=10)
    ax3.text(0.5, 0.14, f"0/{ceil['reading_no_absa_total']} no_absa have ≥2 BGM\n({ceil['no_absa_bgm_comments_eq1']} have 1 short comment)", transform=ax3.transAxes, ha="center", va="center", color="#cbd5e1", fontsize=6.9, bbox={"boxstyle": "round,pad=0.32", "facecolor": BG, "edgecolor": GRID, "alpha": 0.9})
    ax3.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    fig.suptitle(
        "AnimeTop Honest CQI v1.82 — Live Review-Sort Mechanics & Reading ABSA Ceiling",
        color=TEXT,
        fontsize=13.0,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        "Strict disjoint usernames, zero Jikan mixing in live curve (n=115) · v2.0 RFC v1.1 gates rev_adj itself for age < 6 | v1.x frozen",
        ha="center",
        color=MUTED,
        fontsize=7.9,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
