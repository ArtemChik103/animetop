"""
Freeze immutable Spring 2027 pre-season t=0 forecast from public/data/spring_2027_radar.json.

Guarantees experimental integrity:
  - Once data/spring_2027_predictions_t0.json exists, this script REFUSES to overwrite it
    and only verifies its SHA-256 integrity against public/data/spring_2027_eval_report.json.
  - Applies Empirical Bayes shrinkage (studio k=4.0, creators with works>=2 k=3.0,
    gentle sequel regression to catalog prior mu_0) matching Winter 2027 v2 methodology.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
RADAR_PATH = BASE_DIR / "public" / "data" / "spring_2027_radar.json"
CATALOG_PATH = BASE_DIR / "public" / "data" / "catalog_index.json"
OUT_FROZEN = BASE_DIR / "data" / "spring_2027_predictions_t0.json"
OUT_PUB = BASE_DIR / "public" / "data" / "spring_2027_predictions_t0.json"
OUT_EVAL = BASE_DIR / "public" / "data" / "spring_2027_eval_report.json"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    # Canonical LF bytes keep the frozen checksum identical on Windows CRLF and Linux LF checkouts.
    h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def _eb(vals: List[float], mu0: float, k: float) -> float:
    return (sum(vals) + k * mu0) / (len(vals) + k)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if OUT_FROZEN.exists():
        digest = _sha256_file(OUT_FROZEN)
        frozen = json.loads(OUT_FROZEN.read_text(encoding="utf-8"))
        if OUT_EVAL.exists():
            ev = json.loads(OUT_EVAL.read_text(encoding="utf-8"))
            if ev.get("sha256") and ev["sha256"] != digest:
                print(f"[ERROR] Spring 2027 t0 SHA-256 mismatch! expected={ev['sha256']} actual={digest}", file=sys.stderr)
                sys.exit(1)
        if not OUT_PUB.exists():
            OUT_PUB.write_bytes(OUT_FROZEN.read_bytes())
        print(f"[OK] Spring 2027 t0 already frozen ({len(frozen.get('items', []))} items), SHA-256 verified: {digest[:16]}...")
        return

    radar = json.loads(RADAR_PATH.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    all_scores = [float(x.get("cqi_rank") or x.get("cqi") or 0.0) for x in catalog]
    valid_scores = [s for s in all_scores if s > 0]
    mu0 = sum(valid_scores) / max(1, len(valid_scores))

    studio_scores: Dict[str, List[float]] = {}
    for x in catalog:
        st = str(x.get("studio") or "").strip().lower()
        sc = float(x.get("cqi_rank") or x.get("cqi") or 0.0)
        if st and st != "unknown" and sc > 0:
            studio_scores.setdefault(st, []).append(sc)

    items_out: List[Dict[str, Any]] = []
    for r in radar.get("items") or []:
        studio = str(r.get("studio") or "Unknown").strip()
        st_vals = studio_scores.get(studio.lower(), [])
        studio_eb = _eb(st_vals, mu0, k=4.0) if st_vals else mu0

        qual_staff = [
            s for s in (r.get("staff_hits") or []) if int(s.get("works") or 0) >= 2 and s.get("avg_cqi") is not None
        ]
        preq = r.get("prequel")
        preq_cqi = float(preq["cqi_rank"]) if isinstance(preq, dict) and preq.get("cqi_rank") else None

        sigs: List[float] = []
        wts: List[float] = []
        if preq_cqi is not None:
            sigs.append(0.75 * preq_cqi + 0.25 * mu0)
            wts.append(0.45)
        if qual_staff:
            cr_eb = sum((int(s["works"]) * float(s["avg_cqi"]) + 3.0 * mu0) / (int(s["works"]) + 3.0) for s in qual_staff) / len(qual_staff)
            sigs.append(cr_eb)
            wts.append(0.30)
        sigs.append(studio_eb)
        wts.append(0.25)

        t0_score = round(sum(s * w for s, w in zip(sigs, wts, strict=True)) / sum(wts), 2)
        if preq_cqi is not None:
            risk = "sequel_proven"
        elif qual_staff and len(st_vals) >= 3:
            risk = "pedigree_verified"
        elif preq is not None:
            risk = "sequel_watch"
        else:
            risk = "low_data"

        items_out.append({
            "anilist_id": r.get("anilist_id"),
            "mal_id": r.get("mal_id"),
            "en": r.get("en"),
            "jp": r.get("jp"),
            "format": r.get("format"),
            "popularity": r.get("popularity"),
            "genres": r.get("genres") or [],
            "studio": studio,
            "studio_works": len(st_vals),
            "prequel": preq,
            "qualified_staff": [
                {"name": s.get("name"), "role": s.get("role"), "works": s.get("works"), "avg_cqi": s.get("avg_cqi")}
                for s in qual_staff[:5]
            ],
            "eb_expectation_t0": t0_score,
            "radar_eb_raw": r.get("eb_expectation"),
            "risk_tier": risk,
        })

    items_out.sort(key=lambda x: (-float(x["eb_expectation_t0"]), -int(x.get("popularity") or 0)))
    frozen_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    payload = {
        "season": "SPRING",
        "year": 2027,
        "frozen_at": frozen_date,
        "method": "eb_preseason_t0 (prequel=0.45*regressed, staff_works>=2=0.30*EB(k=3), studio=0.25*EB(k=4))",
        "catalog_prior_mu0": round(mu0, 4),
        "predicted_titles": len(items_out),
        "items": items_out,
    }
    OUT_FROZEN.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_PUB.write_bytes(OUT_FROZEN.read_bytes())
    digest = _sha256_file(OUT_FROZEN)

    eval_report = {
        "status": "pending_airing",
        "season": "SPRING 2027",
        "frozen_at": frozen_date,
        "sha256": digest,
        "predicted_titles": len(items_out),
        "checkpoints": [
            {"id": "week2", "label": "Week 2 (mid-Apr 2027)", "status": "pending"},
            {"id": "week6", "label": "Week 6 (mid-May 2027)", "status": "pending"},
            {"id": "final", "label": "Season Finale (Jul 2027)", "status": "pending"},
        ],
        "top5_preview": [
            {"en": x["en"], "studio": x["studio"], "t0": x["eb_expectation_t0"], "risk": x["risk_tier"]}
            for x in items_out[:5]
        ],
        "note": "Immutable pre-registered Spring 2027 baseline extending Winter 2027 into a multi-season forecast benchmark.",
    }
    OUT_EVAL.write_text(json.dumps(eval_report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Froze Spring 2027 t0 ({len(items_out)} items) -> {OUT_FROZEN.name} | SHA-256={digest}")
    print("  Top 5:", [(x["en"], x["eb_expectation_t0"], x["risk_tier"]) for x in items_out[:5]])


if __name__ == "__main__":
    main()
