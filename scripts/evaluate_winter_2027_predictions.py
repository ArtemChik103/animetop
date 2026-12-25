"""
Freeze and evaluate Winter 2027 pre-season predictions (t0 AND v2_t0 -> actual Honest CQI).
- --freeze: locks data/winter_2027_predictions_t0.json (never overwrites unless --force).
- --freeze-v2: locks data/winter_2027_predictions_v2_t0.json with SHA-256 (never overwrites unless --force).
- Default (no flags): evaluates frozen t0 AND frozen v2_t0 head-to-head once season_2027_winter.json exists.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RADAR_PATH = os.path.join(BASE_DIR, "public", "data", "winter_2027_radar.json")
T0_PATH = os.path.join(BASE_DIR, "data", "winter_2027_predictions_t0.json")
V2_PATH = os.path.join(BASE_DIR, "data", "winter_2027_predictions_v2.json")
V2_T0_PATH = os.path.join(BASE_DIR, "data", "winter_2027_predictions_v2_t0.json")
ACTUAL_PATH = os.path.join(BASE_DIR, "public", "data", "collections", "season_2027_winter.json")
REPORT_PATH = os.path.join(BASE_DIR, "data", "winter_2027_eval_report.json")
PUB_REPORT_PATH = os.path.join(BASE_DIR, "public", "data", "winter_2027_eval_report.json")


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


def _kendall_tau(x: List[float], y: List[float]) -> float:
    n = len(x)
    if n < 3:
        return 0.0
    concordant = 0
    discordant = 0
    ties_x = 0
    ties_y = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = x[i] - x[j]
            dy = y[i] - y[j]
            if abs(dx) < 1e-9 and abs(dy) < 1e-9:
                continue
            if abs(dx) < 1e-9:
                ties_x += 1
            elif abs(dy) < 1e-9:
                ties_y += 1
            elif (dx > 0 and dy > 0) or (dx < 0 and dy < 0):
                concordant += 1
            else:
                discordant += 1
    denom = math.sqrt((concordant + discordant + ties_x) * (concordant + discordant + ties_y))
    return round((concordant - discordant) / denom, 4) if denom > 1e-12 else 0.0


def _top_k_hit_rate(pairs: List[Dict[str, Any]], k: int = 10) -> Optional[Dict[str, Any]]:
    if len(pairs) < k:
        return None
    top_pred = {str(p["anilist_id"]) for p in sorted(pairs, key=lambda r: -float(r["pred"]))[:k]}
    top_act = {str(p["anilist_id"]) for p in sorted(pairs, key=lambda r: -float(r["actual"]))[:k]}
    hits = len(top_pred & top_act)
    return {"k": k, "hits": hits, "rate": round(hits / float(k), 4)}


def _calibration_bins(pairs: List[Dict[str, Any]], n_bins: int = 4) -> List[Dict[str, Any]]:
    if len(pairs) < n_bins:
        return []
    ordered = sorted(pairs, key=lambda r: float(r["pred"]))
    bins: List[Dict[str, Any]] = []
    sz = len(ordered) / float(n_bins)
    for b in range(n_bins):
        lo = int(round(b * sz))
        hi = int(round((b + 1) * sz)) if b < n_bins - 1 else len(ordered)
        chunk = ordered[lo:hi]
        if not chunk:
            continue
        mp = sum(float(c["pred"]) for c in chunk) / len(chunk)
        ma = sum(float(c["actual"]) for c in chunk) / len(chunk)
        bins.append({"bin": b + 1, "n": len(chunk), "mean_pred": round(mp, 3), "mean_actual": round(ma, 3), "bias": round(ma - mp, 3)})
    return bins


def _score_model(
    rows: List[Dict[str, Any]],
    score_key: str,
    act_by_mal: Dict[str, Dict[str, Any]],
    act_by_al: Dict[str, Dict[str, Any]],
) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
    preds: List[float] = []
    actuals: List[float] = []
    pairs: List[Dict[str, Any]] = []
    for row in rows:
        val = row.get(score_key)
        if val is None:
            continue
        hit = act_by_mal.get(str(row.get("mal_id") or "")) or act_by_al.get(str(row.get("anilist_id") or ""))
        if not hit:
            continue
        pred = float(val)
        act_raw = hit.get("cqi_rank")
        act = float(act_raw) if act_raw is not None else float(hit.get("cqi") or 0.0)
        preds.append(pred)
        actuals.append(act)
        pairs.append({"anilist_id": row.get("anilist_id"), "en": row.get("en"), "pred": round(pred, 2), "actual": round(act, 3), "error": round(act - pred, 3)})
    if not preds:
        return None, []
    n = len(preds)
    mae = round(sum(abs(p - a) for p, a in zip(preds, actuals, strict=True)) / n, 4)
    rmse = round(math.sqrt(sum((p - a) ** 2 for p, a in zip(preds, actuals, strict=True)) / n), 4)
    rho = _spearman(preds, actuals)
    tau = _kendall_tau(preds, actuals)
    top10 = _top_k_hit_rate(pairs, k=min(10, max(5, n // 3)))
    cal = _calibration_bins(pairs, n_bins=4)
    return {
        "matched_titles": n,
        "mae": mae,
        "rmse": rmse,
        "spearman_rho": rho,
        "kendall_tau": tau,
        "top_k": top10,
        "calibration_bins": cal,
    }, pairs


def _write_json(path: str, payload: Dict[str, Any]) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--freeze-v2", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--checkpoint", default="auto", choices=["auto", "week2", "week6", "final"])
    args = parser.parse_args()

    if args.freeze:
        if os.path.exists(T0_PATH) and not args.force:
            print(f"t=0 baseline already locked at {T0_PATH} (use --force to overwrite).")
        else:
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
            _write_json(T0_PATH, payload)
            print(f"Locked Winter 2027 t=0 baseline ({payload['predicted_titles']}/{payload['total_titles']} predicted, sha256={str(payload['sha256'])[:12]}...)")
        if not args.freeze_v2:
            return

    if args.freeze_v2:
        if os.path.exists(V2_T0_PATH) and not args.force:
            print(f"v2_t0 baseline already locked at {V2_T0_PATH} (use --force to overwrite).")
            return
        if not os.path.exists(V2_PATH):
            print(f"Missing {V2_PATH}; run scripts/build_winter_2027_v2.py first.")
            return
        v2 = json.load(open(V2_PATH, encoding="utf-8"))
        v2_items = v2.get("items") or []
        canonical_v2 = json.dumps(
            [{"anilist_id": x.get("anilist_id"), "mal_id": x.get("mal_id"), "v2_expectation": x.get("v2_expectation"), "risk_v2": x.get("risk_v2")} for x in v2_items],
            sort_keys=True,
            ensure_ascii=False,
        ).encode("utf-8")
        v2_payload = {
            "frozen_at": datetime.date.today().isoformat(),
            "season": v2.get("season") or "WINTER 2027",
            "model": v2.get("model") or "v2_empirical_bayes_shrinkage",
            "prior_mu0": v2.get("prior_mu0"),
            "t0_sha256": v2.get("t0_sha256"),
            "sha256": hashlib.sha256(canonical_v2).hexdigest(),
            "total_titles": len(v2_items),
            "predicted_titles": sum(1 for x in v2_items if x.get("v2_expectation") is not None),
            "items": [
                {
                    "anilist_id": x.get("anilist_id"),
                    "mal_id": x.get("mal_id"),
                    "en": x.get("en"),
                    "studio": x.get("studio"),
                    "studio_works": x.get("studio_works"),
                    "v2_expectation": x.get("v2_expectation"),
                    "t0_expectation": x.get("t0_expectation"),
                    "risk_v2": x.get("risk_v2"),
                }
                for x in v2_items
            ],
        }
        _write_json(V2_T0_PATH, v2_payload)
        print(f"Locked Winter 2027 v2_t0 baseline ({v2_payload['predicted_titles']}/{v2_payload['total_titles']} predicted, sha256={str(v2_payload['sha256'])[:12]}...)")
        return

    if not os.path.exists(T0_PATH):
        print("No t=0 baseline found; run with --freeze first.")
        return

    t0 = json.load(open(T0_PATH, encoding="utf-8"))
    v2_t0 = json.load(open(V2_T0_PATH, encoding="utf-8")) if os.path.exists(V2_T0_PATH) else None

    if not os.path.exists(ACTUAL_PATH):
        report: Dict[str, Any] = {
            "status": "pending_airing",
            "frozen_at": t0.get("frozen_at"),
            "sha256": t0.get("sha256"),
            "predicted_titles": t0.get("predicted_titles"),
            "v2_frozen_at": v2_t0.get("frozen_at") if v2_t0 else None,
            "v2_sha256": v2_t0.get("sha256") if v2_t0 else None,
            "v2_predicted_titles": v2_t0.get("predicted_titles") if v2_t0 else None,
            "checkpoints": [
                {"id": "week2", "label": "Week 2 (mid-Jan 2027)", "status": "pending"},
                {"id": "week6", "label": "Week 6 (mid-Feb 2027)", "status": "pending"},
                {"id": "final", "label": "Season Finale (Apr 2027)", "status": "pending"},
            ],
            "note": "Winter 2027 season has not aired yet; paired t0 vs v2_t0 evaluation activates automatically once season_2027_winter.json is built.",
        }
        _write_json(REPORT_PATH, report)
        _write_json(PUB_REPORT_PATH, report)
        print(f"PENDING: Winter 2027 t0 ({t0['frozen_at']}, {t0['predicted_titles']}) & v2_t0 ({v2_t0['frozen_at'] if v2_t0 else 'unlocked'}) ready.")
        return

    actual_items = json.load(open(ACTUAL_PATH, encoding="utf-8"))
    act_by_mal = {str(x.get("mal_id")): x for x in actual_items if x.get("mal_id")}
    act_by_al = {str(x.get("anilist_id") or x.get("id")): x for x in actual_items}

    t0_metrics, t0_pairs = _score_model(t0.get("items") or [], "expectation_index", act_by_mal, act_by_al)
    v2_metrics, v2_pairs = (
        _score_model(v2_t0.get("items") or [], "v2_expectation", act_by_mal, act_by_al)
        if v2_t0
        else (None, [])
    )

    mae = t0_metrics["mae"] if t0_metrics else 0.0
    rmse = t0_metrics["rmse"] if t0_metrics else 0.0
    rho = t0_metrics["spearman_rho"] if t0_metrics else 0.0
    matched_n = t0_metrics["matched_titles"] if t0_metrics else 0

    head_to_head: Optional[Dict[str, Any]] = None
    if t0_metrics and v2_metrics:
        head_to_head = {
            "t0": t0_metrics,
            "v2_t0": v2_metrics,
            "delta_rho_v2_minus_t0": round(v2_metrics["spearman_rho"] - t0_metrics["spearman_rho"], 4),
            "delta_mae_v2_minus_t0": round(v2_metrics["mae"] - t0_metrics["mae"], 4),
            "delta_rmse_v2_minus_t0": round(v2_metrics["rmse"] - t0_metrics["rmse"], 4),
            "leader": "v2_t0" if (v2_metrics["rmse"] < t0_metrics["rmse"] and v2_metrics["spearman_rho"] >= t0_metrics["spearman_rho"]) else ("t0" if t0_metrics["rmse"] < v2_metrics["rmse"] else "tie"),
        }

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
        "matched_titles": matched_n,
        "mae": mae,
        "rmse": rmse,
        "spearman_rho": rho,
        "kendall_tau": t0_metrics.get("kendall_tau") if t0_metrics else None,
        "top_k": t0_metrics.get("top_k") if t0_metrics else None,
        "v2_mae": v2_metrics["mae"] if v2_metrics else None,
        "v2_rmse": v2_metrics["rmse"] if v2_metrics else None,
        "v2_spearman_rho": v2_metrics["spearman_rho"] if v2_metrics else None,
        "v2_kendall_tau": v2_metrics.get("kendall_tau") if v2_metrics else None,
        "v2_top_k": v2_metrics.get("top_k") if v2_metrics else None,
    }
    ckpt_file = os.path.join(ckpt_dir, f"{ckpt_id}.json")
    # Preserve completed checkpoint snapshots immutably (unless --force) so week2 is never overwritten by week6.
    if not os.path.exists(ckpt_file) or args.force:
        _write_json(ckpt_file, ckpt_payload)
    else:
        print(f"Checkpoint snapshot {ckpt_id}.json already archived; preserving immutable snapshot.")

    checkpoints = []
    for cid, lbl in (("week2", "Week 2 (mid-Jan 2027)"), ("week6", "Week 6 (mid-Feb 2027)"), ("final", "Season Finale (Apr 2027)")):
        cp = os.path.join(ckpt_dir, f"{cid}.json")
        if os.path.exists(cp):
            cd = json.load(open(cp, encoding="utf-8"))
            checkpoints.append({
                "id": cid,
                "label": lbl,
                "status": "done",
                "mae": cd.get("mae"),
                "rmse": cd.get("rmse"),
                "spearman_rho": cd.get("spearman_rho"),
                "kendall_tau": cd.get("kendall_tau"),
                "top_k": cd.get("top_k"),
                "v2_mae": cd.get("v2_mae"),
                "v2_rmse": cd.get("v2_rmse"),
                "v2_spearman_rho": cd.get("v2_spearman_rho"),
                "v2_kendall_tau": cd.get("v2_kendall_tau"),
                "v2_top_k": cd.get("v2_top_k"),
                "date": cd.get("evaluated_at"),
            })
        else:
            checkpoints.append({"id": cid, "label": lbl, "status": "pending"})

    v2_by_id = {str(x.get("anilist_id")): x for x in v2_pairs}
    merged_pairs = []
    for p in sorted(t0_pairs, key=lambda x: -abs(x["error"]))[:12]:
        v2p = v2_by_id.get(str(p.get("anilist_id")))
        merged_pairs.append({
            **p,
            "v2_pred": v2p["pred"] if v2p else None,
            "v2_error": v2p["error"] if v2p else None,
        })

    report = {
        "status": "evaluated",
        "checkpoint": ckpt_id,
        "frozen_at": t0.get("frozen_at"),
        "sha256": t0.get("sha256"),
        "v2_frozen_at": v2_t0.get("frozen_at") if v2_t0 else None,
        "v2_sha256": v2_t0.get("sha256") if v2_t0 else None,
        "matched_titles": matched_n,
        "mae": mae,
        "rmse": rmse,
        "spearman_rho": rho,
        "head_to_head": head_to_head,
        "checkpoints": checkpoints,
        "pairs": merged_pairs,
    }
    _write_json(REPORT_PATH, report)
    _write_json(PUB_REPORT_PATH, report)
    print(f"EVALUATED [{ckpt_id}] n={matched_n}: t0(MAE={mae}, RMSE={rmse}, rho={rho})" + (f" vs v2_t0(MAE={v2_metrics['mae']}, RMSE={v2_metrics['rmse']}, rho={v2_metrics['spearman_rho']})" if v2_metrics else ""))


if __name__ == "__main__":
    main()
