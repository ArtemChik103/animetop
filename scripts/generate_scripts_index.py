"""Generate docs/SCRIPTS_INDEX.md categorizing every script in scripts/."""

from __future__ import annotations

import ast
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = BASE_DIR / "scripts"
OUT_PATH = BASE_DIR / "docs" / "SCRIPTS_INDEX.md"


def _doc_line(path: Path) -> str:
    try:
        mod = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        doc = ast.get_docstring(mod) or ""
        first = doc.strip().splitlines()[0] if doc.strip() else ""
        return first[:110].replace("|", "\\|")
    except Exception:
        return ""


def main() -> None:
    wf_texts = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (BASE_DIR / ".github" / "workflows").glob("*.yml"))
    ci_refs = set(re.findall(r"scripts/([a-zA-Z0-9_]+\.py)", wf_texts))
    pkg_text = (BASE_DIR / "package.json").read_text(encoding="utf-8")
    pkg_refs = set(re.findall(r"scripts/([a-zA-Z0-9_]+\.py)", pkg_text))

    all_names = {p.name for p in SCRIPTS_DIR.glob("*.py")}
    missing_refs = sorted((ci_refs | pkg_refs) - all_names)
    if missing_refs:
        raise SystemExit(f"[ERROR] Missing scripts referenced by CI/package.json: {missing_refs}")

    files = sorted(SCRIPTS_DIR.glob("*.py"))
    groups: dict[str, list[tuple[str, str]]] = {
        "Active CI & Weekly Automation (`workflows/*.yml`, `package.json`)": [],
        "Audits, Reports & Charts": [],
        "Backfill, Scraping & LLM Pipelines": [],
        "Build, Packaging, Export & Utilities": [],
    }
    for p in files:
        name = p.name
        doc = _doc_line(p) or "—"
        if name in ci_refs or name in pkg_refs:
            groups["Active CI & Weekly Automation (`workflows/*.yml`, `package.json`)"].append((name, doc))
        elif name.startswith(("audit_", "run_", "verify_", "build_decade_", "generate_release_")):
            groups["Audits, Reports & Charts"].append((name, doc))
        elif name.startswith(("fetch_", "backfill_", "retry_", "enrich_", "translate_", "dedup_")):
            groups["Backfill, Scraping & LLM Pipelines"].append((name, doc))
        else:
            groups["Build, Packaging, Export & Utilities"].append((name, doc))

    lines = [
        "# Scripts Inventory (`scripts/*.py`)",
        "",
        f"Auto-generated index of **{len(files)}** top-level Python scripts. Regenerate with `python scripts/generate_scripts_index.py`.",
        "",
    ]
    for gname, rows in groups.items():
        lines.extend([f"## {gname} ({len(rows)})", "", "| Script | Purpose |", "| --- | --- |"])
        for n, d in rows:
            lines.append(f"| `{n}` | {d} |")
        lines.append("")

    OUT_PATH.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"[OK] Wrote {OUT_PATH.name} ({len(files)} scripts)")


if __name__ == "__main__":
    main()
