"""
Polite, resumable fetcher for paired MAL sort=suggested vs sort=newest audit samples.

Writes:
  - data/mal_reviews_suggested_cache.json.gz  (strictly sort=suggested — zero collision with newest!)
  - data/mal_reviews_newest_cache.json.gz     (strictly sort=newest — only adds missing 2025-2026 keys)

Stops politely on HTTP 403/429/503 or challenge HTML markers (zero bypass).
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_mal_reviews_direct as mal_dir  # noqa: E402

SUGG_GZ = ROOT / "data" / "mal_reviews_suggested_cache.json.gz"
NEWEST_GZ = ROOT / "data" / "mal_reviews_newest_cache.json.gz"
CATALOG_PATH = ROOT / "public" / "data" / "catalog_index.json"

TARGET_2022_2024_24 = [
    "52299", "51019", "48736", "55701", "54857", "43608", "51179", "57334",
    "42310", "51009", "48316", "50602", "48895", "51535", "44511", "48583",
    "48549", "53887", "51096", "41467", "54856", "52588", "53998", "54492",
]


def _load_gz(path: Path) -> Dict[str, List[Dict[str, Any]]]:
    if not path.exists():
        return {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def _save_gz(path: Path, payload: Dict[str, List[Dict[str, Any]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".gz.tmp")
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.open(tmp, "wb", compresslevel=6) as f:
        f.write(raw)
    os.replace(tmp, path)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--delay", type=float, default=1.7)
    ap.add_argument("--jitter", type=float, default=0.5)
    ap.add_argument("--top-02y", type=int, default=20)
    args = ap.parse_args()

    sugg = _load_gz(SUGG_GZ)
    newest = _load_gz(NEWEST_GZ)
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    cat_map = {str(x.get("mal_id") or x.get("id") or ""): x for x in cat}

    # Queue A: sort=suggested for the 24 2022-2024 titles + any existing 3-5y / 0-2y titles missing suggested
    existing_35 = [
        mid for mid in newest
        if mid in cat_map and 2022 <= int(cat_map[mid].get("year") or 0) <= 2024
    ]
    existing_02 = [
        mid for mid in newest
        if mid in cat_map and int(cat_map[mid].get("year") or 0) >= 2025
    ]

    # Queue B: top 2025-2026 titles by members for BOTH newest & suggested
    cand_02 = [
        x for x in cat
        if int(x.get("year") or 0) in (2025, 2026) and str(x.get("mal_id") or "").isdigit()
    ]
    cand_02.sort(key=lambda r: -(int(r.get("members") or 0)))
    top_02_ids = [str(x["mal_id"]) for x in cand_02 if str(x["mal_id"]) not in newest][: args.top_02y]

    sugg_queue = []
    for mid in list(dict.fromkeys(TARGET_2022_2024_24 + existing_35 + existing_02 + top_02_ids)):
        if mid not in sugg:
            sugg_queue.append(mid)
    newest_queue = [mid for mid in top_02_ids if mid not in newest]

    print(f"Targets: sort=newest 0-2y={len(newest_queue)}, sort=suggested paired={len(sugg_queue)}")
    session = requests.Session()
    session.headers.update({"User-Agent": mal_dir.USER_AGENT})
    stopped = False

    def _run_batch(label: str, ids: List[str], sort_name: str, store: Dict[str, List[Dict[str, Any]]], out_path: Path) -> int:
        nonlocal stopped
        fetched = 0
        for idx, mid in enumerate(ids, 1):
            if stopped:
                break
            if idx > 1 or label == "suggested":
                mal_dir._sleep_polite(args.delay, args.jitter)
            revs, status = mal_dir.fetch_title_reviews(
                session, int(mid), pages=1, sort=sort_name, preliminary="on", delay=args.delay, jitter=args.jitter
            )
            title = str((cat_map.get(mid) or {}).get("en") or mid)[:34]
            if status in ("stop_blocked", "stop_challenge"):
                print(f"[{label} {idx}/{len(ids)}] {mid} {title}: {status} — halting cleanly!", flush=True)
                stopped = True
                break
            if status == "ok":
                store[mid] = revs
                fetched += 1
                print(f"[{label} {idx}/{len(ids)}] {mid} {title}: +{len(revs)}", flush=True)
            else:
                store[mid] = []
                print(f"[{label} {idx}/{len(ids)}] {mid} {title}: {status} (0)", flush=True)
            if idx % 10 == 0:
                _save_gz(out_path, store)
        _save_gz(out_path, store)
        return fetched

    try:
        n_new = _run_batch("newest", newest_queue, "newest", newest, NEWEST_GZ)
        n_sug = _run_batch("suggested", sugg_queue, "suggested", sugg, SUGG_GZ)
        print(f"[DONE] fetched newest={n_new} (total={len(newest)}), suggested={n_sug} (total={len(sugg)}), stopped={stopped}")
    finally:
        _save_gz(NEWEST_GZ, newest)
        _save_gz(SUGG_GZ, sugg)


if __name__ == "__main__":
    main()
