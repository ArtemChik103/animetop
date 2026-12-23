"""
Freeze and evaluate Winter 2027 pre-season pedigree predictions (t=0 -> actual Honest CQI).
Run with --freeze to lock data/winter_2027_predictions_t0.json (never overwrites once locked unless --force).
Run without flags to compute Spearman rho & MAE once public/data/collections/season_2027_winter.json exists.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from typing import Any, Dict, List

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RADAR_PATH = os.path.join(BASE_DIR, "public", "data", "winter_2027_radar.json")
T0_PATH = os.path.join(BASE_DIR, "data", "winter_2027_predictions_t0.json")
ACTUAL_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "season_2027_winter.json")
REPORT_PATH = os.path.join(BASE_DIR, "data", "winter_2027_eval_report.json")


def _spearman(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 3:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        idx = sorted(range(n), key=lambda i: vals[i])
        out = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and abs(vals[idx[j]] - vals[idx[j + 1]]) < 1e-9:
                j += 1
            mr = (i + j + 2) / 2.0
            for k in range(i, j + 1):
                out[idx[k]] = mr
            i = j + 1
        return out

    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den > 1e-12 else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--checkpoint", default="auto", choices=["auto", "week2", "week6", "final"])
    args = parser.parse_args()

    if args.freeze:
        if os.path.exists(T0_PATH) and not args.force:
            print(f"t=0 baseline already locked at {T0_PATH} (use --force to overwrite).")
            return
        radar = json.load(open(RADAR_PATH, encoding="utf-8"))
        items = radar.get("items") or []
        canonical = json.dumps(items, sort_keys=True, ensure_ascii=False).encode("utf-8")
        payload = {
            "frozen_at": radar.get("fetched_at") or "2026-12-22",
            "season": radar.get("season") or "WINTER 2027",
            "sha256": hashlib.sha256(canonical).hexdigest(),
            "total_titles": len(items),
            "predicted_titles": sum(1 for x in items if x.get("expectation_index") is not None),
            "items": [
                {
                    "anilist_id": x.get("anilist_id"),
                    "mal_id": x.get("mal_id"),
                    "en": x.get("en"),
                    "expectation_index": x.get("expectation_index"),
                    "risk_tag": x.get("risk_tag"),
                    "studio": x.get("studio"),
                }
                for x in items
            ],
        }
        with open(T0_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"Locked Winter 2027 t=0 baseline ({payload['predicted_titles']}/{payload['total_titles']} predicted, sha256={str(payload['sha256'])[:12]}...)")
        return

    if not os.path.exists(T0_PATH):
        print("No t=0 baseline found; run with --freeze first.")
        return

    t0 = json.load(open(T0_PATH, encoding="utf-8"))
    if not os.path.exists(ACTUAL_PATH):
        report: Dict[str, Any] = {
            "status": "pending_airing",
            "frozen_at": t0.get("frozen_at"),
            "sha256": t0.get("sha256"),
            "predicted_titles": t0.get("predicted_titles"),
            "checkpoints": [
                {"id": "week2", "label": "Week 2 (mid-Jan 2027)", "status": "pending"},
                {"id": "week6", "label": "Week 6 (mid-Feb 2027)", "status": "pending"},
                {"id": "final", "label": "Season Finale (Apr 2027)", "status": "pending"},
            ],
            "note": "Winter 2027 season has not aired yet; multi-checkpoint evaluation activates automatically once season_2027_winter.json is built.",
        }
        with open(REPORT_PATH, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"PENDING: Winter 2027 baseline locked ({t0['frozen_at']}, {t0['predicted_titles']} predictions). Wrote {REPORT_PATH}.")
        return

    actual_items = json.load(open(ACTUAL_PATH, encoding="utf-8"))
    act_by_mal = {str(x.get("mal_id")): x for x in actual_items if x.get("mal_id")}
    act_by_al = {str(x.get("anilist_id") or x.get("id")): x for x in actual_items}
    preds: List[float] = []
    actuals: List[float] = []
    pairs: List[Dict[str, Any]] = []
    for row in t0.get("items") or []:
        if row.get("expectation_index") is None:
            continue
        hit = act_by_mal.get(str(row.get("mal_id") or "")) or act_by_al.get(str(row.get("anilist_id") or ""))
        if not hit:
            continue
        pred = float(row["expectation_index"])
        act = float(hit.get("cqi_rank") if hit.get("cqi_rank") is not None else hit.get("cqi") or 0.0)
        preds.append(pred)
        actuals.append(act)
        pairs.append({"en": row["en"], "pred": pred, "actual": round(act, 3), "error": round(act - pred, 3)})

    mae = round(sum(abs(p - a) for p, a in zip(preds, actuals, strict=True)) / max(1, len(preds)), 4)
    rho = _spearman(preds, actuals)
    import datetime

    ckpt_dir = os.path.join(BASE_DIR, "data", "winter_2027_checkpoints")
    os.makedirs(ckpt_dir, exist_ok=True)
    today = datetime.date.today()
    ckpt_id = args.checkpoint
    if ckpt_id == "auto":
        if today < datetime.date(2027, 2, 1):
            ckpt_id = "week2"
        elif today < datetime.date(2027, 3, 20):
            ckpt_id = "week6"
        else:
            ckpt_id = "final"
    ckpt_payload = {
        "checkpoint": ckpt_id,
        "evaluated_at": today.isoformat(),
        "matched_titles": len(pairs),
        "mae": mae,
        "spearman_rho": rho,
    }
    with open(os.path.join(ckpt_dir, f"{ckpt_id}.json"), "w", encoding="utf-8") as cf:
        json.dump(ckpt_payload, cf, ensure_ascii=False, indent=2)

    checkpoints = []
    for cid, lbl in (("week2", "Week 2"), ("week6", "Week 6"), ("final", "Season Finale")):
        cp = os.path.join(ckpt_dir, f"{cid}.json")
        if os.path.exists(cp):
            cd = json.load(open(cp, encoding="utf-8"))
            checkpoints.append({"id": cid, "label": lbl, "status": "done", "mae": cd.get("mae"), "spearman_rho": cd.get("spearman_rho"), "date": cd.get("evaluated_at")})
        else:
            checkpoints.append({"id": cid, "label": lbl, "status": "pending"})

    report = {
        "status": "evaluated",
        "checkpoint": ckpt_id,
        "frozen_at": t0.get("frozen_at"),
        "sha256": t0.get("sha256"),
        "matched_titles": len(pairs),
        "mae": mae,
        "spearman_rho": rho,
        "checkpoints": checkpoints,
        "pairs": sorted(pairs, key=lambda x: -abs(x["error"]))[:10],
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"EVALUATED [{ckpt_id}] n={len(pairs)}: MAE={mae}, Spearman rho={rho}")


if __name__ == "__main__":
    main()
