"""Build Chart 36: Powered Disjoint newest-vs-suggested Gradient (n=869), Blockbuster Critiques & Final Bangumi Ceiling (v1.81.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "36_v181_newest_vs_suggested_powered_and_bangumi_ceiling.png"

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
    rv = json.loads((PUB / "rev_adj_newest_vs_suggested.json").read_text(encoding="utf-8"))
    imp = json.loads((PUB / "v181_audit_impact_report.json").read_text(encoding="utf-8"))
    ceil = json.loads((PUB / "bangumi_ceiling_v181.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(17.8, 6.2), gridspec_kw={"width_ratios": [1.22, 1.15, 0.95]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.2)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: Monotonic disjoint newest - suggested gradient with 95% bootstrap CIs
    bks = rv["buckets"]
    bx = np.arange(len(bks))
    nh = [b["mean_newest_minus_helpful"] for b in bks]
    nm = [b["mean_newest_minus_mal"] for b in bks]
    err_lo = [b["mean_newest_minus_helpful"] - (b["ci95_newest_minus_helpful"][0] if b.get("ci95_newest_minus_helpful") else b["mean_newest_minus_helpful"]) for b in bks]
    err_hi = [(b["ci95_newest_minus_helpful"][1] if b.get("ci95_newest_minus_helpful") else b["mean_newest_minus_helpful"]) - b["mean_newest_minus_helpful"] for b in bks]

    ax1.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax1.bar(bx, nm, width=0.44, color=ROSE, alpha=0.42, label="newest − MAL score", zorder=2)
    ax1.errorbar(bx, nh, yerr=[err_lo, err_hi], fmt="-o", ms=7, lw=2.3, capsize=4, color=GREEN, ecolor="#6ee7b7", label="newest − suggested (disjoint 95% CI)", zorder=3)
    for i, (m, h) in enumerate(zip(nm, nh, strict=True)):
        off_h = 0.05 if h >= 0 else -0.06
        va_h = "bottom" if h >= 0 else "top"
        ax1.text(i, h + off_h + (err_hi[i] if h >= 0 else -err_lo[i]), f"{h:+.2f}", ha="center", va=va_h, color=GREEN, fontsize=7.6, fontweight="bold")
        if h < -0.15:
            ax1.text(i, -0.08, f"{m:+.2f}", ha="center", va="top", color="#fecdd3", fontsize=7.0, fontweight="bold")
        elif abs(h - m) < 0.25:
            ax1.text(i, m - 0.06, f"{m:+.2f}", ha="center", va="top", color=ROSE, fontsize=7.1, fontweight="bold")
        else:
            ax1.text(i, m - 0.045, f"{m:+.2f}", ha="center", va="top", color=ROSE, fontsize=7.1, fontweight="bold")
    ax1.set_xticks(bx)
    ax1.set_xticklabels([f"{b['bucket'].split(' ')[0]}\n(h={b['n_paired_helpful']})" for b in bks], fontsize=7.6, fontweight="bold")
    ax1.set_ylim(-1.12, 1.40)
    ax1.set_ylabel("Score Difference (stars, 1–10)", color=TEXT, fontsize=8.9)
    total_h = sum(int(b["n_paired_helpful"]) for b in bks)
    ax1.set_title(f"Monotonic Disjoint Gradient (n={total_h} pairs)", color=TEXT, fontsize=10.2, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.3)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 2: Flagship 0-5y Blockbusters: MAL vs newest vs suggested
    exs = imp["flagship_examples"]
    ex_x = np.arange(len(exs))
    w = 0.25
    mal_v = [e["mal"] for e in exs]
    new_v = [e["newest"] for e in exs]
    sug_v = [e["suggested"] for e in exs]
    ax2.bar(ex_x - w, mal_v, width=w, color=CYAN, alpha=0.90, label="MAL Headline", zorder=2)
    ax2.bar(ex_x, new_v, width=w, color=AMBER, alpha=0.88, label="sort=newest", zorder=2)
    ax2.bar(ex_x + w, sug_v, width=w, color=ROSE, alpha=0.90, label="sort=suggested", zorder=2)
    for i, (mv, nv, sv) in enumerate(zip(mal_v, new_v, sug_v, strict=True)):
        ax2.text(i - w, mv + 0.14, f"{mv:.1f}", ha="center", va="bottom", color=CYAN, fontsize=6.9, fontweight="bold")
        ax2.text(i, nv + 0.14, f"{nv:.1f}", ha="center", va="bottom", color=AMBER, fontsize=6.9, fontweight="bold")
        ax2.text(i + w, sv + 0.14, f"{sv:.1f}", ha="center", va="bottom", color=ROSE, fontsize=6.9, fontweight="bold")
    ax2.set_xticks(ex_x)
    ax2.set_xticklabels([e["label"] for e in exs], fontsize=7.6, fontweight="bold")
    ax2.set_ylim(0, 10.7)
    ax2.set_ylabel("Mean Score (1–10)", color=TEXT, fontsize=8.9)
    ax2.set_title("Why 0–5y Reviews Sit Below MAL Headline", color=TEXT, fontsize=10.2, fontweight="bold", pad=10)
    ax2.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.4)
    ax2.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 3: Final Bangumi Coverage Ceiling (Anime & Reading)
    cats = ["Anime\nActive", "Anime\nStructural", "Anime\nTail/OVA", "Reading\nActive", "Reading\nManhwa/WN", "Reading\nOther"]
    c_vals = [
        ceil["anime_active_bangumi"],
        ceil["anime_structural_or_merged"],
        ceil["anime_remaining_unmatched_and_ova"],
        ceil["reading_active_bangumi"],
        ceil["reading_missing_by_category"].get("manhwa", 0) + ceil["reading_missing_by_category"].get("web_novel", 0),
        ceil["reading_missing_by_category"].get("manga", 0) + ceil["reading_missing_by_category"].get("light_novel", 0) + ceil["reading_missing_by_category"].get("manhua", 0),
    ]
    c_cols = [GREEN, INDIGO, MUTED, CYAN, AMBER, ROSE]
    cx = np.arange(len(cats))
    ax3.barh(cx, c_vals, color=c_cols, height=0.60, alpha=0.88, zorder=2)
    for i, v in enumerate(c_vals):
        ax3.text(v + max(c_vals) * 0.018, i, str(v), va="center", ha="left", color=TEXT, fontsize=8.0, fontweight="bold")
    ax3.set_yticks(cx)
    ax3.set_yticklabels(cats, fontsize=7.8, fontweight="bold")
    ax3.invert_yaxis()
    ax3.set_xlim(0, max(c_vals) * 1.18)
    ax3.set_xlabel("Title Count", color=TEXT, fontsize=8.9)
    ax3.set_title("Final Bangumi Coverage Ceiling (v1.81)", color=TEXT, fontsize=10.2, fontweight="bold", pad=10)
    ax3.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    fig.suptitle(
        "AnimeTop Honest CQI v1.81 — Disjoint newest-vs-suggested Reversal & Final Bangumi Ceiling",
        color=TEXT,
        fontsize=13.0,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        "Dedicated mal_reviews_suggested_cache.json.gz (0 sort collisions) · On 0–5y hits, sort=suggested runs −1.5★ to −1.6★ below MAL headline | v1.x frozen",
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
