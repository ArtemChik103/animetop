"""
Consolidated Seeded Bootstrap 95% CI Audit for headline AnimeTop v1.57-v1.59 claims:
  1. Within-franchise sequel decay (references franchise_sequel_decay_report.json CIs)
  2. ABSA 5D Ridge standardized betas (references absa_impact_report.json CIs)
  3. Reading->Anime adaptation delta (recomputed directly on 331+ paired titles)
  4. Standalone vs sequel CQI-MAL bias & TV vs ONA format delta (recomputed on catalog_index.json)
  5. Reading Edition Bangumi ZH vs AniList shift (recomputed on reading_catalog.json)
Writes public/data/bootstrap_ci_report.json.
"""

from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "data"
OUT = PUB / "bootstrap_ci_report.json"


def _boot_mean(vals: List[float], n_boot: int = 2000, seed: int = 42) -> Dict[str, Any]:
    if not vals:
        return {"n": 0, "mean": None, "ci95": [None, None], "significant_95": False}
    m = statistics.mean(vals)
    if len(vals) < 5:
        return {"n": len(vals), "mean": round(m, 4), "ci95": [None, None], "significant_95": False}
    rng = random.Random(seed)
    n = len(vals)
    boots = sorted(sum(vals[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    lo = boots[int(0.025 * n_boot)]
    hi = boots[int(0.975 * n_boot)]
    return {
        "n": n,
        "mean": round(m, 4),
        "std": round(statistics.pstdev(vals), 4),
        "ci95": [round(lo, 4), round(hi, 4)],
        "significant_95": bool((lo > 0 and hi > 0) or (lo < 0 and hi < 0)),
    }


def _boot_diff(a: List[float], b: List[float], n_boot: int = 2000, seed: int = 99) -> Dict[str, Any]:
    if len(a) < 5 or len(b) < 5:
        return {"n_a": len(a), "n_b": len(b), "diff": None, "ci95": [None, None], "significant_95": False}
    diff = statistics.mean(a) - statistics.mean(b)
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    boots = sorted(
        (sum(a[rng.randrange(na)] for _ in range(na)) / na) - (sum(b[rng.randrange(nb)] for _ in range(nb)) / nb)
        for _ in range(n_boot)
    )
    lo = boots[int(0.025 * n_boot)]
    hi = boots[int(0.975 * n_boot)]
    return {
        "n_a": na,
        "n_b": nb,
        "mean_a": round(statistics.mean(a), 4),
        "mean_b": round(statistics.mean(b), 4),
        "diff": round(diff, 4),
        "ci95": [round(lo, 4), round(hi, 4)],
        "significant_95": bool((lo > 0 and hi > 0) or (lo < 0 and hi < 0)),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((PUB / "catalog_index.json").read_text(encoding="utf-8"))
    rd = json.loads((PUB / "reading_catalog.json").read_text(encoding="utf-8"))
    seq_rep = json.loads((PUB / "franchise_sequel_decay_report.json").read_text(encoding="utf-8"))
    absa_rep = json.loads((PUB / "absa_impact_report.json").read_text(encoding="utf-8"))

    # 1. Standalone vs Sequel (CQI - MAL)
    standalone_delta = [
        float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi") or 0.0) - float(x.get("mal_score") or 0.0)
        for x in cat if (x.get("mal_score") or 0) > 0 and not (x.get("sequel_info") or {}).get("is_sequel")
    ]
    sequel_delta = [
        float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi") or 0.0) - float(x.get("mal_score") or 0.0)
        for x in cat if (x.get("mal_score") or 0) > 0 and (x.get("sequel_info") or {}).get("is_sequel")
    ]

    # 2. TV vs ONA format delta (CQI - MAL)
    tv_delta = [
        float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi") or 0.0) - float(x.get("mal_score") or 0.0)
        for x in cat if (x.get("mal_score") or 0) > 0 and x.get("format_type") == "tv_series"
    ]
    ona_delta = [
        float(x.get("cqi_rank") if x.get("cqi_rank") is not None else x.get("cqi") or 0.0) - float(x.get("mal_score") or 0.0)
        for x in cat if (x.get("mal_score") or 0) > 0 and x.get("format_type") == "ona_series"
    ]

    # 3. Reading -> Anime adaptation delta (paired titles observed in both)
    adapt_deltas = [
        float(x["adaptation_delta"])
        for x in rd
        if isinstance(x.get("anime_adaptation"), dict) and x.get("adaptation_delta") is not None
    ]

    # 4. Reading Edition Bangumi vs AniList raw score gap (same title)
    rd_bgm_al = [
        float(x["platforms"]["anilist"]["score"]) - float(x["platforms"]["bangumi"]["score"])
        for x in rd
        if isinstance((x.get("platforms") or {}).get("anilist"), dict)
        and isinstance((x.get("platforms") or {}).get("bangumi"), dict)
        and (x["platforms"]["anilist"].get("score") or 0) > 0
        and (x["platforms"]["bangumi"].get("score") or 0) > 0
    ]

    # Extract existing CIs from v1.57 reports
    seq_ov = seq_rep.get("overall_paired") or {}
    absa_ew = next((t for t in absa_rep.get("targets") or [] if t["id"] == "east_minus_west"), None)
    absa_dm = next((t for t in absa_rep.get("targets") or [] if t["id"] == "delta_vs_mal"), None)
    ew_anim = next((a for a in (absa_ew or {}).get("aspects") or [] if a["aspect"] == "animation"), None)
    dm_anim = next((a for a in (absa_dm or {}).get("aspects") or [] if a["aspect"] == "animation"), None)

    out = {
        "schema": "bootstrap_ci_summary_v1",
        "n_boot": 2000,
        "seed_policy": "deterministic seeded percentile bootstrap (2.5%, 97.5%)",
        "claims": {
            "standalone_vs_sequel_delta_cqi_minus_mal": _boot_diff(standalone_delta, sequel_delta, seed=101),
            "tv_vs_ona_delta_cqi_minus_mal": _boot_diff(tv_delta, ona_delta, seed=102),
            "reading_to_anime_adaptation_delta": _boot_mean(adapt_deltas, seed=103),
            "reading_anilist_minus_bangumi": _boot_mean(rd_bgm_al, seed=104),
            "within_franchise_sequel_d_cqi": {
                "n": seq_ov.get("n_pairs"),
                "mean": seq_ov.get("mean_d_cqi"),
                "ci95": seq_ov.get("d_cqi_ci95"),
                "source": "franchise_sequel_decay_report.json",
            },
            "within_franchise_sequel_d_cqi_ex_discount": {
                "n": seq_ov.get("n_pairs"),
                "mean": seq_ov.get("mean_d_cqi_ex_discount"),
                "ci95": seq_ov.get("d_cqi_ex_discount_ci95"),
                "source": "franchise_sequel_decay_report.json",
            },
            "within_franchise_sequel_d_mal": {
                "n": seq_ov.get("n_pairs"),
                "mean": seq_ov.get("mean_d_mal"),
                "ci95": seq_ov.get("d_mal_ci95"),
                "source": "franchise_sequel_decay_report.json",
            },
            "absa_animation_beta_on_ew_gap": {
                "n": (absa_ew or {}).get("n"),
                "beta_std": (ew_anim or {}).get("beta_std"),
                "ci95": (ew_anim or {}).get("ci95"),
                "significant_95": (ew_anim or {}).get("significant_95"),
                "source": "absa_impact_report.json",
            },
            "absa_animation_beta_on_delta_mal": {
                "n": (absa_dm or {}).get("n"),
                "beta_std": (dm_anim or {}).get("beta_std"),
                "ci95": (dm_anim or {}).get("ci95"),
                "significant_95": (dm_anim or {}).get("significant_95"),
                "source": "absa_impact_report.json",
            },
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print("[OK] Bootstrap 95% CI report saved:")
    for k, v in out["claims"].items():
        val = v.get("diff", v.get("mean", v.get("beta_std")))
        print(f"  {k:45s}: {val:+.4f} CI95={v.get('ci95')} (n={v.get('n', v.get('n_a'))})")


if __name__ == "__main__":
    main()
