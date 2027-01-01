"""Build Chart 32: v2.0 Shadow rev_adj Gate, Studio/Length Controls, Adaptation Gap & obs_gain Natural Experiment (v1.77.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "32_v177_shadow_studio_adapt_and_obs_exp.png"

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
    sh = json.loads((PUB / "rev_adj_v2_shadow_age_gate.json").read_text(encoding="utf-8"))
    sl = json.loads((PUB / "studio_length_controlled.json").read_text(encoding="utf-8"))
    ad = json.loads((PUB / "adaptation_gap_controlled.json").read_text(encoding="utf-8"))
    ob = json.loads((PUB / "obs_gain_natural_experiment.json").read_text(encoding="utf-8"))

    fig, axes = plt.subplots(2, 2, figsize=(15.4, 10.6))
    fig.patch.set_facecolor(BG)
    (ax1, ax2), (ax3, ax4) = axes
    for ax in (ax1, ax2, ax3, ax4):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.4)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: v2.0 shadow rev_adj age gate (3-5y vs overall Δρ)
    vars_list = [v for v in sh["variants"] if v["key"] != "v1_full"]
    y_v = np.arange(len(vars_list))
    d_35 = [v["slices"]["age_3_5y"]["delta_vs_v1"] for v in vars_list]
    d_ov = [v["slices"]["overall"]["delta_vs_v1"] for v in vars_list]
    short_v = [
        v["key"]
        .replace("smooth_ramp_4_to_7", "ramp 4–7y (c=2)")
        .replace("smooth_ramp_3_to_8", "ramp 3–8y (c=2)")
        .replace("gate_age_ge_6", "age ≥ 6y (c=2)")
        .replace("gate_2020s_off", "2020s OFF (c=3)")
        .replace("half_under_6", "half <6y (c=1) ★")
        .replace("off", "all OFF (c=18)")
        for v in vars_list
    ]
    ax1.axvline(0, color="#64748b", lw=1.0, ls="--")
    ax1.barh(y_v - 0.17, d_35, height=0.32, color=GREEN, label="3–5y (2022–24)", zorder=3)
    ax1.barh(y_v + 0.17, [v * 5 for v in d_ov], height=0.32, color=CYAN, label="Overall (×5 scale)", zorder=3)
    ax1.set_yticks(y_v)
    ax1.set_yticklabels(short_v, fontsize=8.1, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlim(-0.0115, 0.0255)
    ax1.set_ylim(len(vars_list) + 0.15, -0.6)
    for i, (r35, rov) in enumerate(zip(d_35, d_ov, strict=True)):
        ax1.text(r35 + 0.0005, i - 0.17, f"{r35:+.4f}", va="center", ha="left", color=GREEN, fontsize=7.2, fontweight="bold")
        ax1.text(min(rov * 5 - 0.0004, -0.0004), i + 0.17, f"{rov:+.4f}", va="center", ha="right", color=CYAN, fontsize=7.0)
    ax1.set_xlabel("Δ Spearman ρ vs frozen v1.x (c = Top-100 churn)", color=TEXT, fontsize=8.8)
    ax1.set_title("v2.0 Shadow rev_adj Age Gates (v1.x Frozen)", color=TEXT, fontsize=10.6, fontweight="bold", pad=10)
    ax1.legend(loc="lower right", ncol=2, facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.6)
    ax1.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    # Panel 2: Controlled Studio Premium (top 16, sorted by adj_coef)
    st_rows = sl["studios"]
    sy = np.arange(len(st_rows))
    ax2.axvline(0, color="#64748b", lw=1.0, ls="--")
    for i, s in enumerate(st_rows):
        v = s["adj_coef"]
        lo, hi = s["cluster_ci95"]
        col = GREEN if (s["survives_controls"] and v > 0) else (ROSE if s["survives_controls"] else MUTED)
        ax2.errorbar(v, i, xerr=[[v - lo], [hi - v]], fmt="o", color=col, ecolor=col, elinewidth=1.8, capsize=3, ms=5.8, zorder=3)
    ax2.set_yticks(sy)
    ax2.set_yticklabels([f"{s['studio']} ({s['n']})" for s in st_rows], fontsize=7.6, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(-0.26, 0.34)
    ax2.set_xlabel("Adjusted CQI − MAL (95% franchise-cluster CI)", color=TEXT, fontsize=8.8)
    ax2.set_title(f"Studio Premium After Controls ({len(sl['studios_surviving_controls'])}/16 sig., adj R²={sl['model_fit']['full_adj_r2']:.2f})", color=TEXT, fontsize=10.5, fontweight="bold", pad=10)
    ax2.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    # Panel 3: Controlled Adaptation Gap (Anime - Source) by category + obs-equalized
    cats = list(ad["by_category"].items())
    cats.sort(key=lambda kv: kv[1]["mean_gap"], reverse=True)
    cx = np.arange(len(cats) + 2)
    c_labels = [k.replace("_", " ") + f"\n(n={v['n']})" for k, v in cats] + [f"Raw All\n(n={ad['n_pairs']})", "Obs-Eq\nAll"]
    c_vals = [v["mean_gap"] for _, v in cats] + [ad["raw_mean_gap"], ad["obs_equalized_mean_gap"]]
    c_cis = [v["ci95"] for _, v in cats] + [ad["raw_ci95"], ad["obs_equalized_ci95"]]
    c_cols = [INDIGO] * len(cats) + [AMBER, ROSE]
    ax3.axhline(0, color="#64748b", lw=1.0, ls="--")
    for i, (val, ci, col) in enumerate(zip(c_vals, c_cis, c_cols, strict=True)):
        ax3.bar(i, val, color=col, width=0.58, alpha=0.86, zorder=2)
        ax3.errorbar(i, val, yerr=[[max(0, val - ci[0])], [max(0, ci[1] - val)]], fmt="none", ecolor=TEXT, elinewidth=1.4, capsize=3.5, zorder=3)
        y_txt = ci[0] - 0.045 if val < 0 else ci[1] + 0.035
        ax3.text(i, y_txt, f"{val:+.2f}", ha="center", va="top" if val < 0 else "bottom", color=TEXT, fontsize=7.8, fontweight="bold")
    ax3.set_xticks(cx)
    ax3.set_xticklabels(c_labels, fontsize=7.7, fontweight="bold")
    ax3.set_ylim(-0.68, 0.30)
    ax3.set_ylabel("Anime CQI − Source CQI", color=TEXT, fontsize=8.8)
    ax3.set_title(f"Adaptation Gap Decomposition (n={ad['n_pairs']}, adj R²={ad['model_fit']['adj_r2']:.2f})", color=TEXT, fontsize=10.5, fontweight="bold", pad=10)
    ax3.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 4: Quasi-experimental obs gain (v1.64.0 → current)
    tx_order = [("2->3+", "obs 2→3+"), ("3->4+", "obs 3→4+"), ("4->5", "obs 4→5"), ("unchanged_control", "Control\n(unchanged)")]
    tx_items = [(lbl, ob["by_transition"][k]) for k, lbl in tx_order if k in ob["by_transition"]]
    ox = np.arange(len(tx_items))
    ax4.axhline(0, color="#64748b", lw=1.0, ls="--")
    for i, (_lbl, t) in enumerate(tx_items):
        val = t["mean_d_cqi"]
        lo, hi = t["ci95_d_cqi"]
        col = GREEN if val > 0.1 else (CYAN if abs(val) < 0.06 else AMBER)
        ax4.bar(i, val, color=col, width=0.56, alpha=0.86, zorder=2)
        ax4.errorbar(i, val, yerr=[[max(0, val - lo)], [max(0, hi - val)]], fmt="none", ecolor=TEXT, elinewidth=1.5, capsize=4, zorder=3)
        y_txt = (hi + 0.03) if val >= 0 else (lo - 0.03)
        ax4.text(i, y_txt, f"{val:+.3f}\n(n={t['n']})", ha="center", va="bottom" if val >= 0 else "top", color=TEXT, fontsize=7.9, fontweight="bold")
    ax4.set_xticks(ox)
    ax4.set_xticklabels([lbl for lbl, _ in tx_items], fontsize=8.3, fontweight="bold")
    ax4.set_ylim(-0.16, 0.62)
    ax4.set_ylabel("Observed ΔCQI (current − v1.64.0)", color=TEXT, fontsize=8.8)
    ax4.set_title(f"Natural Experiment: Real Platform Gains (Top-100 overlap={ob['top100_overlap_pct']:.0f}%)", color=TEXT, fontsize=10.3, fontweight="bold", pad=10)
    ax4.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    fig.suptitle(
        "AnimeTop Honest CQI v1.77 — Shadow rev_adj Gates, Studio Controls, Adaptation Gap & Natural Experiment",
        color=TEXT,
        fontsize=13.4,
        fontweight="bold",
        y=0.975,
    )
    fig.text(
        0.5,
        0.014,
        f"Sources: rev_adj_v2_shadow_age_gate.json (n={sh['n_paired']}), studio_length_controlled.json (n={sl['n_titles']}), adaptation_gap_controlled.json (n={ad['n_pairs']}), obs_gain_natural_experiment.json ({ob['baseline_tag']}→curr, gained={ob['gained_obs_titles']})",
        ha="center",
        color=MUTED,
        fontsize=8.0,
    )
    fig.tight_layout(rect=[0, 0.035, 1, 0.94])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
