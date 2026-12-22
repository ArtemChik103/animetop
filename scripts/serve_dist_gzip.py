"""
Lightweight static HTTP server with on-the-fly gzip compression for realistic
Lighthouse CI checks (mirrors GitHub Pages gzip/brotli transfer sizes instead of
serving raw uncompressed HTML/JS/JSON).
"""

from __future__ import annotations

import argparse
import gzip
import http.server
import mimetypes
import os
import sys
from pathlib import Path

COMPRESSIBLE = (
    ".html",
    ".js",
    ".css",
    ".json",
    ".xml",
    ".svg",
    ".csv",
    ".txt",
    ".webmanifest",
)


class GzipStaticHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:
        raw_path = self.path.split("?", 1)[0].split("#", 1)[0]
        rel = raw_path.lstrip("/")
        root = Path(self.directory)
        target = root / rel
        if target.is_dir():
            target = target / "index.html"
        if not target.exists() or not target.is_file():
            self.send_error(404)
            return

        accept = self.headers.get("Accept-Encoding", "")
        ext = target.suffix.lower()
        data = target.read_bytes()
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ext in (".html", ".css", ".js", ".json", ".xml", ".csv", ".txt", ".webmanifest"):
            if "charset=" not in ctype:
                ctype += "; charset=utf-8"

        use_gzip = "gzip" in accept and ext in COMPRESSIBLE and len(data) > 512
        payload = gzip.compress(data, compresslevel=6) if use_gzip else data

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-cache")
        if use_gzip:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="dist")
    parser.add_argument("--port", type=int, default=4321)
    args = parser.parse_args()
    root = os.path.abspath(args.dir)
    if not os.path.isdir(root):
        print(f"Directory not found: {root}", file=sys.stderr)
        sys.exit(1)

    def _factory(*a: object, **kw: object) -> GzipStaticHandler:
        return GzipStaticHandler(*a, directory=root, **kw)  # type: ignore[arg-type]

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), _factory)
    print(f"Serving {root} with gzip on http://127.0.0.1:{args.port}/", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
