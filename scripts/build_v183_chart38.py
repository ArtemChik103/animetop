"""Build Chart 38: rev_adj Source-Provenance Matrix by Era, Triple-Source Shift & Reading Live Check (v1.83.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "38_v183_rev_provenance_and_reading_apples.png"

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
SLATE = "#475569"


def main() -> None:
    prov = json.loads((PUB / "rev_adj_provenance_audit.json").read_text(encoding="utf-8"))
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18.4, 6.4), gridspec_kw={"width_ratios": [1.22, 1.05, 1.08]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.1)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: Stacked % bar of review-source provenance by era
    mat = prov["era_provenance_matrix"]
    x = np.arange(len(mat))
    supp_p = np.array([r["supp_only_pct"] for r in mat])
    both_p = np.array([r["both_new_supp_pct"] for r in mat])
    new_p = np.array([r["newest_only_pct"] for r in mat])
    none_p = np.array([r["none_pct"] for r in mat])

    ax1.bar(x, supp_p, color=GREEN, alpha=0.88, label="Legacy Jikan only (supp_only)")
    ax1.bar(x, both_p, bottom=supp_p, color=CYAN, alpha=0.88, label="Mixed (Jikan + live newest)")
    ax1.bar(x, new_p, bottom=supp_p + both_p, color=AMBER, alpha=0.92, label="Live newest only")
    ax1.bar(x, none_p, bottom=supp_p + both_p + new_p, color=SLATE, alpha=0.82, label="No cached supplement")
    for i in range(len(mat)):
        if supp_p[i] >= 10:
            ax1.text(i, supp_p[i] / 2, f"{supp_p[i]:.0f}%", ha="center", va="center", color="#052e16", fontsize=8, fontweight="bold")
        if both_p[i] >= 10:
            ax1.text(i, supp_p[i] + both_p[i] / 2, f"{both_p[i]:.0f}%", ha="center", va="center", color="#082f49", fontsize=7.6, fontweight="bold")
        if none_p[i] >= 12:
            ax1.text(i, supp_p[i] + both_p[i] + new_p[i] + none_p[i] / 2, f"{none_p[i]:.0f}%", ha="center", va="center", color=TEXT, fontsize=8, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{r['era']}\n(n={r['total']})" for r in mat], fontsize=7.8, fontweight="bold")
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Share of Catalog Titles (%)", color=TEXT, fontsize=8.8)
    ax1.set_title("Review-Source Provenance Skew by Era", color=TEXT, fontsize=10.1, fontweight="bold", pad=10)
    ax1.legend(loc="upper center", ncol=2, facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.0)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.65)

    # Panel 2: Triple-source mean score on exact same anime titles (newest vs Jikan vs live suggested)
    tri = prov.get("anime_triple_source_comparison") or {}
    if tri:
        lbls = ["Live\nsort=newest", "Legacy Jikan\nArchive", "Live\nsort=suggested"]
        vals = [tri["mean_newest"], tri["mean_jikan_supp"], tri["mean_live_suggested"]]
        cols = [CYAN, GREEN, ROSE]
        tx = np.arange(len(lbls))
        ax2.bar(tx, vals, width=0.56, color=cols, alpha=0.88, zorder=2)
        for i, v in enumerate(vals):
            ax2.text(i, v + 0.08, f"{v:.2f}★", ha="center", va="bottom", color=cols[i], fontsize=8.6, fontweight="bold")
        ax2.set_xticks(tx)
        ax2.set_xticklabels(lbls, fontsize=8.0, fontweight="bold")
        ax2.set_ylim(4.5, 8.6)
        ax2.set_ylabel("Mean Review Score (1–10)", color=TEXT, fontsize=8.8)
        ax2.set_title(f"Same Titles, 3 Sources (n={tri['n_triple_cached']} anime)", color=TEXT, fontsize=10.0, fontweight="bold", pad=10)
        note = f"Jikan − live suggested = {tri['jikan_minus_live_suggested']:+.3f}★\nnewest − live suggested = {tri['newest_minus_live_suggested']:+.3f}★"
        ax2.text(0.5, 0.90, note, transform=ax2.transAxes, ha="center", va="center", color="#cbd5e1", fontsize=7.0, bbox={"boxstyle": "round,pad=0.32", "facecolor": BG, "edgecolor": GRID, "alpha": 0.92})
        ax2.grid(axis="y", color=GRID, lw=0.6, alpha=0.7)

    # Panel 3: Reading Edition apples-to-apples live HTML (if collected)
    rd = prov.get("reading_live_apples_to_apples") or {}
    rbks = rd.get("buckets") or []
    if rbks:
        rx = np.arange(len(rbks))
        live_v = [b["newest_minus_suggested_live"] for b in rbks]
        old_v = [b["newest_minus_old_cache"] if b["newest_minus_old_cache"] is not None else 0.0 for b in rbks]
        w = 0.34
        ax3.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
        ax3.bar(rx - w / 2, live_v, width=w, color=CYAN, alpha=0.88, label="Live HTML (new − sug)", zorder=2)
        ax3.bar(rx + w / 2, old_v, width=w, color=AMBER, alpha=0.85, label="Mixed old cache", zorder=2)
        for i, (lv, ov) in enumerate(zip(live_v, old_v, strict=True)):
            ax3.text(i - w / 2, lv + (0.04 if lv >= 0 else -0.05), f"{lv:+.2f}", ha="center", va="bottom" if lv >= 0 else "top", color=CYAN, fontsize=7.2, fontweight="bold")
            ax3.text(i + w / 2, ov + (0.04 if ov >= 0 else -0.05), f"{ov:+.2f}", ha="center", va="bottom" if ov >= 0 else "top", color=AMBER, fontsize=7.2, fontweight="bold")
        lo_y = min(-0.9, min(live_v + old_v) - 0.35)
        hi_y = max(1.1, max(live_v + old_v) + 0.45)
        ax3.set_ylim(lo_y, hi_y)
        ax3.set_xticks(rx)
        ax3.set_xticklabels([f"{b['bucket']}\n(n={b['n_live_paired']})" for b in rbks], fontsize=7.8, fontweight="bold")
        ax3.set_ylabel("newest − suggested (stars)", color=TEXT, fontsize=8.8)
        ax3.set_title(f"Reading Live Apples-to-Apples (n={rd['total_live_paired']})", color=TEXT, fontsize=9.9, fontweight="bold", pad=10)
        ax3.legend(loc="upper center", ncol=2, facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.0)
        ax3.grid(axis="y", color=GRID, lw=0.6, alpha=0.7)
    else:
        ax3.text(0.5, 0.5, "No live Reading suggested pairs", transform=ax3.transAxes, ha="center", va="center", color=MUTED)

    fig.suptitle(
        "AnimeTop Honest CQI v1.83 — rev_adj Provenance Skew, Triple-Source Shift & Reading Live Check",
        color=TEXT,
        fontsize=12.9,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        "Frozen v1.x catalog untouched (rev_source_map.json published read-only) · Zero synthetic reviews · Winter 2027 T−6d",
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
