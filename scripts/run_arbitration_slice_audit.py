"""Slice validity audit: compare 2M mean vs 3M median vs arbiter inside high-dispute genres/decades."""

from __future__ import annotations

import json
import os
import statistics
from typing import Any, Dict, List

from scipy.stats import spearmanr

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_PATH = os.path.join(BASE_DIR, "public", "data", "catalog_index.json")
LOOKUP_PATH = os.path.join(BASE_DIR, "public", "data", "absa_arbitration_lookup.json")
OUT_PATH = os.path.join(BASE_DIR, "public", "data", "absa_arbitration_slice_audit.json")


def _rho(xs: List[float], ys: List[float]) -> float | None:
    if len(xs) < 8:
        return None
    val = spearmanr(xs, ys).statistic
    if val != val:
        return None
    return round(float(val), 4)


def _eval_slice(label: str, items: List[Dict[str, Any]], arb_map: Dict[str, Any]) -> Dict[str, Any]:
    r_m2, r_m3, r_arb, r_rev = [], [], [], []
    e_m2, e_m3, e_arb, e_east = [], [], [], []
    votes = {"gemini": 0, "qwen": 0, "tie": 0}
    for it in items:
        mid = str(it.get("mal_id") or it.get("id") or "")
        arb = arb_map.get(mid)
        if not arb:
            continue
        q, g, a = float(arb["q"]), float(arb["g"]), float(arb["a"])
        m2 = (q + g) / 2.0
        m3 = float(statistics.median([q, g, a]))
        v = str(arb.get("v") or "tie")
        votes[v] = votes.get(v, 0) + 1
        rev = it.get("rev_adj")
        if rev is not None:
            r_m2.append(m2)
            r_m3.append(m3)
            r_arb.append(a)
            r_rev.append(float(rev))
        ez = (it.get("cultural") or {}).get("z_east")
        if ez is not None:
            e_m2.append(m2)
            e_m3.append(m3)
            e_arb.append(a)
            e_east.append(float(ez))
    return {
        "slice": label,
        "n_arbitrated": sum(votes.values()),
        "votes": votes,
        "vs_rev_adj": {
            "n": len(r_rev),
            "rho_2m_mean": _rho(r_m2, r_rev),
            "rho_3m_median": _rho(r_m3, r_rev),
            "rho_arbiter": _rho(r_arb, r_rev),
        },
        "vs_east_z": {
            "n": len(e_east),
            "rho_2m_mean": _rho(e_m2, e_east),
            "rho_3m_median": _rho(e_m3, e_east),
            "rho_arbiter": _rho(e_arb, e_east),
        },
    }


def main() -> None:
    cat: List[Dict[str, Any]] = json.load(open(CATALOG_PATH, encoding="utf-8"))
    arb_map: Dict[str, Any] = json.load(open(LOOKUP_PATH, encoding="utf-8"))

    slices = [
        ("ALL_DISPUTES", cat),
        ("Horror", [x for x in cat if "Horror" in (x.get("genres") or [])]),
        ("Ecchi", [x for x in cat if "Ecchi" in (x.get("genres") or [])]),
        ("Mecha", [x for x in cat if "Mecha" in (x.get("genres") or [])]),
        ("Action", [x for x in cat if "Action" in (x.get("genres") or [])]),
        ("2020s", [x for x in cat if str(x.get("year") or "").isdigit() and int(x["year"]) >= 2020]),
        ("Pre-2010", [x for x in cat if str(x.get("year") or "").isdigit() and int(x["year"]) < 2010]),
    ]
    results = [_eval_slice(lbl, sub, arb_map) for lbl, sub in slices]
    out = {"slices": results}
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    os.replace(tmp, OUT_PATH)
    print(f"[OK] Arbitration slice audit written ({len(results)} slices) -> {OUT_PATH}")
    for r in results:
        print(f"  {r['slice']:12s} n={r['n_arbitrated']:3d} votes={r['votes']} | rev: 2M={r['vs_rev_adj']['rho_2m_mean']} 3M={r['vs_rev_adj']['rho_3m_median']} | east: 2M={r['vs_east_z']['rho_2m_mean']} 3M={r['vs_east_z']['rho_3m_median']}")


if __name__ == "__main__":
    main()
