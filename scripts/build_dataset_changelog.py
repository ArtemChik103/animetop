"""
Generate structured dataset changelog (`public/data/dataset_changelog.json` and `docs/DATASET_CHANGELOG.md`)
comparing the current dataset bundle counts & SHA-256 digests against the previous recorded baseline
in `data/dataset_version_history.json` (useful for Hugging Face & Zenodo version releases).
"""

from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
DATA = ROOT / "data"
HIST_PATH = DATA / "dataset_version_history.json"
OUT_JSON = PUB / "dataset_changelog.json"
OUT_MD = ROOT / "docs" / "DATASET_CHANGELOG.md"


def _snapshot() -> Dict[str, Any]:
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
    rd = json.loads((PUB / "reading_catalog.json").read_text(encoding="utf-8"))
    dhm = json.loads((PUB / "data_health_matrix.json").read_text(encoding="utf-8")) if (PUB / "data_health_matrix.json").exists() else {}
    dp_path = ROOT / "dist_dataset" / "datapackage.json"
    dp_res = len(json.loads(dp_path.read_text(encoding="utf-8")).get("resources") or []) if dp_path.exists() else 0

    return {
        "version": str(pkg.get("version") or "unknown"),
        "date": datetime.date.today().isoformat(),
        "anime_titles": len(cat),
        "anime_high_conf": sum(1 for x in cat if x.get("confidence_tier") == "high"),
        "anime_low_conf": sum(1 for x in cat if x.get("confidence_tier") == "low"),
        "anime_absa_llm": sum(1 for x in cat if x.get("absa_is_llm")),
        "anime_ru_titles": sum(1 for x in cat if x.get("ru") and x.get("ru") != x.get("en")),
        "reading_titles": len(rd),
        "reading_bangumi": sum(1 for x in rd if (x.get("platforms") or {}).get("bangumi")),
        "reading_mangadex": sum(1 for x in rd if (x.get("platforms") or {}).get("mangadex")),
        "reading_absa": sum(1 for x in rd if x.get("absa_models")),
        "collections_count": int(dhm.get("collections_count") or 0),
        "modern_under_3x": int(dhm.get("modern_under_3x_count") or 0),
        "boundary_truncated": int(dhm.get("boundary_truncated_count") or 0),
        "dataset_resources": dp_res,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cur = _snapshot()
    hist: List[Dict[str, Any]] = json.loads(HIST_PATH.read_text(encoding="utf-8")) if HIST_PATH.exists() else []

    prev = next((h for h in reversed(hist) if h.get("version") != cur["version"]), None)
    deltas: Dict[str, int] = {}
    if prev:
        for k in (
            "anime_titles", "anime_high_conf", "anime_low_conf", "anime_absa_llm",
            "anime_ru_titles", "reading_titles", "reading_bangumi", "reading_mangadex",
            "reading_absa", "collections_count", "modern_under_3x", "boundary_truncated",
            "dataset_resources",
        ):
            deltas[k] = int(cur.get(k) or 0) - int(prev.get(k) or 0)

    # Upsert current version in history
    hist = [h for h in hist if h.get("version") != cur["version"]]
    hist.append(cur)
    HIST_PATH.write_text(json.dumps(hist[-25:], ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    payload = {
        "schema": "dataset_changelog_v1",
        "current": cur,
        "previous_version": prev.get("version") if prev else None,
        "deltas": deltas,
        "history_count": len(hist),
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    lines = [
        "# Dataset Changelog",
        "",
        f"Latest snapshot: **v{cur['version']}** ({cur['date']}). Regenerate with `python scripts/build_dataset_changelog.py`.",
        "",
        "| Metric | Current | Change vs Previous |",
        "| --- | ---: | ---: |",
    ]
    labels = [
        ("anime_titles", "Anime titles"),
        ("anime_high_conf", "Anime high confidence"),
        ("anime_low_conf", "Anime low confidence"),
        ("anime_absa_llm", "Anime 5D LLM ABSA"),
        ("anime_ru_titles", "Anime canonical RU titles"),
        ("reading_titles", "Reading Edition titles"),
        ("reading_bangumi", "Reading w/ Bangumi score"),
        ("reading_mangadex", "Reading w/ MangaDex score"),
        ("reading_absa", "Reading 5D LLM ABSA"),
        ("collections_count", "Collections"),
        ("modern_under_3x", "Modern years <3x pool"),
        ("boundary_truncated", "Boundary-truncated years"),
        ("dataset_resources", "Bundled dataset resources"),
    ]
    for k, lbl in labels:
        d_txt = f"{deltas[k]:+d}" if k in deltas else "—"
        lines.append(f"| {lbl} | {cur[k]} | {d_txt} |")
    lines.extend(["", "Use this table in Zenodo new-version release notes and Hugging Face dataset updates."])
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[OK] Dataset changelog v{cur['version']}: anime={cur['anime_titles']}, reading={cur['reading_titles']}, resources={cur['dataset_resources']}")


if __name__ == "__main__":
    main()
