"""
Targeted safe backfill for 2020s low-confidence anime (71 titles = 35% of all low-conf items).

Reuses strict dict-schema AniList tags, year-verified Bangumi exact matching (abs(year-diff)<=1,
bangumi_id key), Shikimori RU batch, and bounded direct-MAL sort=newest reviews/reactions with
automatic gzip sync to jikan_reviews_supplement.json.gz and mal_reviews_newest_cache.json.gz.
Never touches AniDB.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))
from backfill_priority_gaps import (  # noqa: E402
    AL_TAGS_CACHE,
    BGM_CACHE,
    RU_CACHE,
    _fetch_anilist_tags,
    _fetch_bgm_exact,
    _fetch_shiki_batch,
)

CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"


def _sync_gz_and_newest() -> None:
    raw_supp = BASE_DIR / "data" / "jikan_reviews_supplement.json"
    gz_supp = BASE_DIR / "data" / "jikan_reviews_supplement.json.gz"
    if not raw_supp.exists():
        return
    data = json.loads(raw_supp.read_text(encoding="utf-8"))
    tmp_gz = str(gz_supp) + ".tmp"
    with gzip.open(tmp_gz, "wt", encoding="utf-8", compresslevel=6) as gf:
        gf.write(json.dumps(data, ensure_ascii=False))
    os.replace(tmp_gz, gz_supp)
    raw_supp.unlink()
    print(f"[OK] Re-gzipped {gz_supp.name} ({len(data)} keys)", flush=True)

    newest_gz = BASE_DIR / "data" / "mal_reviews_newest_cache.json.gz"
    if newest_gz.exists():
        with gzip.open(newest_gz, "rt", encoding="utf-8") as nf:
            newest_data = json.load(nf)
        synced = 0
        for k, v in data.items():
            if (
                isinstance(v, list)
                and len(v) == 20
                and k not in newest_data
                and all(isinstance(r, dict) and r.get("sort") == "newest" for r in v)
            ):
                newest_data[k] = v
                synced += 1
        if synced:
            tmp_nw = str(newest_gz) + ".tmp"
            with gzip.open(tmp_nw, "wt", encoding="utf-8", compresslevel=6) as nf:
                nf.write(json.dumps(newest_data, ensure_ascii=False))
            os.replace(tmp_nw, newest_gz)
            print(f"[OK] Synced {synced} capped sort=newest key(s) into {newest_gz.name}", flush=True)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--rx-limit", type=int, default=20)
    ap.add_argument("--bgm-limit", type=int, default=25)
    args = ap.parse_args()

    cat: List[Dict[str, Any]] = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    low_2020s = [
        x for x in cat if x.get("confidence_tier") == "low" and int(x.get("year") or 0) >= 2020
    ]
    low_2020s.sort(key=lambda x: -int(x.get("members") or 0))
    print(f"2020s low-confidence targets: {len(low_2020s)}", flush=True)

    ru_cache = json.loads(RU_CACHE.read_text(encoding="utf-8")) if RU_CACHE.exists() else {}
    tags_cache = json.loads(AL_TAGS_CACHE.read_text(encoding="utf-8")) if AL_TAGS_CACHE.exists() else {}
    bgm_cache = json.loads(BGM_CACHE.read_text(encoding="utf-8")) if BGM_CACHE.exists() else {}

    real_mids = [str(x["mal_id"]) for x in low_2020s if str(x.get("mal_id", "")).isdigit() and int(x["mal_id"]) < 1_000_000]
    ru_add = _fetch_shiki_batch(real_mids, ru_cache)

    tag_mids = [str(x["mal_id"]) for x in low_2020s if not x.get("tags_top") and str(x.get("mal_id", "")).isdigit() and int(x["mal_id"]) < 1_000_000]
    tags_add = _fetch_anilist_tags(tag_mids, tags_cache)

    bgm_gaps = [
        {
            "mal_id": str(x["mal_id"]),
            "en": x.get("en"),
            "year": int(x.get("year") or 0),
            "missing_east": ["bangumi"],
        }
        for x in low_2020s
        if (x.get("cultural") or {}).get("bangumi") is None
    ][: args.bgm_limit]
    bgm_add = _fetch_bgm_exact(bgm_gaps, bgm_cache)
    print(f"[OK] 2020s low-conf metadata: ru=+{ru_add}, tags=+{tags_add}, bgm=+{bgm_add}", flush=True)

    rx_mids = [
        str(x["mal_id"])
        for x in low_2020s
        if not x.get("mal_reactions") and str(x.get("mal_id", "")).isdigit() and int(x["mal_id"]) < 1_000_000
    ][: args.rx_limit]
    if rx_mids:
        print(f"Checking direct MAL sort=newest reviews for {len(rx_mids)} 2020s low-conf titles...", flush=True)
        subprocess.run(
            [
                sys.executable,
                "-u",
                str(BASE_DIR / "scripts" / "fetch_mal_reviews_direct.py"),
                "--mode", "ids",
                "--ids", ",".join(rx_mids),
                "--pages", "1",
                "--sort", "newest",
                "--delay", "1.2",
                "--jitter", "0.35",
            ],
            check=False,
        )
        _sync_gz_and_newest()


if __name__ == "__main__":
    main()
