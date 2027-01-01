"""Build Chart 34: Bangumi Missingness Taxonomy, Reading Platform Composition & newest-vs-helpful Gradient (v1.79.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "34_v179_bangumi_taxonomy_reading_comp_and_rev_cause.png"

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
    bt = json.loads((PUB / "bangumi_missingness_taxonomy.json").read_text(encoding="utf-8"))
    rc = json.loads((PUB / "reading_platform_composition.json").read_text(encoding="utf-8"))
    rv = json.loads((PUB / "rev_adj_newest_vs_suggested.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(17.2, 6.0), gridspec_kw={"width_ratios": [1.15, 0.95, 1.05]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.3)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: Bangumi Missingness Taxonomy (496 missing)
    pretty = {
        "standalone_special_or_ova_gap": "Standalone OVA/Special",
        "western_only_archive_tail": "Western-only tail (obs=2)",
        "true_unmatched_series": "True unmatched series",
        "cached_other_filtered": "Cached (filtered)",
        "cached_below_vote_threshold": "Cached (<10 votes)",
        "likely_merged_sequel_or_special": "Likely merged split/OVA",
        "verified_merged_on_bangumi": "Verified merged (e.g. 11741)",
    }
    items = list(bt["by_reason"].items())
    by_y = np.arange(len(items))
    vals = [v for _, v in items]
    cols = [
        INDIGO if "merged" in k else (AMBER if "cached" in k else (ROSE if "true_unmatched" in k else CYAN))
        for k, _ in items
    ]
    ax1.barh(by_y, vals, color=cols, height=0.62, alpha=0.88, zorder=2)
    for i, v in enumerate(vals):
        ax1.text(v + 3, i, str(v), va="center", ha="left", color=TEXT, fontsize=8.0, fontweight="bold")
    ax1.set_yticks(by_y)
    ax1.set_yticklabels([pretty.get(k, k) for k, _ in items], fontsize=7.9, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlim(0, max(vals) * 1.18)
    ax1.set_xlabel("Anime Titles Missing Active Bangumi Score", color=TEXT, fontsize=8.9)
    ax1.set_title(f"496 Missing Bangumi ({bt['structural_share_pct']}% Structural/Filtered)", color=TEXT, fontsize=10.3, fontweight="bold", pad=10)
    ax1.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    # Panel 2: Anime vs Reading Platform Presence HC3 Coef (BGM / FM or SH / ADB or MDX)
    pc_an = json.loads((PUB / "platform_composition_audit.json").read_text(encoding="utf-8"))
    pe_a = pc_an["platform_presence_hc3"]
    pe_r = rc["platform_presence_hc3"]
    labels2 = ["Anime\nBGM", "Anime\nFilmarks", "Anime\nAniDB", "Reading\nBGM", "Reading\nShikimori", "Reading\nMangaDex"]
    vals2 = [
        pe_a["has_bangumi"]["coef"],
        pe_a["has_filmarks"]["coef"],
        pe_a["has_anidb"]["coef"],
        pe_r["has_bangumi"]["coef"],
        pe_r["has_shikimori"]["coef"],
        pe_r["has_mangadex"]["coef"],
    ]
    cols2 = [GREEN, CYAN, MUTED, ROSE, MUTED, INDIGO]
    x2 = np.arange(len(labels2))
    ax2.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax2.bar(x2, vals2, color=cols2, width=0.58, alpha=0.88, zorder=2)
    for i, v in enumerate(vals2):
        ax2.text(i, v + (0.014 if v >= 0 else -0.016), f"{v:+.3f}", ha="center", va="bottom" if v >= 0 else "top", color=TEXT, fontsize=7.6, fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(labels2, fontsize=7.6, fontweight="bold")
    ax2.set_ylim(-0.14, 0.47)
    ax2.set_ylabel("HC3 Coef on (CQI − Reference)", color=TEXT, fontsize=8.9)
    ax2.set_title("Anime vs Reading Platform Composition", color=TEXT, fontsize=10.3, fontweight="bold", pad=10)
    ax2.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 3: Monotonic newest - helpful Gradient & newest - MAL by Release Age
    bks = rv["buckets"]
    bx = np.arange(len(bks))
    nm = [b["mean_newest_minus_mal"] for b in bks]
    nh = [b["mean_newest_minus_helpful"] or 0.0 for b in bks]
    ax3.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax3.plot(bx, nh, marker="o", ms=7, lw=2.2, color=GREEN, label="newest − helpful", zorder=3)
    ax3.bar(bx, nm, width=0.42, color=ROSE, alpha=0.45, label="newest − MAL score", zorder=2)
    for i, (m, h) in enumerate(zip(nm, nh, strict=True)):
        ax3.text(i, h + (0.035 if h >= 0 else -0.045), f"{h:+.2f}", ha="center", va="bottom" if h >= 0 else "top", color=GREEN, fontsize=7.5, fontweight="bold")
        ax3.text(i, m - 0.035, f"{m:+.2f}", ha="center", va="top", color=ROSE, fontsize=7.1)
    ax3.set_xticks(bx)
    ax3.set_xticklabels([b["bucket"].split(" ")[0] for b in bks], fontsize=8.0, fontweight="bold")
    ax3.set_ylim(-0.62, 0.56)
    ax3.set_ylabel("Review Score Gap (stars, 1–10)", color=TEXT, fontsize=8.9)
    ax3.set_title(f"sort=newest vs helpful (worst: 3–5y {rv['worst_newest_gap_value']:+.2f})", color=TEXT, fontsize=10.1, fontweight="bold", pad=10)
    ax3.legend(loc="upper right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.5)
    ax3.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    fig.suptitle(
        "AnimeTop Honest CQI v1.79 — Bangumi Missingness Taxonomy, Reading Composition & newest-vs-helpful",
        color=TEXT,
        fontsize=13.2,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        f"Sources: bangumi_missingness_taxonomy.json (n={bt['missing_bangumi_total']}), reading_platform_composition.json (n={rc['n_titles']}, adj R² {rc['model_fit']['no_platform_adj_r2']:.3f}→{rc['model_fit']['with_platform_adj_r2']:.3f}), rev_adj_newest_vs_suggested.json (n={rv['matched_catalog_titles']})",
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
