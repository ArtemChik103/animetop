"""Extract compact per-title MAL historical reviews cache from data/real_mal_reviews.parquet for active candidate pools."""

import json
import os

import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET_PATH = os.path.join(BASE_DIR, "data", "real_mal_reviews.parquet")
CANDIDATES_DIR = os.path.join(BASE_DIR, "data", "candidates")
OUT_PATH = os.path.join(BASE_DIR, "data", "historical_reviews_cache.json")

ACTIVE_FILES = [
    "candidates_all_time.json",
    "candidates_2026_winter.json",
    "candidates_2026_spring.json",
    "candidates_2026_summer.json",
    "candidates_2026_fall.json",
    "candidates_2026_year.json",
    "candidates_2025_year.json",
    "candidates_2024_year.json",
    "candidates_2023_year.json",
    "candidates_2022_year.json",
    "candidates_2021_year.json",
    "candidates_2020_year.json",
]


def main() -> None:
    needed_mal_ids = set()
    for fn in ACTIVE_FILES:
        p = os.path.join(CANDIDATES_DIR, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for it in json.load(f):
                    if it.get("mal_id"):
                        needed_mal_ids.add(int(it["mal_id"]))

    df = pd.read_parquet(PARQUET_PATH)
    sub = df[df["work_id"].isin(needed_mal_ids)].copy()
    sub["post_time_str"] = pd.to_datetime(sub["post_time"]).dt.strftime("%Y-%m-%d")

    out = {}
    for mal_id, grp in sub.groupby("work_id"):
        grp_sorted = grp.sort_values("post_time")
        total_count = int(len(grp_sorted))
        # Take up to 60 evenly spaced / representative reviews to preserve full temporal & aspect coverage
        if total_count > 60:
            step = total_count / 60.0
            idxs = [int(i * step) for i in range(60)]
            sample = grp_sorted.iloc[idxs]
        else:
            sample = grp_sorted
        ratings = grp_sorted["rating"].dropna().astype(float).tolist()
        reviews = []
        for _, row in sample.iterrows():
            reviews.append({
                "source": "MyAnimeList",
                "rating": float(row["rating"]) if pd.notna(row["rating"]) else None,
                "score": float(row["rating"]) if pd.notna(row["rating"]) else None,
                "text": str(row["text"] or "")[:1800],
                "date": str(row["post_time_str"]),
                "upvotes": 0,
                "helpful_count": 0,
                "is_funny_dominated": False,
            })
        out[str(int(mal_id))] = {
            "mal_id": int(mal_id),
            "total_parquet_reviews": total_count,
            "all_ratings": ratings,
            "reviews": reviews,
        }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"Saved {len(out)} titles' historical reviews to {OUT_PATH}", flush=True)


if __name__ == "__main__":
    main()
