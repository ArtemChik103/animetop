"""
Cross-format calibration & bootstrap 95% CI audit for Reading Edition (JP / KR / CN):
manga, light_novel, manhwa, manhua, web_novel.

Computes exact observed platform gaps (AniList - Bangumi, AniList - Shikimori,
AniList - MangaDex), multi-platform coverage, confidence distribution, and
Reading -> Anime adaptation delta per format with deterministic 2,000x percentile bootstrap CIs.

Writes public/data/reading_format_calibration_report.json.
"""

from __future__ import annotations

import datetime
import json
import math
import os
import random
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
OUT_PATH = ROOT / "public" / "data" / "reading_format_calibration_report.json"

FORMAT_ORDER = ["manga", "light_novel", "manhwa", "manhua", "web_novel"]
ORIGIN_MAP = {
    "manga": "JP",
    "light_novel": "JP",
    "manhwa": "KR",
    "manhua": "CN",
    "web_novel": "Multi (JP/KR/CN)",
}


def _mean(xs: List[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _std(xs: List[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((v - m) ** 2 for v in xs) / (len(xs) - 1))


def _stat_ci(xs: List[float], n_boot: int = 2000, seed: int = 20261231) -> Dict[str, Any]:
    if not xs:
        return {"n": 0, "mean": None, "std": None, "ci95": None}
    rng = random.Random(seed)
    n = len(xs)
    m = _mean(xs)
    if n < 3:
        return {"n": n, "mean": round(m, 4), "std": round(_std(xs), 4), "ci95": [round(m, 4), round(m, 4)]}
    boots = sorted(_mean([xs[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    return {
        "n": n,
        "mean": round(m, 4),
        "std": round(_std(xs), 4),
        "ci95": [round(boots[int(0.025 * n_boot)], 4), round(boots[int(0.975 * n_boot)], 4)],
    }


def _plat_score(item: Dict[str, Any], key: str) -> float | None:
    p = (item.get("platforms") or {}).get(key)
    if isinstance(p, dict):
        sc = p.get("score")
        if sc is not None and 0.5 <= float(sc) <= 10.0:
            return float(sc)
    return None


def main() -> None:
    items: List[Dict[str, Any]] = json.loads(RC_PATH.read_text(encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    all_al_bgm: List[float] = []
    all_adapt: List[float] = []

    for idx, fmt in enumerate(FORMAT_ORDER):
        group = [x for x in items if str(x.get("reading_category")) == fmt]
        al_bgm: List[float] = []
        al_shiki: List[float] = []
        al_mdex: List[float] = []
        adapt: List[float] = []
        cqi_vals: List[float] = []
        for x in group:
            al = _plat_score(x, "anilist")
            bgm = _plat_score(x, "bangumi")
            shiki = _plat_score(x, "shikimori")
            mdex = _plat_score(x, "mangadex")
            if al is not None and bgm is not None:
                al_bgm.append(al - bgm)
                all_al_bgm.append(al - bgm)
            if al is not None and shiki is not None:
                al_shiki.append(al - shiki)
            if al is not None and mdex is not None:
                al_mdex.append(al - mdex)
            cqi_sc = x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi")
            if cqi_sc is not None:
                cqi_vals.append(float(cqi_sc))
            ad = x.get("adaptation_delta")
            if ad is None and isinstance(x.get("anime_adaptation"), dict):
                ad = x["anime_adaptation"].get("adaptation_delta")
            if ad is not None:
                adapt.append(float(ad))
                all_adapt.append(float(ad))

        obs_lens = [len(x.get("observed_platforms") or []) for x in group]
        conf_counts = {
            t: sum(1 for x in group if str(x.get("confidence_tier") or "") == t)
            for t in ("high", "medium", "low")
        }
        rows.append({
            "format": fmt,
            "origin": ORIGIN_MAP.get(fmt, "Other"),
            "n": len(group),
            "multi_platform_pct": round(100.0 * sum(1 for ln in obs_lens if ln >= 2) / max(1, len(group)), 1),
            "avg_observed_platforms": round(_mean([float(ln) for ln in obs_lens]), 2),
            "conf_counts": conf_counts,
            "cqi_mean": round(_mean(cqi_vals), 3),
            "al_minus_bgm": _stat_ci(al_bgm, seed=1000 + idx * 10),
            "al_minus_shiki": _stat_ci(al_shiki, seed=2000 + idx * 10),
            "al_minus_mdex": _stat_ci(al_mdex, seed=3000 + idx * 10),
            "adaptation_delta": _stat_ci(adapt, seed=4000 + idx * 10),
        })

    out = {
        "schema": "reading_format_calibration_v1",
        "generated_at": datetime.date.today().isoformat(),
        "n_boot": 2000,
        "total_titles": len(items),
        "overall_al_minus_bgm": _stat_ci(all_al_bgm, seed=9001),
        "overall_adaptation_delta": _stat_ci(all_adapt, seed=9002),
        "formats": rows,
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, OUT_PATH)

    print(f"[OK] Reading Format Calibration: total={len(items)}, overall AL-BGM={out['overall_al_minus_bgm']['mean']} {out['overall_al_minus_bgm']['ci95']}")
    for r in rows:
        ab = r["al_minus_bgm"]
        ad = r["adaptation_delta"]
        print(f"  {r['format']:12s} ({r['origin']:4s}) n={r['n']:3d} multi={r['multi_platform_pct']:5.1f}% low={r['conf_counts']['low']:2d} | AL-BGM={ab['mean']} (n={ab['n']}) | adapt={ad['mean']} (n={ad['n']})")


if __name__ == "__main__":
    main()
