"""Build Chart 33: Platform Composition Decomposition, OLM/TMS LOFO & v2.0 Shadow Churn (v1.78.0)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT_PATH = ROOT / "docs" / "release_v140" / "33_v178_platform_composition_and_olm_lofo.png"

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
    pc = json.loads((PUB / "platform_composition_audit.json").read_text(encoding="utf-8"))
    ol = json.loads((PUB / "studio_olm_lofo_audit.json").read_text(encoding="utf-8"))
    sh = json.loads((PUB / "v2_shadow_catalog_diff.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(17.2, 6.1), gridspec_kw={"width_ratios": [1.15, 1.05, 1.0]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.4)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    # Panel 1: Mean CQI-MAL by Eastern Platform Combination
    combos = pc["by_eastern_combo"]
    cy = np.arange(len(combos))
    ax1.axvline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    for i, c in enumerate(combos):
        v = c["mean_delta"]
        lo, hi = c["ci95_delta"]
        col = ROSE if c["eastern_combo"] == "WEST_ONLY" else (GREEN if "BGM" in c["eastern_combo"] else CYAN)
        ax1.barh(i, v, color=col, height=0.58, alpha=0.86, zorder=2)
        ax1.errorbar(v, i, xerr=[[max(0, v - lo)], [max(0, hi - v)]], fmt="none", ecolor=TEXT, elinewidth=1.4, capsize=3, zorder=3)
        x_txt = (hi + 0.015) if v >= 0 else (lo - 0.015)
        ax1.text(x_txt, i, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", color=TEXT, fontsize=7.6, fontweight="bold")
    ax1.set_yticks(cy)
    ax1.set_yticklabels([f"{c['eastern_combo']} (n={c['n']})" for c in combos], fontsize=7.9, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlim(-0.22, 0.62)
    ax1.set_xlabel("Mean CQI − MAL (95% bootstrap CI)", color=TEXT, fontsize=9.0)
    pe = pc["platform_presence_hc3"]
    ax1.set_title(
        f"Platform Composition (BGM {pe['has_bangumi']['coef']:+.2f}*, adj R² {pc['model_fit']['no_platform_adj_r2']:.2f}→{pc['model_fit']['with_platform_adj_r2']:.2f})",
        color=TEXT,
        fontsize=9.8,
        fontweight="bold",
        pad=10,
    )
    ax1.grid(axis="x", color=GRID, lw=0.6, alpha=0.75)

    # Panel 2: Studio LOFO & Winsorized Check (OLM, bones, Toei, TMS)
    sts = ol["studios"]
    sx = np.arange(len(sts))
    ax2.axhline(0, color="#64748b", lw=1.0, ls="--", zorder=1)
    base_v = [s["base_hc3"]["coef"] for s in sts]
    win_v = [s["winsorized_2p5_97p5"]["coef"] for s in sts]
    lofo_v = [min(s["lofo_top_franchises"], key=lambda x: abs(x["coef_without"]))["coef_without"] for s in sts]
    w = 0.25
    ax2.bar(sx - w, base_v, width=w, color=CYAN, label="HC3 Base", zorder=3)
    ax2.bar(sx, win_v, width=w, color=INDIGO, label="Winsor 2.5–97.5%", zorder=3)
    ax2.bar(sx + w, lofo_v, width=w, color=AMBER, label="Worst LOFO", zorder=3)
    for i, bv in enumerate(base_v):
        ax2.text(i - w, bv + (0.012 if bv >= 0 else -0.012), f"{bv:+.2f}", ha="center", va="bottom" if bv >= 0 else "top", color=TEXT, fontsize=7.0, fontweight="bold")
    ax2.set_xticks(sx)
    ax2.set_xticklabels([s["studio"].replace(" Entertainment", "\nEnt.").replace(" Animation", "\nAnim.") for s in sts], fontsize=8.0, fontweight="bold")
    ax2.set_ylim(-0.22, 0.32)
    ax2.set_ylabel("Adjusted CQI − MAL Coef", color=TEXT, fontsize=9.0)
    ax2.set_title("Studio Premium Robustness (LOFO & Winsor)", color=TEXT, fontsize=10.3, fontweight="bold", pad=10)
    ax2.legend(loc="upper right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.4)
    ax2.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    # Panel 3: v2.0 Shadow Variants vs v1.x (max_abs_shift & mean_abs_shift, annotated with ρ & churn)
    vk = [("half_under_6", "half <6y\n(rec ★)"), ("ramp_4_7", "ramp 4–7y"), ("half_plus_plat", "half <6y\n+ plat 0.5×")]
    vx = np.arange(len(vk))
    mabs = [sh["variants"][k]["mean_abs_shift"] for k, _ in vk]
    churns = [sh["variants"][k]["top100_churn"] for k, _ in vk]
    rhos = [sh["variants"][k]["spearman_vs_v1"] for k, _ in vk]
    cols_v = [GREEN, CYAN, INDIGO]
    ax3.bar(vx, mabs, width=0.52, color=cols_v, alpha=0.86, zorder=2)
    for i, (m, ch, rh) in enumerate(zip(mabs, churns, rhos, strict=True)):
        ax3.text(i, m + 0.004, f"ρ={rh:.4f}\nchurn={ch}", ha="center", va="bottom", color=TEXT, fontsize=7.6, fontweight="bold")
    ax3.set_xticks(vx)
    ax3.set_xticklabels([lbl for _, lbl in vk], fontsize=8.2, fontweight="bold")
    ax3.set_ylim(0, max(mabs) * 1.42)
    ax3.set_ylabel("Mean |ΔCQI| vs Frozen v1.x", color=TEXT, fontsize=9.0)
    ax3.set_title("v2.0 Shadow Catalog Impact (n=3,838)", color=TEXT, fontsize=10.3, fontweight="bold", pad=10)
    ax3.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    fig.suptitle(
        "AnimeTop Honest CQI v1.78 — Platform Composition, Studio LOFO & v2.0 RFC Shadow Diff",
        color=TEXT,
        fontsize=13.6,
        fontweight="bold",
        y=0.97,
    )
    fig.text(
        0.5,
        0.014,
        f"Sources: platform_composition_audit.json (era_2020s check: {pc['era_2020s_vs_pre2000_check']['before_platform_controls']:+.3f}→{pc['era_2020s_vs_pre2000_check']['after_platform_controls']:+.3f}), studio_olm_lofo_audit.json (OLM ex-Pokémon=+0.211*), v2_shadow_catalog_diff.json",
        ha="center",
        color=MUTED,
        fontsize=8.0,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_PATH, dpi=150, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
