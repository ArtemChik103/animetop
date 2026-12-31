"""
Generate Chart 22 (`docs/release_v140/22_v167_absa_and_year2026_diff.png`):
- Left panel: Blind 2-model ABSA coverage recovery (v1.66 -> v1.67: 2M, 0M, missing why_loved)
- Right panel: Frozen retro_2026_final_snapshot.json vs audited year_2026 Top-10 rank shifts

Reads exclusively from committed report JSONs (zero hard-coded estimates).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = ROOT / "docs" / "release_v140" / "22_v167_absa_and_year2026_diff.png"

BG = "#0b0f19"
PANEL = "#111827"
GRID = "#1e293b"
TXT = "#e2e8f0"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
EMERALD = "#34d399"
ROSE = "#fb7185"
AMBER = "#fbbf24"
SLATE = "#64748b"


def _load(name: str) -> dict:
    return json.loads((PUB / name).read_text(encoding="utf-8"))


def main() -> None:
    imp = _load("v167_audit_impact_report.json")
    diff = _load("year_2026_post_audit_diff.json")

    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TXT,
        "xtick.color": MUTED,
        "ytick.color": TXT,
        "text.color": TXT,
        "font.family": "DejaVu Sans",
    })

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.8), gridspec_kw={"width_ratios": [1.0, 1.38]})
    fig.patch.set_facecolor(BG)

    # Left panel: v1.66 vs v1.67 ABSA gap closure
    metrics = ["2M ABSA\ntitles", "0M ABSA\n(gap)", "Missing\nwhy_loved"]
    before_vals = [
        int(imp["absa_2m_before"]),
        int(imp["absa_0m_before"]),
        int(imp["no_wl_before"]),
    ]
    after_vals = [
        int(imp["absa_2m_after"]),
        int(imp["absa_0m_after"]),
        int(imp["no_wl_after"]),
    ]
    x = np.arange(len(metrics))
    w = 0.36
    b1 = ax1.bar(x - w / 2, before_vals, width=w, color=SLATE, label="v1.66 baseline", zorder=3)
    b2 = ax1.bar(x + w / 2, after_vals, width=w, color=EMERALD, label="v1.67 after recovery", zorder=3)
    ax1.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, fontsize=9.8, fontweight="bold")
    ax1.set_ylim(0, max(after_vals + before_vals) * 1.18)
    ax1.set_ylabel(f"Anime Titles (of {int(imp['total_after']):,})")
    ax1.set_title("Blind 2-Model ABSA Recovery (v1.66 → v1.67)", fontsize=12, fontweight="bold", pad=12, color=TXT)
    ax1.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=9)
    for bar in b1:
        val = int(bar.get_height())
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 55, f"{val:,}", ha="center", va="bottom", fontsize=8.5, color=MUTED, fontweight="bold")
    for idx, bar in enumerate(b2):
        val = int(bar.get_height())
        d = after_vals[idx] - before_vals[idx]
        lbl = f"{val:,}\n({d:+d})"
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 55, lbl, ha="center", va="bottom", fontsize=8.1, color=EMERALD, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right panel: year_2026 Top-10 frozen vs audited rank comparison (slope chart)
    rows = list(diff["current_top10_vs_frozen"])
    exited = list(diff.get("exited_from_top10") or [])
    ax2.set_xlim(-0.34, 1.38)
    max_r = max(
        [10]
        + [int(r["frozen_rank"]) for r in rows if r.get("frozen_rank")]
        + [int(e["current_rank"]) for e in exited if e.get("current_rank")]
    )
    ax2.set_ylim(min(max_r, 14) + 0.7, 0.3)
    ax2.set_xticks([0.22, 0.78])
    ax2.set_xticklabels([f"Frozen Snapshot\n({diff['frozen_at']})", f"Audited year_2026\n(v{diff['current_version']})"], fontsize=9.8, fontweight="bold")
    ax2.set_yticks([])
    ax2.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)

    def _short(s: str, n: int = 26) -> str:
        return (s[: n - 1] + "…") if len(s) > n else s

    for r in rows:
        cr = int(r["current_rank"])
        fr = r.get("frozen_rank")
        title = _short(str(r["en"]), 24)
        if fr is None:
            col = AMBER
            ax2.scatter([0.78], [cr], color=col, s=55, zorder=4)
            ax2.text(0.81, cr, f"#{cr} {title} (NEW)", va="center", ha="left", fontsize=7.6, color=col, fontweight="bold")
        else:
            fr_i = int(fr)
            col = EMERALD if cr < fr_i else (ROSE if cr > fr_i else CYAN)
            ax2.plot([0.22, 0.78], [fr_i, cr], color=col, linewidth=2.0, alpha=0.9, zorder=3)
            ax2.scatter([0.22, 0.78], [fr_i, cr], color=col, s=46, zorder=4)
            ax2.text(0.20, fr_i, f"{title} #{fr_i}", va="center", ha="right", fontsize=7.6, color=TXT)
            ax2.text(0.80, cr, f"#{cr} {float(r['current_cqi_rank']):.3f}", va="center", ha="left", fontsize=7.8, color=col, fontweight="bold")

    for e in exited:
        fr_i = int(e["frozen_rank"])
        nr = e.get("current_rank")
        plot_nr = min(int(nr), 14) if nr else 14
        title = _short(str(e["en"]), 25)
        ax2.plot([0.22, 0.78], [fr_i, plot_nr], color=ROSE, linewidth=1.6, linestyle="--", alpha=0.8, zorder=2)
        ax2.scatter([0.22], [fr_i], color=ROSE, s=46, zorder=4)
        ax2.text(0.20, fr_i, f"{title} #{fr_i}", va="center", ha="right", fontsize=7.6, color=ROSE)
        ax2.text(0.80, plot_nr, f"#{nr} (out)", va="center", ha="left", fontsize=7.6, color=ROSE)

    ax2.set_title("year_2026 Top-10: Frozen Snapshot vs Audited Ranks", fontsize=12, fontweight="bold", pad=12, color=TXT)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_visible(False)

    fig.suptitle(
        "AnimeTop Honest CQI v1.67 — Blind 2M ABSA Recovery & 2026 Post-Audit Diff",
        fontsize=14,
        fontweight="bold",
        color=TXT,
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        f"Source: v167_audit_impact_report.json, year_2026_post_audit_diff.json | "
        f"Frozen retro_2026_final_snapshot.json unmodified (SHA-256 verified) | Filmarks 2020-2026: +{imp['newly_gained_filmarks_titles']}",
        ha="center",
        fontsize=8.2,
        color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 22 -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
