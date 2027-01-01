"""Build Chart 29: Reading Edition East-West decade shift & completion status bias (v1.74.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
IN_PATH = ROOT / "public" / "data" / "reading_status_and_decade_shift.json"
OUT_PATH = ROOT / "docs" / "release_v140" / "29_v174_reading_status_and_ew.png"

BG = "#0b1120"
PANEL = "#111a2e"
GRID = "#22304d"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
GREEN = "#34d399"
ROSE = "#fb7185"
AMBER = "#fbbf24"


def main() -> None:
    d = json.loads(IN_PATH.read_text(encoding="utf-8"))
    decs = d["ew_by_decade"]
    xs = np.arange(len(decs))
    x_lbls = [f"{r['decade']}\n(n={r['ew_all']['n']})" for r in decs]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.8), gridspec_kw={"width_ratios": [1.18, 1.0]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=9.3)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Left panel: Reading Edition East-West gap across decades (All vs Manga-only)
    ax1.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    y_all = [r["ew_all"]["mean"] for r in decs]
    lo_all = [r["ew_all"]["mean"] - r["ew_all"]["ci95"][0] for r in decs]
    hi_all = [r["ew_all"]["ci95"][1] - r["ew_all"]["mean"] for r in decs]
    ax1.errorbar(xs, y_all, yerr=[lo_all, hi_all], color=CYAN, marker="o", lw=2.4, ms=6.5, capsize=4, label="All Reading ± 95% CI", zorder=3)
    mg_x = [i for i, r in enumerate(decs) if r["ew_manga_only"]["n"] >= 5]
    mg_y = [decs[i]["ew_manga_only"]["mean"] for i in mg_x]
    ax1.plot(mg_x, mg_y, color=GREEN, marker="s", lw=2.0, ls="--", ms=5.5, label="Manga only (n≥5)", zorder=2)

    for i in (0, len(decs) - 1):
        val = y_all[i]
        if val >= 0:
            ax1.annotate(f"{val:+.2f}", (xs[i], val + hi_all[i]), xytext=(0, 6), textcoords="offset points", ha="center", va="bottom", color=CYAN, fontsize=8.8, fontweight="bold")
        else:
            ax1.annotate(f"{val:+.2f}", (xs[i], val - lo_all[i]), xytext=(0, -6), textcoords="offset points", ha="center", va="top", color=CYAN, fontsize=8.8, fontweight="bold")
    ax1.set_ylim(-1.02, 1.42)

    ax1.set_xticks(xs)
    ax1.set_xticklabels(x_lbls, fontsize=8.6)
    ax1.set_ylabel("Mean (east_z − west_z)", color=TEXT, fontsize=10)
    ax1.set_title("Reading Edition East−West Gap by Decade", color=TEXT, fontsize=11.5, fontweight="bold", pad=11)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.8)
    ax1.legend(loc="lower left", fontsize=8.5, frameon=True, facecolor=BG, edgecolor=GRID, labelcolor=TEXT)

    # Right panel: Status bias across formats (RELEASING - FINISHED CQI)
    cats = [c for c in d["by_category_status"] if c["diff_releasing_minus_finished"] is not None]
    cat_map = {
        "manga": "Manga",
        "light_novel": "Light Novel",
        "manhwa": "Manhwa",
        "manhua": "Manhua",
        "web_novel": "Web Novel",
    }
    cats.sort(key=lambda c: c["diff_releasing_minus_finished"])
    y_pos = np.arange(len(cats))
    vals = [c["diff_releasing_minus_finished"] for c in cats]
    cols = [ROSE if v < 0 else GREEN for v in vals]
    ax2.axvline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    ax2.barh(y_pos, vals, color=cols, height=0.58, alpha=0.9, zorder=2)
    for i, c in enumerate(cats):
        v = c["diff_releasing_minus_finished"]
        ha = "left" if v >= 0 else "right"
        x_txt = v + 0.015 if v >= 0 else v - 0.015
        ax2.text(x_txt, i, f"{v:+.3f} (F:{c['finished_n']}/R:{c['releasing_n']})", va="center", ha=ha, color=TEXT, fontsize=8.4, fontweight="bold")

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([cat_map.get(c["category"], c["category"]) for c in cats], fontsize=9.6, fontweight="bold")
    span = max(abs(min(vals)), abs(max(vals)), 0.15)
    ax2.set_xlim(-span - 0.28, span + 0.28)
    ax2.set_xlabel("Δ CQI (RELEASING − FINISHED)", color=TEXT, fontsize=10)
    ax2.set_title("Ongoing vs Finished CQI Gap by Medium", color=TEXT, fontsize=11.5, fontweight="bold", pad=11)
    ax2.grid(axis="x", color=GRID, lw=0.6, alpha=0.8)

    s_ew = d["ew_shift_2020s_vs_1990s"]
    s_rf = d["releasing_minus_finished"]["cqi_rank"]
    fig.suptitle(
        "AnimeTop Honest CQI v1.74 — Reading Edition: Decade EW Gap & Status Bias",
        color=TEXT,
        fontsize=13.5,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.015,
        f"Source: reading_status_and_decade_shift.json | n={d['total_titles']} ({d['titles_with_ew']} w/ E−W) | 2020s−1990s EW={s_ew['diff']:+.3f} {s_ew['ci95']} | REL−FIN CQI={s_rf['diff']:+.3f}",
        ha="center",
        color=MUTED,
        fontsize=8.2,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 29 -> {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
