"""
Generate 1200x630 OpenGraph JPEG cards into dist/og/ (never bloats git).
Uses Pillow with graceful font fallback for both Linux CI and Windows.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import sys
import threading
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(BASE_DIR, "dist")
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
POSTERS_DIR = os.path.join(BASE_DIR, "public", "posters")


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates: List[str] = []
    if bold:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _truncate(text: str, max_len: int) -> str:
    s = (text or "").strip()
    return s if len(s) <= max_len else s[: max_len - 1].rstrip() + "…"


def _format_type_label(ft: str) -> str:
    return {
        "tv_series": "TV",
        "tv_ongoing": "TV Ongoing",
        "long_running": "TV Long-Running",
        "movie_special": "Movie / Special",
        "ona_series": "ONA",
        "ona_ongoing": "ONA Ongoing",
    }.get((ft or "").strip().lower(), ft or "")


def _draw_poster_card(
    item: Dict[str, Any],
    out_path: str,
    f_badge: Any,
    f_title: Any,
    f_sub: Any,
    f_big: Any,
    f_lbl: Any,
    f_sm: Any,
) -> None:
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), (9, 13, 22))
    draw = ImageDraw.Draw(img)

    # Subtle layered dark gradient panels
    draw.rectangle([0, 0, w, h], fill=(9, 13, 22))
    draw.rounded_rectangle([32, 32, w - 32, h - 32], radius=28, fill=(15, 23, 42), outline=(30, 41, 59), width=2)
    draw.rounded_rectangle([58, 32, w - 58, 39], radius=3, fill=(99, 102, 241))

    # Poster on left
    px, py, pw, ph = 68, 76, 330, 478
    poster_rel = str(item.get("poster") or "")
    poster_file = ""
    if poster_rel.startswith("/posters/"):
        poster_file = os.path.join(POSTERS_DIR, poster_rel[len("/posters/") :])
    if poster_file and os.path.exists(poster_file):
        try:
            with Image.open(poster_file) as p_im:
                p_rgb = p_im.convert("RGB")
                # Center-crop resize to fill pw x ph
                src_ratio = p_rgb.width / max(1, p_rgb.height)
                dst_ratio = pw / ph
                if src_ratio > dst_ratio:
                    new_w = int(p_rgb.height * dst_ratio)
                    left = (p_rgb.width - new_w) // 2
                    p_rgb = p_rgb.crop((left, 0, left + new_w, p_rgb.height))
                else:
                    new_h = int(p_rgb.width / dst_ratio)
                    top = (p_rgb.height - new_h) // 2
                    p_rgb = p_rgb.crop((0, top, p_rgb.width, top + new_h))
                p_rgb = p_rgb.resize((pw, ph), Image.Resampling.LANCZOS)
                img.paste(p_rgb, (px, py))
                draw.rectangle([px, py, px + pw, py + ph], outline=(71, 85, 105), width=2)
        except Exception:
            draw.rounded_rectangle([px, py, px + pw, py + ph], radius=16, fill=(30, 41, 59))
    else:
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=16, fill=(30, 41, 59))

    # Right column content
    rx = 434
    brand_txt = "ANIMETOP  •  HONEST CQI"
    draw.text((rx, 76), brand_txt, font=f_badge, fill=(129, 140, 248))

    badges: List[tuple[str, tuple[int, int, int]]] = []
    if item.get("is_hidden_gem"):
        badges.append(("HIDDEN GEM", (16, 185, 129)))
    if item.get("is_donghua") or item.get("country") == "CN":
        badges.append(("DONGHUA", (244, 63, 94)))
    if badges:
        bx = w - 70
        for label, col in reversed(badges):
            tw = int(draw.textlength(label, font=f_badge)) + 24
            bx -= tw
            draw.rounded_rectangle([bx, 70, bx + tw, 102], radius=8, fill=(col[0] // 5, col[1] // 5, col[2] // 5), outline=col, width=1)
            draw.text((bx + 12, 76), label, font=f_badge, fill=col)
            bx -= 10

    en_title = _truncate(str(item.get("en") or "Anime"), 38)
    ru_title = _truncate(str(item.get("ru") or ""), 44)
    draw.text((rx, 122), en_title, font=f_title, fill=(248, 250, 252))
    if ru_title and ru_title != en_title:
        draw.text((rx, 178), ru_title, font=f_sub, fill=(148, 163, 184))

    meta_parts = [str(item.get("studio") or "Unknown")]
    if item.get("year"):
        meta_parts.append(str(item["year"]))
    if item.get("format_type"):
        meta_parts.append(_format_type_label(str(item["format_type"])))
    draw.text((rx, 218), _truncate("  •  ".join(meta_parts), 56), font=f_sm, fill=(100, 116, 139))

    # Metric boxes
    cqi_r = float(item["cqi_rank"]) if item.get("cqi_rank") is not None else float(item.get("cqi") or 0.0)
    mal = float(item.get("mal_score") or 0.0)
    delta = float(item["delta"]) if item.get("delta") is not None else (cqi_r - mal)
    g_rank = item.get("global_rank")

    boxes = [
        ("CQI RANK", f"{cqi_r:.2f}", (52, 211, 153), (6, 78, 59)),
        ("MAL SCORE", f"{mal:.2f}", (226, 232, 240), (30, 41, 59)),
        ("VS MAL", f"{delta:+.2f}", (52, 211, 153) if delta >= 0 else (251, 113, 133), (30, 41, 59)),
        ("ARCHIVE", f"#{g_rank}" if g_rank else "—", (165, 180, 252), (30, 27, 75)),
    ]
    bw, bh, gap = 162, 108, 16
    by = 266
    for idx, (lbl, val, fg, bg) in enumerate(boxes):
        x0 = rx + idx * (bw + gap)
        draw.rounded_rectangle([x0, by, x0 + bw, by + bh], radius=16, fill=bg, outline=(51, 65, 85), width=1)
        draw.text((x0 + 16, by + 16), lbl, font=f_lbl, fill=(148, 163, 184))
        draw.text((x0 + 16, by + 44), val, font=f_big, fill=fg)

    # 5D ABSA mini-bars
    asp = item.get("aspects") or {}
    dims = [("Plot", "plot"), ("Anim", "animation"), ("Sound", "sound"), ("Cast", "characters"), ("Pace", "pacing")]
    ay = 408
    draw.text((rx, ay - 22), "5-AXIS ABSA PROFILE", font=f_lbl, fill=(148, 163, 184))
    bar_w = 540
    for i, (label, key) in enumerate(dims):
        y0 = ay + 6 + i * 28
        raw_v = asp.get(key)
        val_f: Optional[float] = None
        if isinstance(raw_v, dict):
            raw_v = raw_v.get("score")
        if raw_v is not None:
            try:
                val_f = float(raw_v)
            except Exception:
                val_f = None
        draw.text((rx, y0 - 2), label, font=f_sm, fill=(203, 213, 225))
        bx0 = rx + 82
        draw.rounded_rectangle([bx0, y0 + 2, bx0 + bar_w, y0 + 16], radius=7, fill=(30, 41, 59))
        if val_f is not None:
            frac = max(0.05, min(1.0, (val_f - 4.0) / 6.0))
            col = (52, 211, 153) if val_f >= 8.5 else (99, 102, 241) if val_f >= 7.5 else (251, 191, 36)
            draw.rounded_rectangle([bx0, y0 + 2, bx0 + int(bar_w * frac), y0 + 16], radius=7, fill=col)
            draw.text((bx0 + bar_w + 14, y0 - 2), f"{val_f:.1f}", font=f_sm, fill=(241, 245, 249))
        else:
            draw.text((bx0 + bar_w + 14, y0 - 2), "—", font=f_sm, fill=(100, 116, 139))

    img.resize((840, 441), Image.Resampling.LANCZOS).save(out_path, "JPEG", quality=48, optimize=True, progressive=True, subsampling=2)


def _draw_reading_card(
    item: Dict[str, Any],
    out_path: str,
    poster_file: str,
    pkg_ver: str,
    f_badge: Any,
    f_title: Any,
    f_sub: Any,
    f_big: Any,
    f_lbl: Any,
    f_sm: Any,
) -> None:
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), (9, 13, 22))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, h], fill=(9, 13, 22))
    draw.rounded_rectangle([32, 32, w - 32, h - 32], radius=28, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    draw.rounded_rectangle([58, 32, w - 58, 39], radius=3, fill=(245, 158, 11))

    px, py, pw, ph = 68, 76, 330, 478
    if poster_file and os.path.exists(poster_file):
        try:
            with Image.open(poster_file) as p_im:
                p_rgb = p_im.convert("RGB")
                src_ratio = p_rgb.width / max(1, p_rgb.height)
                dst_ratio = pw / ph
                if src_ratio > dst_ratio:
                    new_w = int(p_rgb.height * dst_ratio)
                    left = (p_rgb.width - new_w) // 2
                    p_rgb = p_rgb.crop((left, 0, left + new_w, p_rgb.height))
                else:
                    new_h = int(p_rgb.width / dst_ratio)
                    top = (p_rgb.height - new_h) // 2
                    p_rgb = p_rgb.crop((0, top, p_rgb.width, top + new_h))
                p_rgb = p_rgb.resize((pw, ph), Image.Resampling.LANCZOS)
                img.paste(p_rgb, (px, py))
                draw.rectangle([px, py, px + pw, py + ph], outline=(71, 85, 105), width=2)
        except Exception:
            draw.rounded_rectangle([px, py, px + pw, py + ph], radius=16, fill=(30, 41, 59))
    else:
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=16, fill=(30, 41, 59))

    rx = 434
    cat_lbl = str(item.get("reading_category") or "manga").replace("_", " ").upper()
    draw.text((rx, 76), f"READING EDITION  •  {cat_lbl}", font=f_badge, fill=(251, 191, 36))
    en_title = _truncate(str(item.get("en") or "Title"), 36)
    ru_title = _truncate(str(item.get("ru") or ""), 44)
    draw.text((rx, 122), en_title, font=f_title, fill=(248, 250, 252))
    if ru_title and ru_title != en_title:
        draw.text((rx, 178), ru_title, font=f_sub, fill=(148, 163, 184))

    meta_parts = [str(item.get("country") or ""), str(item.get("status") or "")]
    if item.get("year"):
        meta_parts.append(str(item["year"]))
    if item.get("confidence_tier"):
        meta_parts.append(f"conf: {item['confidence_tier']}")
    draw.text((rx, 218), _truncate("  •  ".join(p for p in meta_parts if p), 56), font=f_sm, fill=(100, 116, 139))

    cqi_r = float(item["cqi_rank"]) if item.get("cqi_rank") is not None else float(item.get("cqi") or 0.0)
    ref_sc = float(item.get("ref_score") or 0.0)
    delta = float(item["delta_vs_ref"]) if item.get("delta_vs_ref") is not None else (cqi_r - ref_sc)
    g_rank = item.get("global_rank")
    boxes = [
        ("CQI RANK", f"{cqi_r:.2f}", (52, 211, 153), (6, 78, 59)),
        ("REF SCORE", f"{ref_sc:.2f}", (226, 232, 240), (30, 41, 59)),
        ("VS REF", f"{delta:+.2f}", (52, 211, 153) if delta >= 0 else (251, 113, 133), (30, 41, 59)),
        ("READING", f"#{g_rank}" if g_rank else "—", (251, 191, 36), (69, 26, 3)),
    ]
    bw, bh, gap, by = 162, 108, 16, 266
    for idx, (lbl, val, fg, bg) in enumerate(boxes):
        x0 = rx + idx * (bw + gap)
        draw.rounded_rectangle([x0, by, x0 + bw, by + bh], radius=16, fill=bg, outline=(51, 65, 85), width=1)
        draw.text((x0 + 16, by + 16), lbl, font=f_lbl, fill=(148, 163, 184))
        draw.text((x0 + 16, by + 44), val, font=f_big, fill=fg)

    plats = ", ".join(p.upper() for p in (item.get("observed_platforms") or []))
    draw.text((rx, 414), "OBSERVED PLATFORMS", font=f_lbl, fill=(148, 163, 184))
    draw.text((rx, 440), _truncate(plats or "—", 52), font=f_sub, fill=(226, 232, 240))
    adapt = item.get("anime_adaptation")
    if isinstance(adapt, dict) and adapt.get("cqi_rank") is not None:
        ad_d = float(item.get("adaptation_delta") or 0.0)
        draw.text(
            (rx, 502),
            _truncate(f"Anime: {adapt.get('en')} — CQI {float(adapt['cqi_rank']):.2f} (Δ {ad_d:+.2f})", 54),
            font=f_sm,
            fill=(56, 189, 248),
        )
    elif item.get("drop_rate") is not None:
        draw.text((rx, 502), f"Drop Rate: {float(item['drop_rate']) * 100:.1f}%", font=f_sm, fill=(203, 213, 225))
    img.resize((840, 441), Image.Resampling.LANCZOS).save(out_path, "JPEG", quality=48, optimize=True, progressive=True, subsampling=2)


def _draw_banner_card(title: str, subtitle: str, badge: str, stats: List[tuple[str, str]], out_path: str) -> None:
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), (9, 13, 22))
    draw = ImageDraw.Draw(img)
    f_badge = _load_font(20, bold=True)
    f_title = _load_font(54, bold=True)
    f_sub = _load_font(26, bold=False)
    f_big = _load_font(42, bold=True)
    f_lbl = _load_font(16, bold=True)

    draw.rounded_rectangle([32, 32, w - 32, h - 32], radius=28, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    draw.rounded_rectangle([58, 32, w - 58, 39], radius=3, fill=(99, 102, 241))
    draw.text((84, 96), badge, font=f_badge, fill=(52, 211, 153))
    draw.text((84, 152), title, font=f_title, fill=(248, 250, 252))
    draw.text((84, 244), subtitle, font=f_sub, fill=(148, 163, 184))

    bw, bh, gap = 240, 130, 24
    by = 368
    for i, (lbl, val) in enumerate(stats[:4]):
        x0 = 84 + i * (bw + gap)
        draw.rounded_rectangle([x0, by, x0 + bw, by + bh], radius=18, fill=(30, 41, 59), outline=(71, 85, 105), width=1)
        draw.text((x0 + 22, by + 24), lbl, font=f_lbl, fill=(148, 163, 184))
        draw.text((x0 + 22, by + 56), val, font=f_big, fill=(165, 180, 252))

    img.save(out_path, "JPEG", quality=72, optimize=True, progressive=True)


def _link_or_copy(src_p: str, dst_p: str) -> None:
    import shutil

    if os.path.exists(dst_p):
        os.remove(dst_p)
    try:
        os.link(src_p, dst_p)
    except OSError:
        shutil.copy2(src_p, dst_p)


def main() -> None:
    import hashlib

    if not os.path.isdir(DIST_DIR):
        print("dist/ not found, skipping OG card generation.")
        return
    og_dir = os.path.join(DIST_DIR, "og")
    cache_dir = os.path.join(BASE_DIR, ".astro", "og_cache")
    os.makedirs(og_dir, exist_ok=True)
    os.makedirs(cache_dir, exist_ok=True)
    catalog = json.load(open(CATALOG_PATH, encoding="utf-8"))

    pkg_ver = "1.17"
    pkg_path = os.path.join(BASE_DIR, "package.json")
    if os.path.exists(pkg_path):
        try:
            rv = str(json.load(open(pkg_path, encoding="utf-8")).get("version") or "1.17.0")
            pkg_ver = ".".join(rv.split(".")[:2])
        except Exception:
            pass
    manifest_path = os.path.join(BASE_DIR, "public", "data", "collections_manifest.json")
    coll_count = len(json.load(open(manifest_path, encoding="utf-8"))) if os.path.exists(manifest_path) else 33
    min_yr = min((int(x["year"]) for x in catalog if str(x.get("year") or "").isdigit()), default=1970)
    max_yr = max((int(x["year"]) for x in catalog if str(x.get("year") or "").isdigit()), default=2026)

    _draw_banner_card(
        "AnimeTop — Honest CQI",
        "Cross-platform anime audit: MAL • AniList • Bangumi • AniDB • Filmarks",
        f"HONEST CQI v{pkg_ver}  •  ZERO-DRIFT CALIBRATION",
        [
            ("TITLES", str(len(catalog))),
            ("PLATFORMS", "5"),
            ("COLLECTIONS", str(coll_count)),
            ("LIGHTHOUSE", "100 / 100"),
        ],
        os.path.join(og_dir, "home.jpg"),
    )
    _draw_banner_card(
        "Global Anime Catalog",
        "Multi-tag vibes, tropes, presets & cross-era search",
        "ANIMETOP  •  /CATALOG/",
        [
            ("TITLES", str(len(catalog))),
            ("ERAS", f"{min_yr}–{max_yr}"),
            ("COLLECTIONS", str(coll_count)),
            ("PRESETS", "4"),
        ],
        os.path.join(og_dir, "catalog.jpg"),
    )
    _draw_banner_card(
        "Anime Franchises Hub",
        "Watch orders, sequel funnel attrition & quality curves across seasons",
        "ANIMETOP  •  /FRANCHISES/",
        [
            ("FRANCHISES", "DAG"),
            ("FUNNEL", "BFS"),
            ("METRICS", "CQI & MAL"),
            ("API", "/api/v1/"),
        ],
        os.path.join(og_dir, "franchises.jpg"),
    )

    tl = threading.local()

    def _get_fonts() -> tuple[Any, Any, Any, Any, Any, Any]:
        cached_f = getattr(tl, "fonts", None)
        if cached_f is None:
            cached_f = (
                _load_font(16, bold=True),
                _load_font(38, bold=True),
                _load_font(22, bold=False),
                _load_font(36, bold=True),
                _load_font(13, bold=True),
                _load_font(16, bold=False),
            )
            tl.fonts = cached_f
        return cached_f

    # Incremental SHA-256 cached OG card generation (parallelized for cold rebuilds)
    cache_index_path = os.path.join(cache_dir, "index.json")
    try:
        cache_idx: Dict[str, str] = json.load(open(cache_index_path, encoding="utf-8")) if os.path.exists(cache_index_path) else {}
    except Exception:
        cache_idx = {}
    force_all = "--force" in sys.argv
    only_missing = "--missing" in sys.argv
    smoke_mode = os.environ.get("OG_SMOKE") == "1"
    new_idx: Dict[str, str] = {}
    todo_anime: List[tuple[Dict[str, Any], str, str]] = []
    reused = 0

    for it in catalog:
        mid = str(it.get("mal_id") or it.get("id") or "")
        if not mid:
            continue
        if smoke_mode and mid != "820":
            continue
        out = os.path.join(og_dir, f"{mid}.jpg")
        cached = os.path.join(cache_dir, f"{mid}.jpg")
        if only_missing and os.path.exists(out):
            continue
        poster_rel = str(it.get("poster") or "")
        p_sig = ""
        if poster_rel.startswith("/posters/"):
            pf = os.path.join(POSTERS_DIR, poster_rel[len("/posters/") :])
            if os.path.exists(pf):
                st = os.stat(pf)
                p_sig = f"{st.st_size}:{int(st.st_mtime)}"
        payload_sig = {
            "tpl": 4,
            "q": 48,
            "w": 840,
            "en": it.get("en"),
            "ru": it.get("ru"),
            "st": it.get("studio"),
            "yr": it.get("year"),
            "ft": it.get("format_type"),
            "cqi": it.get("cqi_rank") if it.get("cqi_rank") is not None else it.get("cqi"),
            "mal": it.get("mal_score"),
            "d": it.get("delta"),
            "gr": it.get("global_rank"),
            "hg": bool(it.get("is_hidden_gem")),
            "dn": bool(it.get("is_donghua")),
            "asp": it.get("aspects"),
            "psig": p_sig,
        }
        sig = hashlib.sha256(json.dumps(payload_sig, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:20]
        new_idx[mid] = sig
        if not force_all and cache_idx.get(mid) == sig and os.path.exists(cached):
            _link_or_copy(cached, out)
            reused += 1
            continue
        todo_anime.append((it, out, cached))

    def _render_anime_one(task: tuple[Dict[str, Any], str, str]) -> int:
        it_row, out_p, cached_p = task
        f_b, f_t, f_s, f_bg, f_l, f_sm_ = _get_fonts()
        it_copy = dict(it_row)
        it_copy["_pkg_ver"] = pkg_ver
        _draw_poster_card(it_copy, out_p, f_b, f_t, f_s, f_bg, f_l, f_sm_)
        _link_or_copy(out_p, cached_p)
        return 1

    workers = min(8, os.cpu_count() or 4)
    generated = 0
    if todo_anime:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            generated = sum(pool.map(_render_anime_one, todo_anime))
    if not smoke_mode:
        with open(cache_index_path + ".tmp", "w", encoding="utf-8") as cf:
            json.dump(new_idx, cf, separators=(",", ":"))
        os.replace(cache_index_path + ".tmp", cache_index_path)

    # Reading Edition OG cards (dist/og/reading.jpg + dist/og/reading/<id>.jpg)
    r_generated = 0
    r_reused = 0
    reading_path = os.path.join(BASE_DIR, "public", "data", "reading_catalog.json")
    reading_posters_dir = os.path.join(BASE_DIR, "public", "posters_reading")
    if os.path.exists(reading_path):
        reading_items = json.load(open(reading_path, encoding="utf-8"))
        r_og_dir = os.path.join(og_dir, "reading")
        r_cache_dir = os.path.join(cache_dir, "reading")
        os.makedirs(r_og_dir, exist_ok=True)
        os.makedirs(r_cache_dir, exist_ok=True)
        _draw_banner_card(
            "Reading Edition — Honest CQI",
            "Manga • Light Novels • Manhwa • Manhua • Web Novels",
            f"ANIMETOP READING  •  v{pkg_ver}",
            [
                ("TITLES", str(len(reading_items))),
                ("CATEGORIES", "5"),
                ("MULTI-PLAT", str(sum(1 for x in reading_items if len(x.get("observed_platforms") or []) >= 2))),
                ("ADAPTATIONS", str(sum(1 for x in reading_items if x.get("anime_adaptation")))),
            ],
            os.path.join(og_dir, "reading.jpg"),
        )
        r_idx_path = os.path.join(r_cache_dir, "index.json")
        try:
            r_cache_idx: Dict[str, str] = json.load(open(r_idx_path, encoding="utf-8")) if os.path.exists(r_idx_path) else {}
        except Exception:
            r_cache_idx = {}
        r_new_idx: Dict[str, str] = {}
        todo_reading: List[tuple[Dict[str, Any], str, str, str]] = []
        for rit in reading_items:
            if smoke_mode:
                break
            rid = str(rit.get("id") or "")
            if not rid:
                continue
            r_out = os.path.join(r_og_dir, f"{rid}.jpg")
            r_cached = os.path.join(r_cache_dir, f"{rid}.jpg")
            if only_missing and os.path.exists(r_out):
                continue
            rp_rel = str(rit.get("poster") or "")
            rp_file = os.path.join(reading_posters_dir, os.path.basename(rp_rel)) if rp_rel else ""
            rp_sig = ""
            if rp_file and os.path.exists(rp_file):
                st = os.stat(rp_file)
                rp_sig = f"{st.st_size}:{int(st.st_mtime)}"
            r_payload = {
                "tpl": 4,
                "q": 48,
                "w": 840,
                "en": rit.get("en"),
                "ru": rit.get("ru"),
                "cat": rit.get("reading_category"),
                "cqi": rit.get("cqi_rank") if rit.get("cqi_rank") is not None else rit.get("cqi"),
                "ref": rit.get("ref_score"),
                "d": rit.get("delta_vs_ref"),
                "gr": rit.get("global_rank"),
                "conf": rit.get("confidence_tier"),
                "psig": rp_sig,
            }
            rsig = hashlib.sha256(json.dumps(r_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:20]
            r_new_idx[rid] = rsig
            if not force_all and r_cache_idx.get(rid) == rsig and os.path.exists(r_cached):
                _link_or_copy(r_cached, r_out)
                r_reused += 1
                continue
            todo_reading.append((rit, r_out, r_cached, rp_file))

        def _render_reading_one(task: tuple[Dict[str, Any], str, str, str]) -> int:
            r_row, ro, rc, rpf = task
            f_b, f_t, f_s, f_bg, f_l, f_sm_ = _get_fonts()
            _draw_reading_card(r_row, ro, rpf, pkg_ver, f_b, f_t, f_s, f_bg, f_l, f_sm_)
            _link_or_copy(ro, rc)
            return 1

        if todo_reading:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                r_generated = sum(pool.map(_render_reading_one, todo_reading))
        if not smoke_mode:
            with open(r_idx_path + ".tmp", "w", encoding="utf-8") as cf:
                json.dump(r_new_idx, cf, separators=(",", ":"))
            os.replace(r_idx_path + ".tmp", r_idx_path)

    retro_path = os.path.join(BASE_DIR, "public", "data", "retro_2026_report.json")
    if os.path.exists(retro_path):
        try:
            r26 = json.load(open(retro_path, encoding="utf-8"))
            _draw_banner_card(
                "2026 Anime Year in Review",
                "Hype vs Honest CQI Across All Four 2026 Seasons",
                f"ANIMETOP ANNUAL AUDIT  •  v{pkg_ver}",
                [
                    ("TITLES", str(r26.get("total_year_titles", 100))),
                    ("AVG CQI", f"{float(r26.get('avg_cqi', 0)):.2f}"),
                    ("AVG MAL", f"{float(r26.get('avg_mal', 0)):.2f}"),
                    ("MEAN Δ", f"{float(r26.get('avg_delta', 0)):+.2f}"),
                ],
                os.path.join(og_dir, "retro-2026.jpg"),
            )
        except Exception:
            pass

    print(
        f"Generated {generated} anime OG cards ({reused} cached) + "
        f"{r_generated} reading OG cards ({r_reused} cached) + 5 section banners in dist/og/"
    )


if __name__ == "__main__":
    main()
