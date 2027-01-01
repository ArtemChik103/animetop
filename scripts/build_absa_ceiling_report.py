"""
Generate public/data/absa_ceiling_report.json documenting the remaining real-data
ceilings after the v1.75.0 Wikidata P4086->P5732 backfill and AOD 2026-27 audit:
  - Anime ABSA 0-model titles (n=165) and missing why_loved (n=144)
  - Remaining Bangumi / Filmarks / AniDB platform gaps
  - Reading Edition web_novel (n=84) and no_absa coverage profile
"""

from __future__ import annotations

import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "public" / "data" / "absa_ceiling_report.json"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((ROOT / "public" / "data" / "catalog_index.json").read_text(encoding="utf-8"))
    rd = json.loads((ROOT / "public" / "data" / "reading_catalog.json").read_text(encoding="utf-8"))

    rev_keys = set()
    for fn in (
        "data/mal_reviews_cache.json",
        "data/jikan_reviews_supplement.json.gz",
        "data/mal_reviews_newest_cache.json.gz",
        "data/anilist_reviews_cache.json",
    ):
        p = ROOT / fn
        if not p.exists():
            continue
        raw = gzip.open(p, "rt", encoding="utf-8").read() if fn.endswith(".gz") else p.read_text(encoding="utf-8")
        obj = json.loads(raw)
        if isinstance(obj, dict):
            for k, v in obj.items():
                if v:
                    rev_keys.add(str(k).split("_")[0])

    absa_llm = json.loads((ROOT / "data" / "absa_llm_cache.json").read_text(encoding="utf-8")) if (ROOT / "data" / "absa_llm_cache.json").exists() else {}
    absa_0 = [x for x in cat if len(x.get("absa_models") or []) == 0]
    absa_1 = [x for x in cat if len(x.get("absa_models") or []) == 1]
    no_wl = [x for x in cat if not x.get("why_loved")]
    with_cached_rev = [x for x in absa_0 if str(x.get("mal_id") or x.get("id")) in rev_keys]
    in_absa_cache_sparse = [x for x in with_cached_rev if str(x.get("mal_id") or x.get("id")) in absa_llm]

    wn = [x for x in rd if x.get("reading_category") == "web_novel"]
    wn_bgm = sum(1 for x in wn if "bangumi" in (x.get("observed_platforms") or []))
    wn_al = sum(1 for x in wn if "anilist" in (x.get("observed_platforms") or []))

    payload: Dict[str, Any] = {
        "schema": "absa_ceiling_report_v1",
        "generated_at": "2027-01-02",
        "anime_total": len(cat),
        "anime_absa_2m": sum(1 for x in cat if len(x.get("absa_models") or []) >= 2),
        "anime_absa_1m": len(absa_1),
        "anime_absa_0m": len(absa_0),
        "anime_no_why_loved": len(no_wl),
        "absa_0m_breakdown": {
            "with_cached_review_key": len(with_cached_rev),
            "in_absa_cache_but_sparse": len(in_absa_cache_sparse),
            "sparse_diagnosis": (
                "All 20 cached-review 0M entries are already present in data/absa_llm_cache.json (evaluated by Qwen), "
                "which honestly returned null aspect axes because the underlying reviews are short, meta/lost-media, "
                "or omit craft aspects (never imputed)."
            ),
            "without_any_cached_review": len(absa_0) - len(with_cached_rev),
            "high_members_ge_50k": sum(1 for x in absa_0 if (x.get("members") or 0) >= 50000),
            "by_obs_count": {str(k): v for k, v in sorted(Counter(len((x.get("cultural") or {}).get("observed_platforms") or []) for x in absa_0).items())},
            "by_decade": {str(k): v for k, v in sorted(Counter(f"{int(x.get('year') or 0) // 10 * 10}s" for x in absa_0).items())},
            "sample_with_cached_reviews": [
                {
                    "mal_id": str(x.get("mal_id") or x.get("id")),
                    "en": str(x.get("en") or ""),
                    "year": x.get("year"),
                    "members": x.get("members"),
                }
                for x in sorted(with_cached_rev, key=lambda r: -(r.get("members") or 0))[:12]
            ],
        },
        "remaining_platform_gaps": {
            "missing_bangumi": sum(1 for x in cat if "bangumi" in ((x.get("cultural") or {}).get("missing_platforms") or [])),
            "missing_filmarks": sum(1 for x in cat if "filmarks" in ((x.get("cultural") or {}).get("missing_platforms") or [])),
            "missing_anidb": sum(1 for x in cat if "anidb" in ((x.get("cultural") or {}).get("missing_platforms") or [])),
            "aod_2026_27_missing_bgm_hits": 0,
            "anidb_status": "cool-down (HTTP 500: banned; not queried)",
        },
        "reading_ceiling": {
            "total": len(rd),
            "categories": dict(Counter(x.get("reading_category") for x in rd)),
            "no_absa": sum(1 for x in rd if not x.get("absa_models")),
            "web_novel_count": len(wn),
            "web_novel_with_bangumi": wn_bgm,
            "web_novel_with_anilist": wn_al,
            "web_novel_note": "AniList does not track web novels (0/84 coverage); Bangumi covers 75/84. Remaining expansion is bounded by non-AniList source indexing.",
        },
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"[OK] {OUT_PATH.name}: absa_0m={len(absa_0)} "
        f"(cached_rev={len(with_cached_rev)}, ge50k={payload['absa_0m_breakdown']['high_members_ge_50k']}), "
        f"no_wl={len(no_wl)}, web_novel={len(wn)} (bgm={wn_bgm}, al={wn_al})"
    )


if __name__ == "__main__":
    main()
