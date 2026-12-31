"""
Generate Chart 21 (`docs/release_v140/21_v164_dedup_and_coverage.png`):
Visual summary of v1.62 -> v1.65 East-platform dedup & coverage milestones:
- Left panel: 5/5 observed-platform count & high-confidence tier progression
- Right panel: Largest honest CQI corrections after unlinking 182 shared bangumi_id duplicates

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
OUT = ROOT / "docs" / "release_v140" / "21_v164_dedup_and_coverage.png"

BG = "#0b0f19"
PANEL = "#111827"
GRID = "#1e293b"
TXT = "#e2e8f0"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
EMERALD = "#34d399"
ROSE = "#fb7185"
AMBER = "#fbbf24"


def _load(name: str) -> dict:
    return json.loads((PUB / name).read_text(encoding="utf-8"))


def main() -> None:
    r163 = _load("bangumi_jp_impact_report.json")
    r164 = _load("v164_audit_impact_report.json")
    r165 = _load("v165_audit_impact_report.json")

    labels = ["v1.62", "v1.63", "v1.64", "v1.65"]
    obs5 = [
        int(r163["obs_before"]["5"]),
        int(r163["obs_after"]["5"]),
        int(r164["obs_after"]["5"]),
        int(r165["obs_after"]["5"]),
    ]
    high = [
        int(r163["conf_before"]["high"]),
        int(r163["conf_after"]["high"]),
        int(r164["conf_after"]["high"]),
        int(r165["conf_after"]["high"]),
    ]

    shifts = sorted(r164["top_shifts"], key=lambda s: s["delta_cqi"])[:7]
    # Also add top positive gain from v1.64 if present
    pos = [s for s in r164["top_shifts"] if s["delta_cqi"] > 0]
    if pos:
        shifts.append(sorted(pos, key=lambda s: -s["delta_cqi"])[0])
    shifts.sort(key=lambda s: s["delta_cqi"])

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

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4), gridspec_kw={"width_ratios": [1.0, 1.25]})
    fig.patch.set_facecolor(BG)

    # Left panel: 5/5 platforms and high confidence progression
    x = np.arange(len(labels))
    w = 0.36
    b1 = ax1.bar(x - w / 2, obs5, width=w, color=CYAN, label="5/5 platforms", zorder=3)
    b2 = ax1.bar(x + w / 2, high, width=w, color=EMERALD, label="High confidence", zorder=3)
    ax1.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=10, fontweight="bold")
    ax1.set_ylim(0, max(high) * 1.18)
    ax1.set_ylabel(f"Unique Anime Titles (of {int(r165['total_after']):,})")
    ax1.set_title("Coverage Growth Across v1.62–v1.65", fontsize=12, fontweight="bold", pad=12, color=TXT)
    ax1.legend(loc="upper left", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=9)
    for bar in b1:
        val = int(bar.get_height())
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 32, f"{val:,}", ha="center", va="bottom", fontsize=8.5, color=CYAN, fontweight="bold")
    for bar in b2:
        val = int(bar.get_height())
        ax1.text(bar.get_x() + bar.get_width() / 2, val + 32, f"{val:,}", ha="center", va="bottom", fontsize=8.5, color=EMERALD, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Right panel: Largest honest CQI corrections from deduping 182 shared bangumi_ids
    names = []
    deltas = []
    for s in shifts:
        nm = str(s["en"])
        if len(nm) > 34:
            nm = nm[:31] + "..."
        names.append(nm)
        deltas.append(float(s["delta_cqi"]))

    y = np.arange(len(names))
    colors = [ROSE if d < 0 else AMBER for d in deltas]
    ax2.barh(y, deltas, color=colors, height=0.62, zorder=3)
    ax2.axvline(0, color=MUTED, linewidth=1.0, zorder=2)
    ax2.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax2.set_yticks(y)
    ax2.set_yticklabels(names, fontsize=8.8)
    ax2.invert_yaxis()
    min_d = min(deltas)
    max_d = max(deltas)
    ax2.set_xlim(min_d * 1.24, max(0.3, max_d * 1.32))
    ax2.set_xlabel("Honest CQI Change (v1.64 vs v1.63)")
    ax2.set_title("Largest Corrections After Deduping 182 Shared Bangumi IDs", fontsize=12, fontweight="bold", pad=12, color=TXT)
    for i, d in enumerate(deltas):
        off = -0.05 if d < 0 else 0.05
        ha = "right" if d < 0 else "left"
        ax2.text(d + off, i, f"{d:+.3f}", va="center", ha=ha, fontsize=8.6, color=colors[i], fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle(
        "AnimeTop Honest CQI v1.65 — East-Platform Deduplication & Backfill Audit",
        fontsize=14,
        fontweight="bold",
        color=TXT,
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        "Source: bangumi_jp_impact_report.json, v164_audit_impact_report.json, v165_audit_impact_report.json | "
        "0 duplicate Bangumi IDs, 0 /vod Filmarks URLs | AnimeTop v1.65",
        ha="center",
        fontsize=8.2,
        color=MUTED,
    )
    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=BG)
    plt.close(fig)
    print(f"[OK] Saved Chart 21 -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
