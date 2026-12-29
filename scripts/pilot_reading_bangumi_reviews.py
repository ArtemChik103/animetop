"""
Polite, bounded pilot probing Bangumi (api.bgm.tv / bgm.tv) for real reader comments
on Reading Edition `manhua` and `web_novel` entries that lack MAL/AniList review text
but already carry a verified `bgm_id` in `data/reading_raw_cache.json["bangumi"]`.

Rules:
- Strictly read-only, zero synthetic comments, zero CAPTCHA/block/auth evasion.
- Stops immediately on HTTP 403 or 429.
- Writes findings to `data/reading_bangumi_reviews_pilot.json` without mutating rankings.
"""

from __future__ import annotations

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
READING_PATH = ROOT / "public" / "data" / "reading_catalog.json"
RAW_CACHE_PATH = ROOT / "data" / "reading_raw_cache.json"
OUT_PATH = ROOT / "data" / "reading_bangumi_reviews_pilot.json"

UA = "AnimeTop/1.47 (+https://github.com/ArtemChik103/animetop)"


def _get_json(url: str) -> tuple[int, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as he:
        return he.code, None
    except Exception:
        return 0, None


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


def _parse_bgm_comments(html: str) -> List[Dict[str, Any]]:
    """Extracts public short-comment entries from a bgm.tv subject comments page."""
    if not html or "comment_box" not in html:
        return []
    box_idx = html.find('id="comment_box"')
    body = html[box_idx:] if box_idx >= 0 else html
    out: List[Dict[str, Any]] = []
    # Split cleanly on item boundaries (nested divs inside actions_container break non-greedy regex).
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
        out.append({"score": score, "text": txt[:500]})
        if len(out) >= 15:
            break
    return out


def _parse_bgm_reviews(html: str) -> List[Dict[str, Any]]:
    """Checks whether public long-form reviews exist on bgm.tv/subject/<id>/reviews."""
    if not html:
        return []
    out: List[Dict[str, Any]] = []
    for m in re.finditer(r'<a href="/blog/(\d+)"[^>]*class="l"[^>]*>(.*?)</a>', html, re.S):
        title = unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if title:
            out.append({"blog_id": int(m.group(1)), "title": title[:160]})
        if len(out) >= 10:
            break
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    rc = json.loads(READING_PATH.read_text(encoding="utf-8"))
    raw = json.loads(RAW_CACHE_PATH.read_text(encoding="utf-8"))
    bgm_map = raw.get("bangumi") or {}

    targets: List[Dict[str, Any]] = []
    for r in rc:
        cat = r.get("reading_category")
        if cat not in ("manhua", "web_novel"):
            continue
        if r.get("aspects") or r.get("why_loved"):
            continue
        aid = str(r.get("anilist_id") or r["id"])
        ent = bgm_map.get(aid)
        if isinstance(ent, dict) and ent.get("bgm_id"):
            targets.append(
                {
                    "id": str(r["id"]),
                    "anilist_id": aid,
                    "bgm_id": int(ent["bgm_id"]),
                    "cat": cat,
                    "en": str(r.get("en") or "")[:80],
                }
            )

    print(f"Pilot targets (missing ABSA + real bgm_id): {len(targets)}", flush=True)
    # First probe 1 subject via official API v0 (to record metadata/comment availability)
    stopped_reason = ""
    api_probe: Dict[str, Any] = {}
    results: List[Dict[str, Any]] = []
    with_comments = 0
    with_reviews = 0
    total_comments = 0
    total_reviews = 0

    for idx, t in enumerate(targets):
        bid = t["bgm_id"]
        if idx == 0:
            st_api, api_data = _get_json(f"https://api.bgm.tv/v0/subjects/{bid}")
            api_probe = {
                "bgm_id": bid,
                "status": st_api,
                "has_summary": bool(isinstance(api_data, dict) and api_data.get("summary")),
                "has_comments_field": bool(isinstance(api_data, dict) and ("comments" in api_data or "blog" in api_data)),
                "rating_total": ((api_data or {}).get("rating") or {}).get("total") if isinstance(api_data, dict) else None,
            }
            if st_api in (403, 429):
                stopped_reason = f"api_http_{st_api}"
                break
            time.sleep(0.9 + random.uniform(0.1, 0.35))

        st_c, html_c = _get_html(f"https://bgm.tv/subject/{bid}/comments")
        if st_c in (403, 429):
            stopped_reason = f"comments_http_{st_c}_at_{idx}"
            print(f"[STOP] HTTP {st_c} on bgm.tv/subject/{bid}/comments at {idx+1}/{len(targets)}", flush=True)
            break
        if "cf-challenge" in html_c.lower() or "turnstile" in html_c.lower() or "captcha" in html_c.lower():
            stopped_reason = f"challenge_detected_at_{idx}"
            print(f"[STOP] Anti-bot challenge detected at {idx+1}/{len(targets)}", flush=True)
            break

        comments = _parse_bgm_comments(html_c) if st_c == 200 else []
        time.sleep(0.9 + random.uniform(0.1, 0.35))

        st_r, html_r = _get_html(f"https://bgm.tv/subject/{bid}/reviews")
        if st_r in (403, 429):
            stopped_reason = f"reviews_http_{st_r}_at_{idx}"
            print(f"[STOP] HTTP {st_r} on bgm.tv/subject/{bid}/reviews at {idx+1}/{len(targets)}", flush=True)
            break
        if "cf-challenge" in html_r.lower() or "turnstile" in html_r.lower() or "captcha" in html_r.lower():
            stopped_reason = f"challenge_reviews_at_{idx}"
            print(f"[STOP] Anti-bot challenge on reviews at {idx+1}/{len(targets)}", flush=True)
            break

        reviews = _parse_bgm_reviews(html_r) if st_r == 200 else []
        if comments:
            with_comments += 1
            total_comments += len(comments)
        if reviews:
            with_reviews += 1
            total_reviews += len(reviews)

        results.append(
            {
                **t,
                "comments_status": st_c,
                "comments_count": len(comments),
                "reviews_status": st_r,
                "reviews_count": len(reviews),
                "comments_sample": comments[:5],
                "reviews_sample": reviews[:3],
            }
        )
        print(f"  [{idx+1}/{len(targets)}] bgm={bid} ({t['cat']}) c={len(comments)} (HTTP {st_c}) r={len(reviews)} (HTTP {st_r}) — {t['en'][:32]}", flush=True)
        time.sleep(0.9 + random.uniform(0.1, 0.4))

    summary = {
        "targets_total": len(targets),
        "checked": len(results),
        "stopped_reason": stopped_reason or "completed",
        "api_probe": api_probe,
        "titles_with_comments": with_comments,
        "titles_with_reviews": with_reviews,
        "titles_with_any_text": sum(1 for r in results if r["comments_count"] > 0 or r["reviews_count"] > 0),
        "total_comments_sampled": total_comments,
        "total_reviews_sampled": total_reviews,
        "by_category": {
            c: {
                "checked": sum(1 for r in results if r["cat"] == c),
                "with_comments": sum(1 for r in results if r["cat"] == c and r["comments_count"] > 0),
                "with_reviews": sum(1 for r in results if r["cat"] == c and r["reviews_count"] > 0),
            }
            for c in ("manhua", "web_novel")
        },
        "items": results,
    }
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(OUT_PATH)
    print(f"[DONE] checked={len(results)}/{len(targets)} any_text={summary['titles_with_any_text']} c={with_comments} r={with_reviews} stop={summary['stopped_reason']}", flush=True)


if __name__ == "__main__":
    main()
