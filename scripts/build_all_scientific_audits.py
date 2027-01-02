"""
Unified runner for all AnimeTop controlled scientific audits (v1.76–v1.82).

Usage:
  python scripts/build_all_scientific_audits.py           # full refresh
  python scripts/build_all_scientific_audits.py --fast    # skip v1.76/v1.77 heavy bootstraps, refresh v1.78-v1.82
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(rel_script: str) -> None:
    p = ROOT / rel_script
    if not p.exists():
        print(f"[SKIP] Missing {rel_script}")
        return
    print(f"=== RUN {rel_script} ===", flush=True)
    res = subprocess.run([sys.executable, str(p)], cwd=str(ROOT), check=False)
    if res.returncode != 0:
        raise SystemExit(res.returncode)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true", help="Refresh v1.78–v1.82 audits only")
    args = ap.parse_args()

    scripts = (
        ["scripts/build_v178_audits.py", "scripts/build_v179_audits.py", "scripts/build_v182_review_mechanics.py", "scripts/build_v183_provenance_audit.py"]
        if args.fast
        else [
            "scripts/build_v176_audits.py",
            "scripts/build_v177_audits.py",
            "scripts/build_v178_audits.py",
            "scripts/build_v179_audits.py",
            "scripts/build_v182_review_mechanics.py",
            "scripts/build_v183_provenance_audit.py",
        ]
    )
    for sc in scripts:
        _run(sc)
    print(f"[OK] Unified scientific audits finished ({len(scripts)} modules).")


if __name__ == "__main__":
    main()
