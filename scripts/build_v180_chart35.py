"""Build Chart 35: Powered 3-5y sort=newest Check, v1.80 Verified Bangumi Recovery & v1.75-v1.80 Arc Summary."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "35_v180_newest_cause_powered_and_arc_summary.png"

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
    imp = json.loads((PUB / "v180_audit_impact_report.json").read_text(encoding="utf-8"))
    pc = json.loads((PUB / "platform_composition_audit.json").read_text(encoding="utf-8"))
    rc = json.loads((PUB / "reading_platform_composition.json").read_text(encoding="utf-8"))
    rd_ctrl = json.loads((PUB / "reading_status_controlled.json").read_text(encoding="utf-8"))
    ew_ctrl = json.loads((PUB / "east_west_absa_controlled.json").read_text(encoding="utf-8"))
    olm = json.loads((PUB / "studio_olm_lofo_audit.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(17.6, 6.2), gridspec_kw={"width_ratios": [1.15, 0.85, 1.25]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.2)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: Powered sort=newest vs helpful & MAL score by age bucket
    bks = rv["buckets"]
    bx = np.arange(len(bks))
    nm = [b["mean_newest_minus_mal"] for b in bks]
    nh_pts = [(i, b["mean_newest_minus_helpful"]) for i, b in enumerate(bks) if b["mean_newest_minus_helpful"] is not None]
    ax1.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax1.bar(bx, nm, width=0.46, color=ROSE, alpha=0.48, label="newest − MAL score", zorder=2)
    if nh_pts:
        ax1.plot([p[0] for p in nh_pts], [p[1] for p in nh_pts], marker="o", ms=7, lw=2.2, color=GREEN, label="newest − helpful (disjoint)", zorder=3)
    for i, h in nh_pts:
        off_h = 0.048 if h >= 0 else -0.055
        va_h = "bottom" if h >= 0 else "top"
        ax1.text(i, h + off_h, f"{h:+.2f}", ha="center", va=va_h, color=GREEN, fontsize=7.5, fontweight="bold")
    for i, m in enumerate(nm):
        ax1.text(i, m - 0.04, f"{m:+.2f}", ha="center", va="top", color=ROSE, fontsize=7.2, fontweight="bold")
    ax1.set_xticks(bx)
    ax1.set_xticklabels([f"{b['bucket'].split(' ')[0]}\n(n={b['n_newest_vs_mal']})" for b in bks], fontsize=7.6, fontweight="bold")
    valid_h = [b["mean_newest_minus_helpful"] for b in bks if b["mean_newest_minus_helpful"] is not None]
    y_min = min(min(nm), min(valid_h) if valid_h else 0.0) - 0.20
    y_max = max(max(nm), max(valid_h) if valid_h else 0.0) + 0.24
    ax1.set_ylim(y_min, y_max)
    ax1.set_ylabel("Review Score Gap (stars, 1–10)", color=TEXT, fontsize=8.9)
    ax1.set_title(f"Powered sort=newest Audit (n={rv['matched_catalog_titles']})", color=TEXT, fontsize=10.2, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.5)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 2: v1.80 Verified Gains (before vs after deltas)
    gains_labels = ["MAL newest\n(3–5y titles)", "Anime\nBangumi", "Reading\nBangumi", "astro.config\nlines"]
    b_vals = [
        imp["rev_newest_3_5y_before"],
        imp["anime_bangumi_active_before"],
        imp["reading_bangumi_before"],
        imp["astro_config_lines_before"],
    ]
    a_vals = [
        imp["rev_newest_3_5y_after"],
        imp["anime_bangumi_active_after"],
        imp["reading_bangumi_after"],
        imp["astro_config_lines_after"],
    ]
    gx = np.arange(len(gains_labels))
    w = 0.36
    # Plot normalized relative to after/max for readable dual comparison with exact annotations
    scales = [max(b, a, 1) for b, a in zip(b_vals, a_vals, strict=True)]
    b_norm = [b / s * 100 for b, s in zip(b_vals, scales, strict=True)]
    a_norm = [a / s * 100 for a, s in zip(a_vals, scales, strict=True)]
    ax2.bar(gx - w / 2, b_norm, width=w, color=MUTED, alpha=0.55, label="v1.79.0", zorder=2)
    ax2.bar(gx + w / 2, a_norm, width=w, color=CYAN, alpha=0.90, label="v1.80.0", zorder=2)
    for i, (bv, av, bn, an) in enumerate(zip(b_vals, a_vals, b_norm, a_norm, strict=True)):
        ax2.text(i - w / 2 - 0.02, bn + 2.5, str(bv), ha="center", va="bottom", color=MUTED, fontsize=6.6, fontweight="bold")
        ax2.text(i + w / 2 + 0.02, an + 2.5, str(av), ha="center", va="bottom", color=TEXT, fontsize=6.8, fontweight="bold")
    ax2.set_xticks(gx)
    ax2.set_xticklabels(gains_labels, fontsize=7.5, fontweight="bold")
    ax2.set_ylim(0, 122)
    ax2.set_ylabel("Relative Scale (% of row max)", color=TEXT, fontsize=8.8)
    ax2.set_title("v1.80.0 Coverage & Refactor Deltas", color=TEXT, fontsize=10.2, fontweight="bold", pad=10)
    ax2.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.4)
    ax2.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 3: v1.75-v1.80 Arc Summary — Controlled Effect Sizes (what survived)
    by_studio = {s["studio"]: s for s in olm["studios"]}
    olm_ex = next(
        (x["coef_without"] for x in by_studio["OLM"]["lofo_top_franchises"] if "pok" in x["label"].lower()),
        by_studio["OLM"]["base_hc3"]["coef"],
    )
    bones_ex = next(
        (x["coef_without"] for x in by_studio["bones"]["lofo_top_franchises"] if not x["still_sig"]),
        by_studio["bones"]["base_hc3"]["coef"],
    )
    era_ctrl = pc["era_2020s_vs_pre2000_check"]["after_platform_controls"]
    manga_flip = rd_ctrl["ew_decade_shift_decomposition"]["manga_only_2020s_vs_pre2000"]["coef_2020s_vs_pre2000"]
    char_ctrl = ew_ctrl["interaction_2020s_vs_pre2000"]["characters"]["diff_2020s_vs_pre2000"]
    bgm_a = pc["platform_presence_hc3"]["has_bangumi"]["coef"]
    bgm_r = rc["platform_presence_hc3"]["has_bangumi"]["coef"]

    rows = [
        ("Anime era 2020s−pre2000*", era_ctrl, GREEN),
        ("Anime has_bangumi*", bgm_a, INDIGO),
        ("OLM ex-Pokémon*", olm_ex, GREEN),
        ("Reading has_bangumi (ns)", bgm_r, MUTED),
        ("bones ex-BSD (ns)", bones_ex, AMBER),
        ("Characters Δβ (confounded)", char_ctrl, ROSE),
        ("Manga-only 2020s−pre2000*", manga_flip, GREEN),
    ]
    ry = np.arange(len(rows))
    rvals = [v for _, v, _ in rows]
    rcols = [c for _, _, c in rows]
    ax3.axvline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax3.barh(ry, rvals, color=rcols, height=0.58, alpha=0.88, zorder=2)
    for i, v in enumerate(rvals):
        off = 0.015 if v >= 0 else -0.015
        ha = "left" if v >= 0 else "right"
        ax3.text(v + off, i, f"{v:+.3f}", va="center", ha=ha, color=TEXT, fontsize=7.8, fontweight="bold")
    ax3.set_yticks(ry)
    ax3.set_yticklabels([lbl for lbl, _, _ in rows], fontsize=7.9, fontweight="bold")
    ax3.invert_yaxis()
    ax3.set_xlim(min(rvals) - 0.36, max(rvals) + 0.28)
    ax3.set_xlabel("Controlled Coefficient / Paired Effect Size", color=TEXT, fontsize=8.9)
    ax3.set_title("v1.75–v1.80 Arc: What Survived Strict Controls", color=TEXT, fontsize=10.2, fontweight="bold", pad=10)
    ax3.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    fig.suptitle(
        "AnimeTop Honest CQI v1.80 — Powered newest-Review Audit, Verified Bangumi Closure & v1.x Arc Summary",
        color=TEXT,
        fontsize=13.0,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        "Green = survived controls · Indigo = structural asymmetry (drives v2.0 RFC) · Rose/Amber = confounded or single-IP driven | Winter 2027 T0 frozen (v1.x unchanged)",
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