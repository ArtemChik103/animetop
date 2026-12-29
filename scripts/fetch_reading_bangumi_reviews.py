"""
Polite, resumable fetcher for real Bangumi reader comments (and review titles)
for Reading Edition entries that lack MAL/AniList reviews but carry a deduplicated
`bgm_id` in `data/reading_raw_cache.json["bangumi"]`.

Rules:
- Strictly read-only, zero synthetic comments, zero CAPTCHA/auth/block evasion.
- Stops cleanly on HTTP 403, 429, or anti-bot challenge.
- Saves compressed cache to `data/reading_bangumi_reviews.json.gz`.
"""

from __future__ import annotations

import argparse
import gzip
import json
import random
import re
import sys
import time
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
RC_PATH = ROOT / "public" / "data" / "reading_catalog.json"
RAW_PATH = ROOT / "data" / "reading_raw_cache.json"
OUT_GZ = ROOT / "data" / "reading_bangumi_reviews.json.gz"

UA = "AnimeTop/1.48 (+https://github.com/ArtemChik103/animetop)"


def _get_html(url: str) -> tuple[int, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.7",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as he:
        return he.code, ""
    except Exception:
        return 0, ""


def _parse_bgm_comments(html: str, limit: int = 20) -> List[Dict[str, Any]]:
    if not html or "comment_box" not in html:
        return []
    box_idx = html.find('id="comment_box"')
    body = html[box_idx:] if box_idx >= 0 else html
    out: List[Dict[str, Any]] = []
    for block in body.split('<div class="item clearit"')[1:]:
        score_m = re.search(r'class="starlight stars(\d+)"', block)
        score = int(score_m.group(1)) if score_m else None
        text_m = re.search(r'<p class="comment"[^>]*>(.*?)</p>', block, re.S)
        if not text_m:
            continue
        txt = unescape(re.sub(r"<[^>]+>", " ", text_m.group(1)))
        txt = re.sub(r"\s+", " ", txt).strip()
        if len(txt) < 12:
            continue
        out.append({"score": score, "body": txt[:600], "source": "bangumi_comment"})
        if len(out) >= limit:
            break
    return out


def _load_cache() -> Dict[str, Any]:
    if not OUT_GZ.exists():
        return {}
    try:
        with gzip.open(OUT_GZ, "rt", encoding="utf-8") as gf:
            return json.load(gf)
    except Exception:
        return {}


def _save_cache(cache: Dict[str, Any]) -> None:
    tmp = Path(str(OUT_GZ) + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as gf:
        json.dump(cache, gf, ensure_ascii=False, separators=(",", ":"))
    tmp.replace(OUT_GZ)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--missing-only", action="store_true", default=True)
    args = ap.parse_args()

    rc = json.loads(RC_PATH.read_text(encoding="utf-8"))
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    bgm = raw.get("bangumi") or {}
    cache = _load_cache()

    targets: List[Dict[str, Any]] = []
    for r in rc:
        if args.missing_only and (r.get("aspects") or r.get("why_loved")):
            continue
        rid = str(r["id"])
        aid = str(r.get("anilist_id") or rid)
        ent = bgm.get(aid) or bgm.get(rid)
        if not isinstance(ent, dict) or not ent.get("bgm_id"):
            continue
        if rid in cache:
            continue
        targets.append({"id": rid, "bgm_id": int(ent["bgm_id"]), "cat": r.get("reading_category"), "en": str(r.get("en") or "")[:60]})

    targets = targets[: args.limit]
    print(f"Fetching Bangumi Reading comments: cached={len(cache)}, todo={len(targets)}", flush=True)
    fetched = 0
    with_text = 0
    stopped = ""
    for idx, t in enumerate(targets):
        bid = t["bgm_id"]
        st, html = _get_html(f"https://bgm.tv/subject/{bid}/comments")
        if st in (403, 429):
            stopped = f"http_{st}_at_{idx}"
            print(f"[STOP] {stopped} (bgm={bid})", flush=True)
            break
        if "cf-challenge" in html.lower() or "turnstile" in html.lower() or "captcha" in html.lower():
            stopped = f"challenge_at_{idx}"
            print(f"[STOP] {stopped} (bgm={bid})", flush=True)
            break
        comments = _parse_bgm_comments(html) if st == 200 else []
        cache[t["id"]] = {
            "bgm_id": bid,
            "cat": t["cat"],
            "status": st,
            "comments": comments,
        }
        fetched += 1
        if comments:
            with_text += 1
        if fetched % 10 == 0 or fetched == len(targets):
            _save_cache(cache)
        print(f"  [{idx+1}/{len(targets)}] {t['id']} ({t['cat']}) bgm={bid}: {len(comments)} comments (HTTP {st}) — {t['en'][:32]}", flush=True)
        if idx + 1 < len(targets):
            time.sleep(0.95 + random.uniform(0.15, 0.45))

    _save_cache(cache)
    print(f"[DONE] fetched={fetched}, with_text={with_text}, total_cached={len(cache)}, stop={stopped or 'completed'}", flush=True)


if __name__ == "__main__":
    main()
