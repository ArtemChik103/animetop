"""Generate a concise Markdown diff summary for automated refresh-data.yml Pull Requests."""

from __future__ import annotations

import json
import os
import subprocess
from collections import Counter
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
RANK_DIFF_PATH = os.path.join(BASE_DIR, "public", "data", "rank_diff.json")
MANIFEST_PATH = os.path.join(BASE_DIR, "public", "data", "collections_manifest.json")
FM_CACHE_PATH = os.path.join(BASE_DIR, "data", "filmarks_cache.json")
OUT_PATH = os.path.join(BASE_DIR, "pr_refresh_summary.md")


def _load_json(path: str, default: Any) -> Any:
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def _check_filmarks_dups() -> int:
    fm = _load_json(FM_CACHE_PATH, {})
    seen: dict[str, int] = {}
    for v in fm.values():
        if isinstance(v, dict) and v.get("url"):
            u = str(v["url"]).strip().rstrip("/")
            seen[u] = seen.get(u, 0) + 1
    return sum(1 for c in seen.values() if c > 1)


def _git_stat() -> str:
    try:
        res = subprocess.run(
            ["git", "diff", "--shortstat"],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return (res.stdout or "").strip() or "No uncommitted working-tree changes."
    except Exception:
        return "Unavailable"


def build_summary() -> str:
    manifest: List[Dict[str, Any]] = _load_json(MANIFEST_PATH, [])
    catalog: List[Dict[str, Any]] = _load_json(CATALOG_PATH, [])
    rank_diff: Dict[str, Any] = _load_json(RANK_DIFF_PATH, {})

    obs = Counter(len(((x.get("cultural") or {}).get("observed_platforms")) or []) for x in catalog)
    conf = Counter(str(x.get("confidence_tier") or "unknown") for x in catalog)
    fm_dups = _check_filmarks_dups()

    lines = [
        "### Automated Honest CQI Data Refresh Summary",
        "",
        f"- **Collections:** `{len(manifest)}`",
        f"- **Unique titles:** `{len(catalog)}`",
        f"- **Observed platforms:** `{dict(sorted(obs.items()))}` (`5/5`: `{obs.get(5, 0)}`)",
        f"- **Confidence tiers:** `high={conf.get('high', 0)}`, `medium={conf.get('medium', 0)}`, `low={conf.get('low', 0)}`",
        f"- **Filmarks duplicate URLs:** `{fm_dups}` {'⚠️' if fm_dups else '✅'}",
        f"- **Git diff:** `{_git_stat()}`",
    ]

    movers_up = rank_diff.get("climbers") or rank_diff.get("risers") or []
    movers_down = rank_diff.get("fallers") or rank_diff.get("drops") or []
    def _fmt_mover(m: Dict[str, Any], arrow: str) -> str:
        rd = m.get("rank_delta")
        sd = m.get("score_delta")
        pr = m.get("prev_rank")
        rk = m.get("rank")
        rd_s = f"{int(rd):+d}" if rd is not None else "n/a"
        sd_s = f"{float(sd):+.3f}" if sd is not None else "n/a"
        span = f" `#{pr}→#{rk}`," if pr is not None and rk is not None else ""
        return f"- {arrow} **{m.get('en') or m.get('title')}** ({span} `{rd_s}` rank, `{sd_s}` CQI)".replace("( `", "(`")

    if movers_up or movers_down:
        lines.append("")
        lines.append("#### Notable Rank Movers")
        for m in movers_up[:5]:
            lines.append(_fmt_mover(m, "▲"))
        for m in movers_down[:5]:
            lines.append(_fmt_mover(m, "▼"))

    w27_eval = _load_json(os.path.join(BASE_DIR, "public", "data", "winter_2027_eval_report.json"), {})
    w27_snap = _load_json(os.path.join(BASE_DIR, "data", "winter_2027_live_snapshot.json"), {})
    if (isinstance(w27_eval, dict) and w27_eval.get("sha256")) or (isinstance(w27_snap, dict) and w27_snap.get("tracked_titles")):
        lines.append("")
        lines.append("#### Winter 2027 Pre-Registered Tracker (t0 vs v2_t0)")
        if isinstance(w27_eval, dict) and w27_eval.get("sha256"):
            cps = ", ".join(f"{c.get('id')}={c.get('status')}" for c in (w27_eval.get("checkpoints") or []))
            lines.append(
                f"- Status: `{w27_eval.get('status')}` • t0: `{str(w27_eval.get('sha256'))[:12]}…` • "
                f"v2_t0: `{str(w27_eval.get('v2_sha256') or '')[:12]}…`"
                + (f" • Checkpoints: `{cps}`" if cps else "")
            )
            h2h = w27_eval.get("head_to_head")
            if isinstance(h2h, dict) and isinstance(h2h.get("t0"), dict) and isinstance(h2h.get("v2_t0"), dict):
                t0m, v2m = h2h["t0"], h2h["v2_t0"]
                lines.extend([
                    "",
                    "| Model | Matched | Spearman ρ | Kendall τ | RMSE | MAE | Top-K |",
                    "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
                    f"| `t0` (frozen) | {t0m.get('matched_titles', '—')} | {t0m.get('spearman_rho', '—')} | {t0m.get('kendall_tau', '—')} | {t0m.get('rmse', '—')} | {t0m.get('mae', '—')} | {(t0m.get('top_k') or {}).get('hits', '—')}/{(t0m.get('top_k') or {}).get('k', '—')} |",
                    f"| `v2_t0` (EB) | {v2m.get('matched_titles', '—')} | {v2m.get('spearman_rho', '—')} | {v2m.get('kendall_tau', '—')} | {v2m.get('rmse', '—')} | {v2m.get('mae', '—')} | {(v2m.get('top_k') or {}).get('hits', '—')}/{(v2m.get('top_k') or {}).get('k', '—')} |",
                    f"- **Head-to-head leader:** `{h2h.get('leader', '—')}`",
                ])
        if isinstance(w27_snap, dict) and w27_snap.get("tracked_titles"):
            lines.append(
                f"- Live snapshot: `{w27_snap.get('captured_at')}` • Tracked: `{w27_snap.get('tracked_titles')}` • "
                f"Rated: `{w27_snap.get('rated_titles', 0)}`"
            )
            pm = w27_snap.get("preview_metrics")
            if isinstance(pm, dict):
                lines.append(
                    f"- Live correlation preview: `t0 ρ={pm.get('t0_spearman')} (τ={pm.get('t0_kendall')})` vs "
                    f"`v2_t0 ρ={pm.get('v2_spearman')} (τ={pm.get('v2_kendall')})`"
                )

    adapt_t0 = _load_json(os.path.join(BASE_DIR, "public", "data", "adaptation_2027_predictions_t0.json"), {})
    if isinstance(adapt_t0, dict) and adapt_t0.get("sha256"):
        lines.append("")
        lines.append(
            f"- **Adaptation 2027 t0:** `{adapt_t0.get('matched_count', 0)}` matched • "
            f"`{str(adapt_t0.get('sha256'))[:12]}…` • status: `{adapt_t0.get('status')}`"
        )
    adapt_idx = _load_json(os.path.join(BASE_DIR, "public", "data", "studio_adaptation_index.json"), {})
    if isinstance(adapt_idx, dict) and adapt_idx.get("total_paired_works"):
        lines.append(f"- **Studio Adaptation Index:** `{adapt_idx['total_paired_works']}` unique anime pairs, global mean `Δ={adapt_idx.get('global_mean_delta_cqi')}`")
    decay_rep = _load_json(os.path.join(BASE_DIR, "public", "data", "rating_decay_report.json"), {})
    if isinstance(decay_rep, dict) and isinstance(decay_rep.get("oot_metrics"), dict):
        dm = decay_rep["oot_metrics"]
        lines.append(f"- **2Y Rating Decay (OOT):** `RMSE={dm.get('ridge_rmse')}` vs zero `{dm.get('zero_baseline_rmse')}`, `ρ={dm.get('ridge_spearman_rho')}`, metadata-only `ρ={dm.get('no_mean_rev_rho')}`")

    return "\n".join(lines) + "\n"


def main() -> None:
    md = build_summary()
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(md)
    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as sf:
            sf.write(md)
    print(md)


if __name__ == "__main__":
    main()
