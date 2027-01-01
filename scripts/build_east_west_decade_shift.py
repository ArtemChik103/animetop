"""
East-West Cultural Gap Decade-Shift Audit (`public/data/east_west_decade_shift.json`).

Measures the dramatic 60-year sign reversal of `z_east - z_west` across 1960s-2020s
with 2,000x seeded bootstrap 95% CIs and confounder controls:
  - All observed titles with both z_east and z_west
  - Standalone-only vs Sequel-only (controls for modern sequel hype)
  - Full-coverage obs=5 only (controls for missing-platform selection)
  - Top-5 genres (Drama, Action, Comedy, Fantasy, Sci-Fi)
  - Formal bootstrap difference test: 2020s minus 1990s

Strictly observed real data only. Zero synthetic scores.
"""

from __future__ import annotations

import datetime
import json
import random
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "east_west_decade_shift.json"
DECADES = (1960, 1970, 1980, 1990, 2000, 2010, 2020)
TOP_GENRES = ("Drama", "Action", "Comedy", "Fantasy", "Sci-Fi")


def _boot_mean_ci(vals: List[float], seed: int = 42, n_boot: int = 2000) -> Tuple[float, float, float]:
    if not vals:
        return 0.0, 0.0, 0.0
    m = sum(vals) / len(vals)
    if len(vals) == 1:
        return round(m, 4), round(m, 4), round(m, 4)
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return round(m, 4), round(means[int(0.025 * (n_boot - 1))], 4), round(means[int(0.975 * (n_boot - 1))], 4)


def _boot_diff_ci(a: List[float], b: List[float], seed: int = 77, n_boot: int = 2000) -> Dict[str, Any]:
    if not a or not b:
        return {"diff": 0.0, "ci95": [0.0, 0.0]}
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    diff = (sum(a) / na) - (sum(b) / nb)
    diffs = sorted(
        (sum(a[rng.randrange(na)] for _ in range(na)) / na) - (sum(b[rng.randrange(nb)] for _ in range(nb)) / nb)
        for _ in range(n_boot)
    )
    return {
        "diff": round(diff, 4),
        "ci95": [round(diffs[int(0.025 * (n_boot - 1))], 4), round(diffs[int(0.975 * (n_boot - 1))], 4)],
    }


def _ew_gap(x: Dict[str, Any]) -> float | None:
    cul = x.get("cultural") or {}
    ze, zw = cul.get("z_east"), cul.get("z_west")
    if ze is None or zw is None:
        return None
    return float(ze) - float(zw)


def _is_sequel(x: Dict[str, Any]) -> bool:
    sq = x.get("sequel_info") or {}
    return bool(isinstance(sq, dict) and sq.get("is_sequel"))


def _genres(x: Dict[str, Any]) -> set[str]:
    g = x.get("genres") or []
    if isinstance(g, str):
        return {tok.strip() for tok in g.split(",") if tok.strip()}
    return {str(tok).strip() for tok in g if str(tok).strip()}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat: List[Dict[str, Any]] = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))

    by_decade: List[Dict[str, Any]] = []
    gaps_by_dec: Dict[int, List[float]] = {}
    st_by_dec: Dict[int, List[float]] = {}
    sq_by_dec: Dict[int, List[float]] = {}
    o5_by_dec: Dict[int, List[float]] = {}

    for dec in DECADES:
        sub = [x for x in cat if dec <= int(x.get("year") or 0) <= dec + 9 and _ew_gap(x) is not None]
        g_all = [_ew_gap(x) for x in sub if _ew_gap(x) is not None]
        g_st = [_ew_gap(x) for x in sub if not _is_sequel(x) and _ew_gap(x) is not None]
        g_sq = [_ew_gap(x) for x in sub if _is_sequel(x) and _ew_gap(x) is not None]
        g_o5 = [_ew_gap(x) for x in sub if len((x.get("cultural") or {}).get("observed_platforms") or []) == 5 and _ew_gap(x) is not None]
        gaps_by_dec[dec] = [v for v in g_all if v is not None]
        st_by_dec[dec] = [v for v in g_st if v is not None]
        sq_by_dec[dec] = [v for v in g_sq if v is not None]
        o5_by_dec[dec] = [v for v in g_o5 if v is not None]

        m_a, lo_a, hi_a = _boot_mean_ci(gaps_by_dec[dec], seed=dec)
        m_st, lo_st, hi_st = _boot_mean_ci(st_by_dec[dec], seed=dec + 1)
        m_sq, lo_sq, hi_sq = _boot_mean_ci(sq_by_dec[dec], seed=dec + 2)
        m_o5, lo_o5, hi_o5 = _boot_mean_ci(o5_by_dec[dec], seed=dec + 3)
        by_decade.append({
            "decade": f"{dec}s",
            "n": len(gaps_by_dec[dec]),
            "all": {"mean": m_a, "ci95": [lo_a, hi_a]},
            "standalone": {"n": len(st_by_dec[dec]), "mean": m_st, "ci95": [lo_st, hi_st]},
            "sequel": {"n": len(sq_by_dec[dec]), "mean": m_sq, "ci95": [lo_sq, hi_sq]},
            "obs5": {"n": len(o5_by_dec[dec]), "mean": m_o5, "ci95": [lo_o5, hi_o5]},
            "east_higher_pct": round(100.0 * sum(1 for v in gaps_by_dec[dec] if v > 0) / max(1, len(gaps_by_dec[dec])), 1),
        })

    by_genre_shift: List[Dict[str, Any]] = []
    for g in TOP_GENRES:
        pre = [_ew_gap(x) for x in cat if 1990 <= int(x.get("year") or 0) <= 1999 and g in _genres(x) and _ew_gap(x) is not None]
        mod = [_ew_gap(x) for x in cat if 2020 <= int(x.get("year") or 0) <= 2026 and g in _genres(x) and _ew_gap(x) is not None]
        p_vals = [v for v in pre if v is not None]
        m_vals = [v for v in mod if v is not None]
        mp, _, _ = _boot_mean_ci(p_vals, seed=400 + len(g))
        mm, _, _ = _boot_mean_ci(m_vals, seed=500 + len(g))
        by_genre_shift.append({
            "genre": g,
            "n_1990s": len(p_vals),
            "mean_1990s": mp,
            "n_2020s": len(m_vals),
            "mean_2020s": mm,
            "shift_2020s_minus_1990s": _boot_diff_ci(m_vals, p_vals, seed=600 + len(g)),
        })

    payload = {
        "schema": "east_west_decade_shift_v1",
        "generated_at": datetime.date.today().isoformat(),
        "bootstrap_iters": 2000,
        "total_titles_with_ew": sum(len(v) for v in gaps_by_dec.values()),
        "shift_2020s_vs_1990s_all": _boot_diff_ci(gaps_by_dec[2020], gaps_by_dec[1990], seed=101),
        "shift_2020s_vs_1990s_standalone": _boot_diff_ci(st_by_dec[2020], st_by_dec[1990], seed=102),
        "shift_2020s_vs_1990s_sequel": _boot_diff_ci(sq_by_dec[2020], sq_by_dec[1990], seed=103),
        "shift_2020s_vs_1990s_obs5": _boot_diff_ci(o5_by_dec[2020], o5_by_dec[1990], seed=104),
        "by_decade": by_decade,
        "genre_shifts_1990s_to_2020s": by_genre_shift,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    sh_all = payload["shift_2020s_vs_1990s_all"]
    sh_st = payload["shift_2020s_vs_1990s_standalone"]
    sh_o5 = payload["shift_2020s_vs_1990s_obs5"]
    print(
        f"[OK] Wrote {OUT.relative_to(ROOT)}: n={payload['total_titles_with_ew']}, "
        f"2020s-1990s all={sh_all['diff']:+.4f} {sh_all['ci95']}, "
        f"standalone={sh_st['diff']:+.4f}, obs5={sh_o5['diff']:+.4f}"
    )


if __name__ == "__main__":
    main()
