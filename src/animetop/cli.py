"""
AnimeTop Command Line Interface (CLI).
Provides commands to build the dashboard, launch preview server, export data, and run enrichments.
"""

import argparse
import functools
import gzip
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import threading
from typing import Dict, Tuple

from .generator.xml_exporter import generate_mal_xml


def get_base_dir() -> str:
    """Returns root directory of the animetop repository."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _resolve_pnpm() -> str:
    """Resolves pnpm executable portably across Windows and POSIX."""
    pnpm_bin = shutil.which("pnpm")
    if pnpm_bin:
        return pnpm_bin
    raise FileNotFoundError("pnpm executable not found in PATH")


def cmd_build(args: argparse.Namespace) -> None:
    """Compiles the interactive Smart UI dashboard using Astro + Svelte 5 + Tailwind CSS."""
    base_dir = get_base_dir()
    data_file = args.data or os.path.join(base_dir, "data", "anime_top50_enriched.json")

    if not os.path.exists(data_file):
        print(f"Error: Data file not found at {data_file}", file=sys.stderr)
        sys.exit(1)

    with open(data_file, encoding="utf-8") as f:
        anime_data = json.load(f)

    print("Building Astro + Svelte 5 + Tailwind CSS static application...")
    pnpm_bin = _resolve_pnpm()
    proc = subprocess.run(
        [pnpm_bin, "exec", "astro", "build"],
        cwd=base_dir,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        print(f"Astro static build completed successfully -> dist/ ({len(anime_data)} anime items)")
    else:
        print(f"Astro build failed:\n{proc.stderr or proc.stdout}", file=sys.stderr)
        sys.exit(proc.returncode)


class _ReusableThreadingHTTPServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True


class _StaticDashboardHandler(http.server.SimpleHTTPRequestHandler):
    """Static handler enforcing MIME types, Cache-Control, and on-the-fly gzip compression."""

    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".svg": "image/svg+xml",
        ".json": "application/json; charset=utf-8",
        ".xml": "application/xml; charset=utf-8",
        ".webp": "image/webp",
        ".avif": "image/avif",
    }

    _COMPRESSIBLE_EXTS = (".html", ".js", ".mjs", ".css", ".svg", ".json", ".xml")
    _GZIP_CACHE: Dict[Tuple[str, int, int], bytes] = {}
    _GZIP_CACHE_LOCK = threading.Lock()
    _GZIP_CACHE_MAX_ENTRIES = 128

    def _cache_control_header(self, req_path: str) -> str:
        clean = req_path.split("?", 1)[0]
        if "/_astro/" in clean:
            return "public, max-age=31536000, immutable"
        if "/posters/" in clean:
            return "public, max-age=86400"
        return "no-cache"

    def end_headers(self) -> None:
        if not getattr(self, "_cache_control_sent", False):
            self.send_header("Cache-Control", self._cache_control_header(self.path))
            self._cache_control_sent = True
        super().end_headers()
        self._cache_control_sent = False

    def send_head(self):  # type: ignore[override]
        accept_encoding = self.headers.get("Accept-Encoding", "")
        if "gzip" not in accept_encoding.lower() or self.command != "GET":
            return super().send_head()

        fs_path = self.translate_path(self.path)
        if os.path.isdir(fs_path):
            for index_name in ("index.html", "index.htm"):
                candidate = os.path.join(fs_path, index_name)
                if os.path.exists(candidate):
                    fs_path = candidate
                    break

        ext = os.path.splitext(fs_path)[1].lower()
        if ext not in self._COMPRESSIBLE_EXTS or not os.path.isfile(fs_path):
            return super().send_head()

        try:
            st = os.stat(fs_path)
            if st.st_size < 1024:
                return super().send_head()
        except OSError:
            return super().send_head()

        cache_key = (fs_path, st.st_size, st.st_mtime_ns)
        with self._GZIP_CACHE_LOCK:
            compressed = self._GZIP_CACHE.get(cache_key)
        if compressed is None:
            try:
                with open(fs_path, "rb") as src_f:
                    raw_bytes = src_f.read()
            except OSError:
                return super().send_head()
            compressed = gzip.compress(raw_bytes, compresslevel=5)
            with self._GZIP_CACHE_LOCK:
                if len(self._GZIP_CACHE) >= self._GZIP_CACHE_MAX_ENTRIES:
                    self._GZIP_CACHE.clear()
                self._GZIP_CACHE[cache_key] = compressed
        self.send_response(200)
        self.send_header("Content-type", self.guess_type(fs_path))
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(compressed)))
        self.send_header("Last-Modified", self.date_time_string(st.st_mtime))
        self.end_headers()
        return io.BytesIO(compressed)


def cmd_serve(args: argparse.Namespace) -> None:
    """Starts local threaded HTTP server serving dist/ (or public/) dashboard."""
    base_dir = get_base_dir()
    web_dir = os.path.join(base_dir, "dist")

    if not os.path.exists(web_dir) or not os.path.exists(os.path.join(web_dir, "index.html")):
        web_dir = os.path.join(base_dir, "public")

    if not os.path.exists(web_dir) or not os.path.exists(os.path.join(web_dir, "index.html")):
        print(f"Built site not found in {web_dir}. Running build first...")
        cmd_build(argparse.Namespace(data=None))
        web_dir = os.path.join(base_dir, "dist")

    port = args.port
    host = args.host
    handler = functools.partial(_StaticDashboardHandler, directory=web_dir)

    print(f"Starting AnimeTop server at http://{host}:{port}/ (serving {web_dir}) ...")
    print("Press Ctrl+C to stop.")

    with _ReusableThreadingHTTPServer((host, port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


def cmd_export(args: argparse.Namespace) -> None:
    """Exports anime dataset to XML or JSON."""
    base_dir = get_base_dir()
    data_file = args.data or os.path.join(base_dir, "data", "anime_top50_enriched.json")

    with open(data_file, encoding="utf-8") as f:
        anime_data = json.load(f)

    fmt = args.format.lower()
    out_path = args.output

    if fmt == "xml":
        default_out = os.path.join(base_dir, "public", "animetop_export.xml")
        target = out_path or default_out
        xml_content = generate_mal_xml(anime_data)
        with open(target, "w", encoding="utf-8") as f:
            f.write(xml_content)
        dist_out = os.path.join(base_dir, "dist", "animetop_export.xml")
        if os.path.exists(os.path.dirname(dist_out)):
            with open(dist_out, "w", encoding="utf-8") as f:
                f.write(xml_content)
        print(f"Exported {len(anime_data)} titles to XML: {target}")
    elif fmt == "json":
        from .core.enricher import strip_heavy_frontend_fields

        default_out = os.path.join(base_dir, "public", "animetop_export.json")
        target = out_path or default_out
        export_payload = strip_heavy_frontend_fields(anime_data) if not out_path else anime_data
        with open(target, "w", encoding="utf-8") as f:
            json.dump(export_payload, f, ensure_ascii=False, indent=None if not out_path else 2)
        dist_out = os.path.join(base_dir, "dist", "animetop_export.json")
        if os.path.exists(os.path.dirname(dist_out)):
            with open(dist_out, "w", encoding="utf-8") as f:
                json.dump(export_payload, f, ensure_ascii=False, indent=None if not out_path else 2)
        print(f"Exported {len(anime_data)} titles to JSON: {target}")
    else:
        print(f"Unsupported format: {fmt}", file=sys.stderr)
        sys.exit(1)


def cmd_enrich(args: argparse.Namespace) -> None:
    """Enriches anime dataset(s) using the Honest CQI statistical pipeline."""
    base_dir = get_base_dir()

    if getattr(args, "all_collections", False):
        build_script = os.path.join(base_dir, "scripts", "build_all_collections.py")
        proc = subprocess.run([sys.executable, build_script], cwd=base_dir)
        if proc.returncode != 0:
            sys.exit(proc.returncode)
        return

    cand_summer = os.path.join(base_dir, "data", "candidates", "candidates_2026_summer.json")
    canonical_raw = os.path.join(base_dir, "data", "canonical_summer_2026_raw.json")
    if os.path.exists(cand_summer):
        default_input = cand_summer
    elif os.path.exists(canonical_raw):
        default_input = canonical_raw
    else:
        default_input = os.path.join(base_dir, "data", "anime_top50_enriched.json")

    input_file = args.input or default_input
    out_file = args.output or os.path.join(base_dir, "data", "anime_top50_enriched.json")

    with open(input_file, encoding="utf-8") as f:
        raw_data = json.load(f)

    if isinstance(raw_data, dict):
        items = raw_data.get("top_scored") or raw_data.get("items") or list(raw_data.values())
    else:
        items = raw_data

    from .core.enricher import enrich_dataset, strip_heavy_frontend_fields

    enriched = enrich_dataset(items)
    enriched.sort(key=lambda x: (x.get("cqi_rank", x.get("cqi", 0)), x.get("cqi", 0), x.get("mal_score", 0)), reverse=True)
    selected = enriched[:50]
    for idx, it in enumerate(selected, 1):
        it["rank"] = idx
        it["quality_rank"] = idx
        it["is_curated_top20"] = bool(idx <= 20)
        it["collection_id"] = it.get("collection_id") or "2026-summer"
        if not it.get("ru"):
            it["ru"] = it.get("en") or it.get("title") or ""

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(selected, f, ensure_ascii=False, indent=2)

    if os.path.basename(out_file) == "anime_top50_enriched.json":
        data_season_path = os.path.join(base_dir, "data", "collections", "season_2026_summer.json")
        if os.path.exists(os.path.dirname(data_season_path)):
            shutil.copyfile(out_file, data_season_path)

        compact = strip_heavy_frontend_fields(selected)
        for target_rel in [
            ("public", "data", "collections", "season_2026_summer.json"),
            ("public", "animetop_export.json"),
        ]:
            target_path = os.path.join(base_dir, *target_rel)
            if os.path.exists(os.path.dirname(target_path)):
                with open(target_path, "w", encoding="utf-8") as tf:
                    json.dump(compact, tf, ensure_ascii=False)
        xml_path = os.path.join(base_dir, "public", "animetop_export.xml")
        if os.path.exists(os.path.dirname(xml_path)):
            with open(xml_path, "w", encoding="utf-8") as xf:
                xf.write(generate_mal_xml(selected, collection_label="Лето 2026"))

    print(f"Enriched {len(selected)} items (from {len(items)} candidates) -> {out_file}")


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        prog="animetop",
        description="AnimeTop: MyAnimeList Season Audit & Honest CQI Ranking System",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    p_build = subparsers.add_parser("build", help="Build standalone web dashboard")
    p_build.add_argument("--data", "-d", help="Path to enriched anime JSON dataset")
    p_build.set_defaults(func=cmd_build)

    p_serve = subparsers.add_parser("serve", help="Start local web server")
    p_serve.add_argument("--port", "-p", type=int, default=8080, help="Port to listen on (default: 8080)")
    p_serve.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    p_serve.set_defaults(func=cmd_serve)

    p_export = subparsers.add_parser("export", help="Export dataset to XML or JSON")
    p_export.add_argument("--format", "-f", choices=["xml", "json"], default="xml", help="Export format")
    p_export.add_argument("--data", "-d", help="Path to input JSON dataset")
    p_export.add_argument("--output", "-o", help="Target output file path")
    p_export.set_defaults(func=cmd_export)

    p_enrich = subparsers.add_parser("enrich", help="Enrich dataset with Honest CQI analytics")
    p_enrich.add_argument("--input", "-i", help="Path to input raw JSON dataset")
    p_enrich.add_argument("--output", "-o", help="Target output enriched JSON path")
    p_enrich.add_argument("--all", dest="all_collections", action="store_true", help="Rebuild all 12 collections")
    p_enrich.set_defaults(func=cmd_enrich)

    args = parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
