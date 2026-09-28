"""
AnimeTop Command Line Interface (CLI).
Provides commands to build the dashboard, launch preview server, export data, and run audits.
"""

import os
import sys
import json
import argparse
import http.server
import socketserver
from typing import Optional

from .core.cqi import calculate_cqi, calculate_cqi_weights, calculate_sigma
from .generator.dashboard import DashboardGenerator
from .generator.xml_exporter import generate_mal_xml


def get_base_dir() -> str:
    """Returns root directory of the animetop repository."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def cmd_build(args: argparse.Namespace) -> None:
    """Compiles the interactive Smart UI dashboard."""
    base_dir = get_base_dir()
    data_file = args.data or os.path.join(base_dir, "data", "anime_top50_enriched.json")
    out_file = args.output or os.path.join(base_dir, "public", "index.html")

    if not os.path.exists(data_file):
        print(f"Error: Data file not found at {data_file}", file=sys.stderr)
        sys.exit(1)

    with open(data_file, "r", encoding="utf-8") as f:
        anime_data = json.load(f)

    result_path = DashboardGenerator.generate(anime_data, output_path=out_file)
    print(f"Dashboard successfully built: {result_path} ({len(anime_data)} anime items)")


def cmd_serve(args: argparse.Namespace) -> None:
    """Starts local HTTP server serving public/ dashboard."""
    base_dir = get_base_dir()
    web_dir = os.path.join(base_dir, "public")

    if not os.path.exists(web_dir):
        print(f"Directory {web_dir} does not exist. Running build first...")
        cmd_build(argparse.Namespace(data=None, output=None))

    port = args.port
    host = args.host

    class CustomHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *handler_args, **kwargs):
            super().__init__(*handler_args, directory=web_dir, **kwargs)

    print(f"Starting AnimeTop server at http://{host}:{port}/ ...")
    print("Press Ctrl+C to stop.")

    with socketserver.TCPServer((host, port), CustomHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


def cmd_export(args: argparse.Namespace) -> None:
    """Exports anime dataset to XML or JSON."""
    base_dir = get_base_dir()
    data_file = args.data or os.path.join(base_dir, "data", "anime_top50_enriched.json")

    with open(data_file, "r", encoding="utf-8") as f:
        anime_data = json.load(f)

    fmt = args.format.lower()
    out_path = args.output

    if fmt == "xml":
        default_out = os.path.join(base_dir, "public", "animetop_export.xml")
        target = out_path or default_out
        xml_content = generate_mal_xml(anime_data)
        with open(target, "w", encoding="utf-8") as f:
            f.write(xml_content)
        print(f"Exported {len(anime_data)} titles to XML: {target}")
    elif fmt == "json":
        default_out = os.path.join(base_dir, "public", "animetop_export.json")
        target = out_path or default_out
        with open(target, "w", encoding="utf-8") as f:
            json.dump(anime_data, f, ensure_ascii=False, indent=2)
        print(f"Exported {len(anime_data)} titles to JSON: {target}")
    else:
        print(f"Unsupported format: {fmt}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        prog="animetop",
        description="AnimeTop: MyAnimeList Season Audit & CQI 2.0 Ranking System"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Subcommand: build
    p_build = subparsers.add_parser("build", help="Build standalone web dashboard")
    p_build.add_argument("--data", "-d", help="Path to enriched anime JSON dataset")
    p_build.add_argument("--output", "-o", help="Target HTML output path")
    p_build.set_defaults(func=cmd_build)

    # Subcommand: serve
    p_serve = subparsers.add_parser("serve", help="Start local web server")
    p_serve.add_argument("--port", "-p", type=int, default=8080, help="Port to listen on (default: 8080)")
    p_serve.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    p_serve.set_defaults(func=cmd_serve)

    # Subcommand: export
    p_export = subparsers.add_parser("export", help="Export dataset to XML or JSON")
    p_export.add_argument("--format", "-f", choices=["xml", "json"], default="xml", help="Export format")
    p_export.add_argument("--data", "-d", help="Path to input JSON dataset")
    p_export.add_argument("--output", "-o", help="Target output file path")
    p_export.set_defaults(func=cmd_export)

    args = parser.parse_args()
    if not hasattr(args, "func"):
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
