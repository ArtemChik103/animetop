"""
One-command checkpoint chart & summary generator for Winter 2027 (Week 2 / Week 6 / Final).

Supports:
  - --dry-run : runs strictly in-memory against frozen t0/v2_t0/adaptation_t0/v3_shadow
                and renders a temporary PNG (never writes to live reports or frozen baselines).
  - --out PATH: writes the checkpoint dashboard PNG to PATH (e.g. docs/release_v140/...).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import evaluate_winter_2027_predictions as ev  # noqa: E402

BG = "#0b1120"
PANEL = "#111a2e"
GRID = "#22304d"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
CYAN = "#38bdf8"
GREEN = "#34d399"
AMBER = "#fbbf24"
INDIGO = "#818cf8"


def _build_in_memory_demo() -> Dict[str, Any]:
    t0_rows = json.loads((ROOT / "data" / "winter_2027_predictions_t0.json").read_text(encoding="utf-8"))["items"]
    v2_rows = json.loads((ROOT / "data" / "winter_2027_predictions_v2_t0.json").read_text(encoding="utf-8"))["items"]
    act_mal: Dict[str, Dict[str, Any]] = {}
    act_al: Dict[str, Dict[str, Any]] = {}
    for idx, row in enumerate(v2_rows[:25]):
        pred_v2 = float(row.get("v2_expectation") or row.get("t0_expectation") or 7.5)
        actual_sim = round(pred_v2 + (0.16 if idx % 3 == 0 else -0.09), 3)
        ent = {"mal_id": row.get("mal_id"), "anilist_id": row.get("anilist_id"), "en": row.get("en"), "cqi_rank": actual_sim}
        if row.get("mal_id"):
            act_mal[str(row["mal_id"])] = ent
        if row.get("anilist_id"):
            act_al[str(row["anilist_id"])] = ent
    m_t0, _ = ev._score_model(t0_rows, "expectation_index", act_mal, act_al)
    m_v2, _ = ev._score_model(v2_rows, "v2_expectation", act_mal, act_al)
    adapt_t0 = json.loads((ROOT / "data" / "adaptation_2027_predictions_t0.json").read_text(encoding="utf-8"))
    v3_sh = json.loads((ROOT / "public" / "data" / "adaptation_2027_predictions_v3_shadow.json").read_text(encoding="utf-8"))
    return {
        "checkpoint": "DRY-RUN (in-memory rehearsal)",
        "t0": m_t0,
        "v2_t0": m_v2,
        "adaptation_t0_count": len(adapt_t0.get("pairs") or adapt_t0.get("items") or []),
        "v3_shadow_count": len(v3_sh.get("pairs") or v3_sh.get("items") or []),
    }


def render_checkpoint_chart(summary: Dict[str, Any], out_path: Path) -> None:
    m_t0 = summary["t0"] or {"rmse": 0.0, "spearman_rho": 0.0, "kendall_tau": 0.0, "n": 0}
    m_v2 = summary["v2_t0"] or {"rmse": 0.0, "spearman_rho": 0.0, "kendall_tau": 0.0, "n": 0}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.8), gridspec_kw={"width_ratios": [1.15, 0.9]})
    fig.patch.set_facecolor(BG)
    for ax in (ax1, ax2):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=TEXT, labelsize=8.5)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(GRID)

    metrics = ["RMSE\n(lower better)", "Spearman ρ\n(higher better)", "Kendall τ\n(higher better)"]
    x = np.arange(len(metrics))
    w = 0.34
    v1_vals: List[float] = [float(m_t0["rmse"]), float(m_t0["spearman_rho"]), float(m_t0["kendall_tau"])]
    v2_vals: List[float] = [float(m_v2["rmse"]), float(m_v2["spearman_rho"]), float(m_v2["kendall_tau"])]
    ax1.bar(x - w / 2, v1_vals, width=w, color=AMBER, alpha=0.88, label="Frozen t0", zorder=2)
    ax1.bar(x + w / 2, v2_vals, width=w, color=CYAN, alpha=0.90, label="Frozen v2_t0", zorder=2)
    for i, (a, b) in enumerate(zip(v1_vals, v2_vals, strict=True)):
        ax1.text(i - w / 2, a + 0.02, f"{a:.3f}", ha="center", va="bottom", color=AMBER, fontsize=8.0, fontweight="bold")
        ax1.text(i + w / 2, b + 0.02, f"{b:.3f}", ha="center", va="bottom", color=CYAN, fontsize=8.0, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, fontsize=8.3, fontweight="bold")
    ax1.set_ylim(0, max(max(v1_vals), max(v2_vals), 0.7) + 0.16)
    ax1.set_title("Head-to-Head: t0 vs v2_t0", color=TEXT, fontsize=10.5, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8.0)
    ax1.grid(axis="y", color=GRID, lw=0.6, alpha=0.75)

    ax2.axis("off")
    lines = [
        ("Checkpoint", summary["checkpoint"], GREEN),
        ("Scored pairs (n)", str(m_v2.get("n", 0)), TEXT),
        ("Adaptation t0 pairs", str(summary.get("adaptation_t0_count", 0)), INDIGO),
        ("Adaptation v3_shadow", str(summary.get("v3_shadow_count", 0)), CYAN),
        ("Promotion gate", "T+30 (2027-02-14)", AMBER),
    ]
    ax2.text(0.05, 0.90, "Baseline & Gate Snapshot", color=TEXT, fontsize=10.6, fontweight="bold", transform=ax2.transAxes)
    for idx, (k, v, col) in enumerate(lines):
        y = 0.72 - idx * 0.14
        ax2.text(0.05, y, k, color=MUTED, fontsize=8.8, transform=ax2.transAxes)
        ax2.text(0.95, y, v, color=col, fontsize=8.8, fontweight="bold", ha="right", transform=ax2.transAxes)

    fig.suptitle("Winter 2027 Checkpoint Evaluation Card", color=TEXT, fontsize=12.8, fontweight="bold", y=0.96)
    fig.tight_layout(rect=[0, 0.03, 1, 0.92])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=140, facecolor=BG)
    plt.close(fig)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Score in-memory and render to a temp PNG (zero live mutation)")
    ap.add_argument("--out", type=Path, default=None, help="Output PNG path when not using --dry-run")
    args = ap.parse_args()

    if args.dry_run:
        summary = _build_in_memory_demo()
        with tempfile.TemporaryDirectory() as tmpd:
            tmp_png = Path(tmpd) / "winter_2027_checkpoint_dryrun.png"
            render_checkpoint_chart(summary, tmp_png)
            assert tmp_png.exists() and tmp_png.stat().st_size > 15_000
            print(
                f"[OK] Winter 2027 checkpoint chart dry-run PASSED ({tmp_png.stat().st_size / 1024:.1f} KB, "
                f"t0 RMSE={summary['t0']['rmse']}, v2_t0 RMSE={summary['v2_t0']['rmse']}, "
                f"adapt_t0={summary['adaptation_t0_count']}, v3_shadow={summary['v3_shadow_count']})"
            )
        return

    rep = json.loads((ROOT / "public" / "data" / "winter_2027_eval_report.json").read_text(encoding="utf-8"))
    h2h = rep.get("head_to_head") or {}
    if not h2h.get("t0") or not h2h.get("v2_t0"):
        print("[SKIP] winter_2027_eval_report.json has no live head_to_head metrics yet; use --dry-run before airing.")
        return
    adapt_t0 = json.loads((ROOT / "data" / "adaptation_2027_predictions_t0.json").read_text(encoding="utf-8"))
    v3_sh = json.loads((ROOT / "public" / "data" / "adaptation_2027_predictions_v3_shadow.json").read_text(encoding="utf-8"))
    summary = {
        "checkpoint": str(rep.get("status") or "live"),
        "t0": h2h["t0"],
        "v2_t0": h2h["v2_t0"],
        "adaptation_t0_count": len(adapt_t0.get("pairs") or adapt_t0.get("items") or []),
        "v3_shadow_count": len(v3_sh.get("pairs") or v3_sh.get("items") or []),
    }
    out_p = args.out or (ROOT / "docs" / "release_v140" / "winter_2027_checkpoint_live.png")
    render_checkpoint_chart(summary, out_p)
    print(f"[OK] Saved {out_p} ({out_p.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
