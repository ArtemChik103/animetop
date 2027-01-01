"""Deduplicate Filmarks cache entries sharing the exact same Filmarks URL (OVA/Special/Cour-2 collisions)."""

from __future__ import annotations

import json
import os
import pathlib
import sys
from collections import defaultdict

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
FM_PATH = BASE_DIR / "data" / "filmarks_cache.json"
COLL_DIR = BASE_DIR / "public" / "data" / "collections"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    fm = json.loads(FM_PATH.read_text(encoding="utf-8"))
    cat = {}
    for p in COLL_DIR.glob("*.json"):
        for x in json.loads(p.read_text(encoding="utf-8")):
            mid = str(x.get("mal_id") or x.get("id") or "")
            if mid and mid not in cat:
                cat[mid] = x

    by_url: dict[str, list[str]] = defaultdict(list)
    for k, v in fm.items():
        if isinstance(v, dict) and v.get("url"):
            by_url[str(v["url"]).strip().rstrip("/")].append(str(k))

    dups = {u: ks for u, ks in by_url.items() if len(ks) > 1}
    print(f"Found {len(dups)} duplicate Filmarks URLs:")
    removed = 0

    def _score_key(mid: str) -> tuple[int, int, int, int, int, int]:
        x = cat.get(mid) or {}
        en = str(x.get("en") or "").lower()
        fmt = str(x.get("format_type") or x.get("category") or "").lower()
        bad_tokens = (
            "special", "ova", "oad", "recap", "cour", "part 2", "x bridge",
            "honeycomb", "runaway", "ghost girl", "lala", "bento", "live house",
            "hana no miyako", "x2 the second", "ketsu", "ten ",
            "secret place", "episode 0", "prologue", "zenyasai", "tokubetsu",
        )
        is_sp = int(any(w in en for w in bad_tokens) or fmt in ("ova", "special"))
        mem_neg = -int(x.get("members") or 0)
        is_seq = int(bool((x.get("sequel_info") or {}).get("is_sequel")))
        yr = int(x.get("year") or 9999) if str(x.get("year") or "").isdigit() else 9999
        return (is_sp, mem_neg // 25000, is_seq, yr, len(en), int(mid) if mid.isdigit() else 999999)

    for u, ks in sorted(dups.items()):
        ks_sorted = sorted(ks, key=_score_key)
        keep, drop = ks_sorted[0], ks_sorted[1:]
        keep_en = (cat.get(keep) or {}).get("en", "?")
        drop_info = [(d, (cat.get(d) or {}).get("en", "?")) for d in drop]
        print(f"  {u}: keep={keep} ({keep_en}) | drop={drop_info}")
        for d in drop:
            del fm[d]
            removed += 1

    tmp = FM_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(fm, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, FM_PATH)
    valid = sum(1 for v in fm.values() if isinstance(v, dict) and float(v.get("score") or 0) > 0)
    print(f"Cleaned {removed} duplicate Filmarks entries. Valid={valid}/{len(fm)}")


if __name__ == "__main__":
    main()
