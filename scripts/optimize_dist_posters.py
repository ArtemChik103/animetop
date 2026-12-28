"""
Link active dist/posters/*.webp straight from committed public/posters/*.webp (zero re-encoding).
Falls back to SHA-256 cached Pillow WebP encoding if any unconverted .jpg poster exists.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path


def _link_or_copy(src_p: str, dst_p: str) -> None:
    if os.path.exists(dst_p):
        os.remove(dst_p)
    try:
        os.link(src_p, dst_p)
    except OSError:
        shutil.copy2(src_p, dst_p)


def main() -> None:
    if len(sys.argv) < 6:
        raise SystemExit(
            "Usage: optimize_dist_posters.py <dist_dir> <src_posters_dir> <cache_dir> <base_prefix> <used_json>"
        )
    dist_dir, src_dir, cache_dir, base_pref, used_json = sys.argv[1:6]
    poster_prefix = f"{base_pref}/posters/"
    used = json.load(open(used_json, encoding="utf-8"))

    os.makedirs(os.path.join(dist_dir, "posters"), exist_ok=True)
    dist_posters_dir = os.path.join(dist_dir, "posters")

    def _prep_one(fname: str) -> tuple[str | None, int, bool]:
        stem, ext = os.path.splitext(fname)
        webp_src = os.path.join(src_dir, stem + ".webp")
        raw_src = webp_src if os.path.exists(webp_src) else os.path.join(src_dir, fname)
        if not os.path.exists(raw_src):
            return (None, 0, False)
        if ext.lower() not in (".jpg", ".webp") and not os.path.exists(webp_src):
            _link_or_copy(raw_src, os.path.join(dist_posters_dir, fname))
            return (None, 1, False)
        # Emit compact w<=320 q=72 WebP into dist/posters/ (cached by content SHA-256),
        # leaving full-resolution public/posters/ untouched.
        from PIL import Image

        os.makedirs(cache_dir, exist_ok=True)
        out = os.path.join(dist_posters_dir, stem + ".webp")
        try:
            data = Path(raw_src).read_bytes()
            h = hashlib.sha256(data).hexdigest()[:16]
            cached = os.path.join(cache_dir, f"{stem}_{h}_w320q72.webp")
            if os.path.exists(cached):
                _link_or_copy(cached, out)
                return (stem, 1, ext.lower() == ".jpg")
            with Image.open(raw_src) as im:
                rgb = im.convert("RGB")
                if rgb.width > 320:
                    nh = max(1, round(rgb.height * (320.0 / rgb.width)))
                    rgb = rgb.resize((320, nh), Image.Resampling.LANCZOS)
                rgb.save(out, "WEBP", quality=72, method=4)
            _link_or_copy(out, cached)
            return (stem, 0, ext.lower() == ".jpg")
        except Exception as exc:
            print(f"WARN: WebP optimization failed for {raw_src}: {exc}")
            _link_or_copy(raw_src, out)
            return (stem, 0, ext.lower() == ".jpg")

    workers = min(8, os.cpu_count() or 4)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        res = list(pool.map(_prep_one, used))

    linked = sum(1 for s, _, _ in res if s is not None)
    reused = sum(r for _, r, _ in res)
    converted_jpg = {s for s, _, was_jpg in res if s is not None and was_jpg}
    active_webp = {s for s, _, _ in res if s is not None}

    # Always normalize double BASE_PREFIX (e.g. /animetop/animetop/posters/*.webp) and any legacy .jpg refs.
    if active_webp and (base_pref or converted_jpg):
        pref_pat = f"(?:{re.escape(base_pref)})*" if base_pref else ""
        rx = re.compile(pref_pat + r"/posters/([^/\"'\s<>)]+)\.(jpg|webp)")

        def _repl(m: re.Match[str]) -> str:
            stem = m.group(1)
            return (poster_prefix + stem + ".webp") if stem in active_webp else m.group(0)

        targets: list[str] = []
        for sub in ("data", "api"):
            sub_root = os.path.join(dist_dir, sub)
            if os.path.isdir(sub_root):
                for root, _, files in os.walk(sub_root):
                    for fn in files:
                        if fn.endswith((".json", ".xml")):
                            targets.append(os.path.join(root, fn))
        for rel in (
            "animetop_export.json",
            "animetop_export.xml",
            "index.html",
            "en/index.html",
            "catalog/index.html",
            "en/catalog/index.html",
            "franchises/index.html",
            "en/franchises/index.html",
            "creators/index.html",
            "en/creators/index.html",
            "lab/index.html",
            "en/lab/index.html",
            "versus/index.html",
            "en/versus/index.html",
            "tierlist/index.html",
            "en/tierlist/index.html",
            "explore/index.html",
            "en/explore/index.html",
            "insights/index.html",
            "en/insights/index.html",
            "developers/index.html",
            "en/developers/index.html",
            "dna/index.html",
            "en/dna/index.html",
            "winter-2027/index.html",
            "en/winter-2027/index.html",
            "reading/index.html",
            "en/reading/index.html",
        ):
            cand = os.path.join(dist_dir, *rel.split("/"))
            if os.path.isfile(cand):
                targets.append(cand)

        rewritten = 0
        for fpath in targets:
            try:
                txt = Path(fpath).read_text(encoding="utf-8")
                if "/posters/" not in txt:
                    continue
                new_txt = rx.sub(_repl, txt)
                if new_txt != txt:
                    Path(fpath).write_text(new_txt, encoding="utf-8")
                    rewritten += 1
            except Exception:
                pass
        print(
            f"[optimizeDistAssets] Linked {linked} WebP posters ({reused} direct/cached); "
            f"rewrote {rewritten}/{len(targets)} targeted dist files."
        )
    else:
        print(f"[optimizeDistAssets] Linked {linked} WebP posters directly ({reused} zero-encode).")


if __name__ == "__main__":
    main()
