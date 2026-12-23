"""
Honest CQI — Reading Edition scoring core for Manga, Light Novels, Manhwa, Manhua & Web Novels.

Strictly zero-synthetic multi-platform calibration:
  - Uses ONLY real observed platform ratings (AniList, Shikimori/MAL, Bangumi, MangaDex).
  - Computes per-platform robust Z-scores (median / IQR-sigma) anchored to the Western reference scale.
  - Shrinks low-sample titles toward category prior mu_0 via Empirical Bayes.
  - Adds transparent reading retention (Dropped vs Active+Completed), serialization status,
    and sustained-length adjustments, plus 95% uncertainty interval and lower-bound cqi_rank.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

READING_CATEGORIES = ("manga", "light_novel", "manhwa", "manhua", "web_novel")


def classify_reading_category(item: Dict[str, Any]) -> str:
    """Classify a print/web media record into one of the 5 canonical reading categories."""
    country = str(item.get("country") or "JP").upper()
    fmt = str(item.get("format") or "MANGA").upper()
    source = str(item.get("source") or "").upper()
    tags_lower = {str(t).lower() for t in (item.get("tags_top") or [])}
    is_wn = bool(item.get("is_web_novel")) or source == "WEB_NOVEL" or "web novel" in tags_lower

    if fmt == "NOVEL":
        if is_wn:
            return "web_novel"
        if country == "KR":
            return "web_novel" if "web novel" in tags_lower else "manhwa"
        if country in ("CN", "TW"):
            return "web_novel" if "web novel" in tags_lower else "manhua"
        return "light_novel"
    if is_wn:
        return "web_novel"
    if country == "KR":
        return "manhwa"
    if country in ("CN", "TW"):
        return "manhua"
    return "manga"


def _robust_center_scale(vals: List[float]) -> Tuple[float, float]:
    if not vals:
        return 7.5, 0.6
    s = sorted(vals)
    n = len(s)
    med = s[n // 2] if n % 2 == 1 else 0.5 * (s[n // 2 - 1] + s[n // 2])
    q1 = s[max(0, int(0.25 * (n - 1)))]
    q3 = s[min(n - 1, int(0.75 * (n - 1)))]
    iqr_sigma = (q3 - q1) / 1.349
    if iqr_sigma < 0.15:
        mean = sum(s) / n
        var = sum((x - mean) ** 2 for x in s) / max(1, n - 1)
        iqr_sigma = max(0.20, math.sqrt(var))
    return med, iqr_sigma


def score_reading_catalog(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Score all reading items in-place (returning a new sorted list) with zero synthetic values.
    Expected optional platform scores per item under item["platforms"]:
      {"anilist": {"score": 0..10, "votes": int}, "shikimori": ..., "bangumi": ..., "mangadex": ...}
    """
    if not items:
        return []

    # Step 1: Fit robust per-platform Z-score parameters on observed real scores
    plat_keys = ("anilist", "shikimori", "bangumi", "mangadex")
    plat_stats: Dict[str, Tuple[float, float]] = {}
    for pk in plat_keys:
        vals = [
            float(it["platforms"][pk]["score"])
            for it in items
            if isinstance((it.get("platforms") or {}).get(pk), dict)
            and float((it["platforms"][pk].get("score") or 0)) > 0
        ]
        if len(vals) >= 10:
            plat_stats[pk] = _robust_center_scale(vals)
        elif vals:
            plat_stats[pk] = (sum(vals) / len(vals), 0.65)
        else:
            plat_stats[pk] = (7.5, 0.65)

    # Anchor scale to AniList/Shikimori combined spread
    ref_med = 0.5 * (plat_stats["anilist"][0] + plat_stats["shikimori"][0]) if plat_stats["shikimori"][0] else plat_stats["anilist"][0]
    ref_sd = 0.5 * (plat_stats["anilist"][1] + plat_stats["shikimori"][1]) if plat_stats["shikimori"][1] else plat_stats["anilist"][1]
    ref_sd = max(0.35, min(0.85, ref_sd))

    # Step 2: Assign category + compute category priors (purely on observed base averages)
    for it in items:
        it["reading_category"] = classify_reading_category(it)

    cat_vals: Dict[str, List[float]] = {c: [] for c in READING_CATEGORIES}
    for it in items:
        plats = it.get("platforms") or {}
        al = plats.get("anilist") or {}
        sc = float(al.get("score") or 0)
        if sc > 0:
            cat_vals.setdefault(it["reading_category"], []).append(sc)
    cat_prior: Dict[str, float] = {
        c: (sum(vs) / len(vs) if len(vs) >= 10 else ref_med)
        for c, vs in cat_vals.items()
    }

    # Step 3: Score each work
    scored: List[Dict[str, Any]] = []
    for raw in items:
        it = dict(raw)
        plats = it.get("platforms") or {}
        observed: List[str] = []
        west_z: List[float] = []
        east_z: List[float] = []
        z_map: Dict[str, float] = {}
        total_votes = 0

        for pk in plat_keys:
            ent = plats.get(pk)
            if not isinstance(ent, dict):
                continue
            sc = float(ent.get("score") or 0)
            if sc <= 0:
                continue
            votes = max(0, int(ent.get("votes") or 0))
            med, sd = plat_stats[pk]
            z = max(-3.5, min(3.5, (sc - med) / sd))
            z_map[pk] = round(z, 3)
            observed.append(pk)
            total_votes += votes
            if pk in ("anilist", "shikimori", "mangadex"):
                west_z.append(z)
            else:
                east_z.append(z)

        if not observed:
            continue

        # Balanced West/East blend (strictly 0 fake East when unobserved)
        zw = sum(west_z) / len(west_z) if west_z else None
        ze = sum(east_z) / len(east_z) if east_z else None
        if zw is not None and ze is not None:
            z_blend = 0.60 * zw + 0.40 * ze
        elif zw is not None:
            z_blend = zw
        else:
            z_blend = ze or 0.0

        raw_base = ref_med + ref_sd * z_blend
        prior = cat_prior.get(it["reading_category"], ref_med)
        pop_proxy = max(total_votes, int(it.get("popularity") or 0))
        # When an API omits vote counts (0), apply conservative fixed shrinkage (0.55)
        # without fabricating vote counts, while keeping genuine score ordering intact.
        shrink_w = pop_proxy / (pop_proxy + 12_000.0) if pop_proxy > 0 else 0.55
        shrunk_base = shrink_w * raw_base + (1.0 - shrink_w) * prior

        # Retention adjustment from AniList statusDistribution (real reader behavior)
        sd_map = it.get("status_dist") or {}
        n_comp = int(sd_map.get("COMPLETED") or 0)
        n_curr = int(sd_map.get("CURRENT") or 0)
        n_drop = int(sd_map.get("DROPPED") or 0)
        n_act = n_comp + n_curr + n_drop
        drop_rate: Optional[float] = round(n_drop / n_act, 4) if n_act >= 200 else None
        ret_adj = 0.0
        if drop_rate is not None:
            # Typical healthy manga/LN drop rate ~6-10%
            d_excess = drop_rate - 0.08
            if d_excess > 0.02:
                ret_adj = max(-0.22, -1.1 * (d_excess - 0.02))
            elif d_excess < -0.02:
                ret_adj = min(0.06, 0.55 * (-d_excess - 0.02))

        # Serialization stability adjustment
        status = str(it.get("status") or "").upper()
        if status == "FINISHED":
            status_adj = 0.06
        elif status == "CANCELLED":
            status_adj = -0.14
        elif status == "HIATUS":
            status_adj = -0.08
        else:
            status_adj = 0.0

        # Sustained length stability (small bonus for proven runs, mild penalty for ultra-short hype)
        chapters = int(it.get("chapters") or 0)
        volumes = int(it.get("volumes") or 0)
        len_adj = 0.0
        if status == "FINISHED" and (chapters >= 40 or volumes >= 6):
            len_adj = 0.04
        elif 0 < chapters <= 12 and status != "FINISHED":
            len_adj = -0.05

        cqi = max(1.0, min(10.0, shrunk_base + ret_adj + status_adj + len_adj))

        # Uncertainty & confidence tier
        n_plat = len(observed)
        se_plat = 0.14 / math.sqrt(n_plat)
        se_pop = 0.22 / math.sqrt(1.0 + pop_proxy / 8000.0)
        se_disagree = 0.0
        if len(z_map) >= 2:
            zv = list(z_map.values())
            zm = sum(zv) / len(zv)
            z_std = math.sqrt(sum((z - zm) ** 2 for z in zv) / len(zv))
            se_disagree = 0.08 * z_std
        se_total = round(math.sqrt(se_plat ** 2 + se_pop ** 2 + se_disagree ** 2), 3)
        cqi_rank = round(max(1.0, cqi - 0.40 * se_total), 3)

        conf_score = int(
            round(
                min(
                    100,
                    n_plat * 22 + min(22, math.log10(max(10, pop_proxy)) * 4.2) + (10 if drop_rate is not None else 0),
                )
            )
        )
        conf_tier = "high" if conf_score >= 76 and n_plat >= 3 else ("medium" if conf_score >= 52 and n_plat >= 2 else "low")

        # Anchor baseline comparison (AniList or Shikimori raw score)
        ref_raw = float((plats.get("shikimori") or {}).get("score") or (plats.get("anilist") or {}).get("score") or cqi)
        it["observed_platforms"] = observed
        it["z_scores"] = z_map
        it["east_z"] = round(ze, 3) if ze is not None else None
        it["west_z"] = round(zw, 3) if zw is not None else None
        it["drop_rate"] = drop_rate
        it["ret_adj"] = round(ret_adj, 3)
        it["status_adj"] = round(status_adj, 3)
        it["len_adj"] = round(len_adj, 3)
        it["cqi"] = round(cqi, 3)
        it["cqi_rank"] = cqi_rank
        it["delta_vs_ref"] = round(cqi_rank - ref_raw, 3)
        it["ref_score"] = round(ref_raw, 2)
        it["se_total"] = se_total
        it["ci_95"] = [round(max(1.0, cqi - 1.96 * se_total), 3), round(min(10.0, cqi + 1.96 * se_total), 3)]
        it["confidence_score"] = conf_score
        it["confidence_tier"] = conf_tier

        # Cross-media comparison if linked anime adaptation exists
        anime_link = it.get("anime_adaptation")
        if isinstance(anime_link, dict) and anime_link.get("cqi_rank") is not None:
            it["adaptation_delta"] = round(float(anime_link["cqi_rank"]) - cqi_rank, 3)
        else:
            it["adaptation_delta"] = None

        scored.append(it)

    scored.sort(key=lambda x: (x["cqi_rank"], x["cqi"], x.get("popularity") or 0), reverse=True)
    for idx, x in enumerate(scored, 1):
        x["global_rank"] = idx
    return scored
