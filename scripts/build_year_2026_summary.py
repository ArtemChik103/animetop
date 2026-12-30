"""Generate docs/YEAR_2026_SUMMARY.md from the frozen 2026 Final Snapshot and retro_2026_report.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = ROOT / "docs" / "YEAR_2026_SUMMARY.md"


def _fmt_rows(items: List[Dict[str, Any]], limit: int = 10) -> List[str]:
    lines = [
        "| # | Title | Studio | Season | Honest CQI | Raw MAL | Δ (CQI−MAL) | East−West | Conf |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for i, x in enumerate(items[:limit], 1):
        en = str(x.get("en") or "").replace("|", "\\|")
        st = str(x.get("studio") or "—").replace("|", "\\|")
        se = str(x.get("season") or "—")
        cqi = float(x.get("cqi_rank") or 0.0)
        mal = float(x.get("mal_score") or 0.0)
        dlt = float(x.get("delta") or 0.0)
        ew = x.get("east_minus_west")
        ew_s = f"{float(ew):+.3f}" if ew is not None else "—"
        cf = str(x.get("confidence_tier") or "—")
        lines.append(f"| {i} | **{en}** | {st} | {se} | {cqi:.3f} | {mal:.2f} | {dlt:+.3f} | {ew_s} | `{cf}` |")
    return lines


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    snap = json.loads((PUB / "retro_2026_final_snapshot.json").read_text(encoding="utf-8"))
    retro = json.loads((PUB / "retro_2026_report.json").read_text(encoding="utf-8"))
    yr26 = json.loads((PUB / "collections" / "year_2026.json").read_text(encoding="utf-8"))
    by_id = {str(x.get("mal_id") or x.get("id")): x for x in yr26}

    top10_rows: List[str] = [
        "| # | Title | Studio | Honest CQI | Raw MAL | Δ (CQI−MAL) | Conf |",
        "| ---: | --- | --- | ---: | ---: | ---: | --- |",
    ]
    for r in snap.get("year_2026_top10") or []:
        mid = str(r.get("mal_id") or "")
        full = by_id.get(mid) or {}
        st = str(full.get("studio") or "—").replace("|", "\\|")
        en = str(r.get("en") or "").replace("|", "\\|")
        cqi_r = float(r["cqi_rank"])
        mal_s = float(r["mal_score"])
        dlt_rank = cqi_r - mal_s
        top10_rows.append(
            f"| {r['rank']} | **{en}** (`{mid}`) | {st} | {cqi_r:.3f} | "
            f"{mal_s:.2f} | {dlt_rank:+.3f} | `{r.get('confidence_tier') or '—'}` |"
        )

    season_rows = [
        "| Season | Titles | Avg CQI | Avg MAL | Avg Δ | High Conf | Top Overall | Top Newcomer |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for s in retro.get("seasons") or []:
        top_o = ((s.get("top_title") or {}).get("en") or "—").replace("|", "\\|")
        top_n = ((s.get("top_new_title") or {}).get("en") or "—").replace("|", "\\|")
        season_rows.append(
            f"| {s.get('label')} | {s.get('count')} | {float(s.get('avg_cqi') or 0):.3f} | "
            f"{float(s.get('avg_mal') or 0):.3f} | {float(s.get('avg_delta') or 0):+.3f} | "
            f"{float(s.get('high_conf_pct') or 0):.1f}% | **{top_o}** | **{top_n}** |"
        )

    lines: List[str] = [
        "# AnimeTop 2026 Year-End Summary (`retro_2026_final_snapshot_v1`)",
        "",
        "Auto-generated from [`public/data/retro_2026_final_snapshot.json`](../public/data/retro_2026_final_snapshot.json), "
        "[`public/data/retro_2026_report.json`](../public/data/retro_2026_report.json), and "
        "[`public/data/collections/year_2026.json`](../public/data/collections/year_2026.json).",
        "",
        f"- **Frozen Date:** `{snap['frozen_at']}`",
        f"- **Year 2026 Cohort Size:** `{snap['year_2026_count']}` titles (avg Honest CQI `{retro['avg_cqi']:.3f}` vs avg raw MAL `{retro['avg_mal']:.3f}`, mean Δ `{retro['avg_delta']:+.3f}`)",
        f"- **Snapshot SHA-256:** `{snap['snapshot_sha256']}`",
        f"- **Retro Report SHA-256:** `{snap['retro_report_sha256']}`",
        "- **Static API Mirror:** `/api/v1/retro-2026-final.json` · Web Showcase: `/retro-2026/` (`/en/retro-2026/`)",
        "",
        "## Top-10 Anime of 2026 (Frozen Final Snapshot)",
        "",
        *top10_rows,
        "",
        "## Seasonal Winners (2026)",
        "",
        *season_rows,
        "",
        "## Top-10 Newcomers of 2026 (Excluding Sequels & Long-Running)",
        "",
        *_fmt_rows(retro.get("top10_newcomers") or [], 10),
        "",
        "## Biggest Positive Lifts vs Raw MAL",
        "",
        *_fmt_rows(retro.get("biggest_risers_vs_mal") or [], 8),
        "",
        "## Biggest Drops / Overhyped Sequels vs Raw MAL",
        "",
        *_fmt_rows(retro.get("biggest_overhyped_vs_mal") or [], 8),
        "",
        "## East vs West Divergence Spotlights",
        "",
        "### East Favorites (highest `East − West`)",
        "",
        *_fmt_rows(retro.get("east_favorites") or [], 6),
        "",
        "### West Favorites (lowest `East − West`)",
        "",
        *_fmt_rows(retro.get("west_favorites") or [], 6),
        "",
        "---",
        "*Regenerate after any collection update with `python scripts/freeze_retro_2026_final.py && python scripts/build_year_2026_summary.py`.*",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Wrote {OUT.relative_to(ROOT)} ({len(lines)} lines, top1={snap['year_2026_top10'][0]['en']})")


if __name__ == "__main__":
    main()
