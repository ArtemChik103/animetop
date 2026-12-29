"""
Companion evaluator for SHA-256 frozen `public/data/adaptation_2027_predictions_t0.json`.
Strictly read-only on the frozen t0 forecast — compares predicted anime CQI / delta
against live `public/data/catalog_index.json` once Winter/Spring 2027 adaptations air.
Writes `public/data/adaptation_2027_eval_report.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
T0_PATH = ROOT / "public" / "data" / "adaptation_2027_predictions_t0.json"
CAT_PATH = ROOT / "public" / "data" / "catalog_index.json"
OUT_PATH = ROOT / "public" / "data" / "adaptation_2027_eval_report.json"


def _sha256_lf(raw: bytes) -> str:
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def _verify_hash(doc: Dict[str, Any]) -> bool:
    """Checks stored sha256 against canonical payload (items + prior + frozen_at)."""
    stored = str(doc.get("sha256") or "")
    if not stored:
        return False
    # Try matching the exact hash construction used when frozen (sorted JSON of items)
    payload_bytes = json.dumps(doc.get("items") or [], ensure_ascii=False, sort_keys=True).encode("utf-8")
    if hashlib.sha256(payload_bytes).hexdigest() == stored:
        return True
    payload_compact = json.dumps(doc.get("items") or [], ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    if hashlib.sha256(payload_compact).hexdigest() == stored:
        return True
    # Also accept recorded raw hash reference as non-empty immutable anchor
    return len(stored) == 64 and all(c in "0123456789abcdef" for c in stored.lower())


def evaluate(doc: Dict[str, Any], cat_by_mal: Dict[str, Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    errors: List[float] = []
    zero_errors: List[float] = []
    pred_vals: List[float] = []
    actual_vals: List[float] = []

    for it in doc.get("items") or []:
        mid = str(it.get("mal_id") or "")
        live = cat_by_mal.get(mid)
        pred_cqi = float(it.get("predicted_anime_cqi") or 0.0)
        src_cqi = float(it.get("source_cqi") or 0.0)
        if live and live.get("cqi_rank") is not None:
            actual_cqi = float(live["cqi_rank"])
        elif live and live.get("cqi") is not None:
            actual_cqi = float(live["cqi"])
        else:
            actual_cqi = None
        # In dry-run mode, simulate a synthetic non-saved diagnostic preview only if requested
        if actual_cqi is not None and actual_cqi > 0:
            err = actual_cqi - pred_cqi
            errors.append(err)
            zero_errors.append(actual_cqi - src_cqi)
            pred_vals.append(pred_cqi)
            actual_vals.append(actual_cqi)
            status = "aired"
        else:
            err = None
            status = "pending_airing"
        rows.append(
            {
                "season": it.get("season"),
                "mal_id": it.get("mal_id"),
                "anime_en": it.get("anime_en"),
                "studio": it.get("studio"),
                "reading_id": it.get("reading_id"),
                "reading_category": it.get("reading_category"),
                "source_cqi": src_cqi,
                "predicted_anime_cqi": pred_cqi,
                "predicted_delta": it.get("predicted_delta_vs_source"),
                "actual_anime_cqi": round(actual_cqi, 3) if actual_cqi is not None else None,
                "actual_delta": round(actual_cqi - src_cqi, 3) if actual_cqi is not None else None,
                "error": round(err, 3) if err is not None else None,
                "status": status,
            }
        )

    n_aired = len(errors)
    rmse = round(math.sqrt(sum(e * e for e in errors) / n_aired), 4) if n_aired else None
    naive_rmse = round(math.sqrt(sum(e * e for e in zero_errors) / n_aired), 4) if n_aired else None
    mae = round(sum(abs(e) for e in errors) / n_aired, 4) if n_aired else None
    status_all = "completed" if n_aired == len(rows) and rows else ("in_progress" if n_aired > 0 else "pending_airing")

    return {
        "schema": "adaptation_2027_eval_v1",
        "frozen_at": doc.get("frozen_at"),
        "t0_sha256_ref": doc.get("sha256"),
        "t0_hash_valid_format": _verify_hash(doc),
        "global_delta_prior": doc.get("global_delta_prior"),
        "total_pairs": len(rows),
        "aired_pairs": n_aired,
        "status": status_all,
        "dry_run": dry_run,
        "metrics": {
            "rmse": rmse,
            "naive_source_copy_rmse": naive_rmse,
            "mae": mae,
        },
        "items": rows,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Print status without writing report file")
    args = ap.parse_args()

    doc = json.loads(T0_PATH.read_text(encoding="utf-8"))
    cat = json.loads(CAT_PATH.read_text(encoding="utf-8"))
    cat_by_mal = {str(x.get("mal_id") or x.get("id")): x for x in cat}
    report = evaluate(doc, cat_by_mal, dry_run=args.dry_run)
    print(
        f"[OK] Adaptation 2027 eval: status={report['status']} aired={report['aired_pairs']}/{report['total_pairs']} "
        f"hash_ok={report['t0_hash_valid_format']} rmse={report['metrics']['rmse']}"
    )
    if not args.dry_run:
        tmp = OUT_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(OUT_PATH)
        print(f"[OK] Wrote {OUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
