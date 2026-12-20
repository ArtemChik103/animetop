"""
Cross-Platform Review Aggregator for AnimeTop.
Unifies reviews and scores strictly across genuinely observed platforms
(MyAnimeList, AniList, and Bangumi/Filmarks only when observed).
"""

import math
from typing import Any, Dict, List, Optional

from ..core.cultural import calibrate_score_to_mal_scale


class CrossPlatformAggregator:
    """Aggregates and normalizes reviews across observed ecosystems."""

    @classmethod
    def build_cross_platform_profile(
        cls,
        mal_id: int,
        title_en: str,
        title_jp: str,
        mal_score: float,
        mal_reviews: List[Dict[str, Any]],
        cultural_meta: Optional[Dict[str, Any]] = None,
        genres: Optional[List[str]] = None,
        studio: str = "",
        quote: str = "",
        quote_user: str = "",
        rev_score: Optional[float] = None,
        n_revs: Optional[int] = None,
    ) -> Dict[str, Any]:
        meta = cultural_meta or {}
        al_score = meta.get("anilist")
        bgm_score = meta.get("bangumi")
        anidb_score = meta.get("anidb")
        film_score = meta.get("filmarks")
        effective_rev_score = float(rev_score) if rev_score is not None else mal_score

        clean_mal_reviews = []
        for r in (mal_reviews or [])[:3]:
            clean_mal_reviews.append({
                "source": "MyAnimeList",
                "user": r.get("username") or r.get("user") or "MAL Reviewer",
                "score": float(r.get("score") or r.get("rating") or effective_rev_score),
                "text": str(r.get("text") or "")[:350] + ("..." if len(str(r.get("text") or "")) > 350 else ""),
                "upvotes": int(r.get("helpful_count") or r.get("helpful") or 0),
            })

        mal_review_item = clean_mal_reviews[0] if clean_mal_reviews else {
            "text": quote or "",
            "user": quote_user or "MAL Community",
            "score": mal_score,
            "upvotes": 0,
        }

        quotes: Dict[str, Any] = {
            "mal": mal_review_item["text"],
            "mal_user": mal_review_item["user"],
            "mal_score": mal_review_item.get("score", mal_score),
            "mal_upvotes": mal_review_item.get("upvotes", 0),
            "western": mal_review_item["text"],
            "western_user": mal_review_item["user"],
        }

        platforms: Dict[str, Any] = {
            "mal": {
                "score": mal_score,
                "reviews_count": n_revs if n_revs is not None else len(mal_reviews or []),
                "reviews": clean_mal_reviews,
            }
        }
        if al_score is not None:
            platforms["anilist"] = {"score": round(float(al_score), 2), "reviews_count": 0, "reviews": []}
            quotes["anilist_score"] = round(float(al_score), 2)
        if bgm_score is not None:
            platforms["bangumi"] = {"score": round(float(bgm_score), 2), "reviews_count": 0, "reviews": []}
            quotes["chinese_score"] = round(float(bgm_score), 2)
        if anidb_score is not None:
            platforms["anidb"] = {"score": round(float(anidb_score), 2), "reviews_count": 0, "reviews": []}
            quotes["anidb_score"] = round(float(anidb_score), 2)
        if film_score is not None:
            platforms["filmarks"] = {
                "score_5": round(float(film_score), 2),
                "score_10": round(float(film_score) * 2.0, 2),
                "reviews_count": 0,
                "reviews": [],
            }
            quotes["japanese_score_5"] = round(float(film_score), 2)

        return {"platforms": platforms, "quotes": quotes}

    @classmethod
    def calculate_cross_platform_consensus(cls, platforms: Dict[str, Any]) -> Dict[str, Any]:
        cal_scores: Dict[str, float] = {}
        raw_avgs: Dict[str, float] = {}
        total_reviews = 0

        for plat_name, p_data in platforms.items():
            if not isinstance(p_data, dict):
                continue
            total_reviews += int(p_data.get("reviews_count") or 0)
            if plat_name == "filmarks":
                sc_5 = p_data.get("score_5")
                if sc_5 is not None and float(sc_5) > 0:
                    raw_avgs["filmarks"] = round(float(sc_5) * 2.0, 2)
                    cal_scores["filmarks"] = calibrate_score_to_mal_scale(float(sc_5), "filmarks")
            else:
                sc = p_data.get("score")
                if sc is not None and float(sc) > 0:
                    raw_avgs[plat_name] = round(float(sc), 2)
                    cal_scores[plat_name] = calibrate_score_to_mal_scale(float(sc), plat_name)

        if not cal_scores:
            return {
                "composite_rev_score": 7.50,
                "total_reviews": total_reviews,
                "cross_sigma": 0.0,
                "weights": {},
                "calibrated_scores": {},
                "platform_averages": {},
            }

        priors = {"mal": 0.45, "anilist": 0.35, "bangumi": 0.25, "anidb": 0.20, "filmarks": 0.20}
        avail_w = {k: priors.get(k, 0.25) for k in cal_scores}
        w_sum = sum(avail_w.values()) or 1.0
        norm_w = {k: v / w_sum for k, v in avail_w.items()}
        comp = round(sum(norm_w[k] * cal_scores[k] for k in cal_scores), 3)
        vals = list(cal_scores.values())
        mean_v = sum(vals) / len(vals)
        cross_sigma = round(math.sqrt(sum((v - mean_v) ** 2 for v in vals) / len(vals)), 3)

        return {
            "composite_rev_score": comp,
            "total_reviews": total_reviews,
            "cross_sigma": cross_sigma,
            "weights": {k: round(v, 3) for k, v in norm_w.items()},
            "calibrated_scores": {k: round(v, 2) for k, v in cal_scores.items()},
            "platform_averages": raw_avgs,
        }
