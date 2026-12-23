"""
Master Build Script for AnimeTop All-Time Top 100 and Multi-Season Collections (2020-2026).
Runs all 12 collections through the Honest CQI statistical pipeline.
Outputs to data/collections/ and public/data/collections/.
"""

import concurrent.futures
import json
import os
import re
import sys
import time
from typing import Any, Dict, List, Optional

try:
    import orjson as _orjson
except ImportError:
    _orjson = None  # type: ignore[assignment]

# Ensure src is in python path
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_dir = os.path.join(base_dir, "src")
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

from animetop.core.classification import is_mv_or_promo_short
from animetop.core.edt import apply_cohort_edt_quantiles
from animetop.core.enricher import enrich_dataset, strip_heavy_frontend_fields
from animetop.data_catalog.all_time_catalog import get_all_time_top100_raw
from animetop.data_catalog.raw_historical_catalog import (
    get_fall_2026_ongoing_raw,
    get_spring_2026_raw,
    get_summer_2026_candidates,
    get_winter_2026_raw,
    get_year_top_raw,
)
from animetop.generator.xml_exporter import generate_mal_xml

CANDIDATE_FILE_MAP = {
    "all-time": "candidates_all_time.json",
    "2026-winter": "candidates_2026_winter.json",
    "2026-spring": "candidates_2026_spring.json",
    "2026-summer": "candidates_2026_summer.json",
    "2026-fall": "candidates_2026_fall.json",
    "2026-year": "candidates_2026_year.json",
    "2025-year": "candidates_2025_year.json",
    "2024-year": "candidates_2024_year.json",
    "2023-year": "candidates_2023_year.json",
    "2022-year": "candidates_2022_year.json",
    "2021-year": "candidates_2021_year.json",
    "2020-year": "candidates_2020_year.json",
    "2019-year": "candidates_2019_year.json",
    "2018-year": "candidates_2018_year.json",
    "2017-year": "candidates_2017_year.json",
    "2016-year": "candidates_2016_year.json",
    "2015-year": "candidates_2015_year.json",
}


def ensure_dirs(dirs: List[str]):
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def _norm_title_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())


def deduplicate_and_validate_candidates(
    raw_items: List[Dict[str, Any]],
    season: Optional[str],
    target_year: Optional[int],
    collection_id: str,
) -> List[Dict[str, Any]]:
    """Enforce zero duplicates and accurate season/year membership without dropping 2-cour carryovers."""
    seen_ids = set()
    seen_mal = set()
    seen_al = set()
    seen_titles = set()
    seen_dd_poster_md5 = set()
    cleaned: List[Dict[str, Any]] = []

    for it in raw_items:
        eid = it.get("id")
        if not eid:
            continue
        mal_id = it.get("mal_id")
        al_id = it.get("anilist_id")
        title = str(it.get("en") or it.get("title") or "").strip()
        tkey = _norm_title_key(title)

        if eid in seen_ids or (mal_id and mal_id in seen_mal) or (al_id and al_id in seen_al) or (tkey and tkey in seen_titles):
            continue

        # Keep canonical leaderboards free of MVs, teaser PVs, trailers, and 1-ep gacha promo shorts
        if is_mv_or_promo_short(it):
            continue

        # Guard against multi-arc donghua entries sharing the exact same poster (e.g. Douluo Dalu mini-arcs)
        if title.lower().startswith("douluo dalu:"):
            import hashlib as _hashlib
            p_cand = os.path.join(base_dir, "public", "posters", f"{eid}.jpg")
            a_cand = os.path.join(base_dir, "data", "posters_archive", f"{eid}.jpg")
            p_file = p_cand if os.path.exists(p_cand) else (a_cand if os.path.exists(a_cand) else "")
            if p_file:
                with open(p_file, "rb") as pf:
                    p_md5 = _hashlib.md5(pf.read()).hexdigest()
                if p_md5 in seen_dd_poster_md5:
                    continue
                seen_dd_poster_md5.add(p_md5)

        # Validate release year strictly on annual collections (all-time & 2026 seasons allow cross-year/2-cour)
        rel_year = it.get("release_year") or it.get("year")
        if collection_id.endswith("-year") and target_year and rel_year and int(rel_year) != int(target_year):
            continue

        # Ensure 2026 seasonal carryovers specify this season when airing_seasons_2026 is attached
        airing_2026 = it.get("airing_seasons_2026")
        if season and isinstance(airing_2026, list) and airing_2026 and season not in airing_2026:
            continue

        seen_ids.add(eid)
        if mal_id:
            seen_mal.add(mal_id)
        if al_id:
            seen_al.add(al_id)
        if tkey:
            seen_titles.add(tkey)
        cleaned.append(it)

    return cleaned


def build_collection(collection_id: str, raw_items: List[Dict[str, Any]], max_items: int = 50, posters_cache: Dict[str, str] = None, season: Optional[str] = None, year: Any = None, max_workers: int = 1) -> List[Dict[str, Any]]:
    print(f"Building collection '{collection_id}' ({len(raw_items)} candidates, target {max_items})...")
    target_year = year if isinstance(year, int) else None
    sanitized = deduplicate_and_validate_candidates(raw_items, season, target_year, collection_id)

    # Full enrichment through the Honest CQI pipeline on ALL candidates
    enriched = enrich_dataset(sanitized, max_workers=max_workers)

    # Sort monotonically by conservative ranking score CQI_rank (= mu - k * SE_total)
    enriched.sort(key=lambda x: (x.get("cqi_rank", x.get("cqi", 0)), x.get("cqi", 0), x.get("mal_score", 0)), reverse=True)
    selected = enriched[:max_items]
    apply_cohort_edt_quantiles(selected, top_fraction=0.12)

    for idx, it in enumerate(selected, 1):
        it["rank"] = idx
        it["quality_rank"] = idx
        it["is_curated_top20"] = bool(idx <= 20)
        it["collection_id"] = collection_id
        if not it.get("ru"):
            it["ru"] = it.get("en") or it.get("title") or ""

        # Preserve true release_season & release_year while setting collection context season/year
        if season:
            if not it.get("release_season"):
                it["release_season"] = season
            if not it.get("release_year"):
                it["release_year"] = target_year or 2026
            it["season"] = season
            it["year"] = target_year or 2026
        elif target_year:
            it["year"] = target_year
            if not it.get("release_year"):
                it["release_year"] = target_year
            if not it.get("season"):
                it["season"] = it.get("release_season") or "annual"
            if not it.get("release_season"):
                it["release_season"] = "annual"
        else:
            # all-time: ensure year aligns with actual release_year rather than leaking 2026
            ry = it.get("release_year") or it.get("year")
            if ry and ry != "All-Time":
                it["year"] = ry
                it["release_year"] = ry

        # Assign verified authentic local poster first, then cache/CDN fallback
        title = it.get("en", "")
        eid = it.get("id")
        local_rel = f"/posters/{eid}.jpg"
        local_abs = os.path.join(base_dir, "public", "posters", f"{eid}.jpg")

        if os.path.exists(local_abs) and os.path.getsize(local_abs) > 1500:
            it["poster"] = local_rel
            it["image"] = local_rel
        elif it.get("poster") and str(it.get("poster")).startswith("/posters/"):
            existing_local = os.path.join(base_dir, "public", str(it.get("poster")).lstrip("/"))
            if os.path.exists(existing_local) and os.path.getsize(existing_local) > 1500:
                it["image"] = it["poster"]
        elif posters_cache and title in posters_cache and posters_cache[title]:
            it["poster"] = posters_cache[title]
            it["image"] = posters_cache[title]
        elif it.get("poster") and ("anilistcdn" in str(it.get("poster")) or "cdn.myanimelist.net" in str(it.get("poster"))):
            it["image"] = it["poster"]

    return selected


def _dump_json_fast(path: str, payload: Any, pretty: bool = False) -> None:
    tmp_path = f"{path}.{os.getpid()}.tmp"
    if _orjson is not None:
        opts = _orjson.OPT_INDENT_2 if pretty else 0
        raw = _orjson.dumps(payload, option=opts)
        with open(tmp_path, "wb") as bf:
            bf.write(raw)
    else:
        with open(tmp_path, "w", encoding="utf-8") as f:
            if pretty:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            else:
                json.dump(payload, f, ensure_ascii=False)
    for attempt in range(5):
        try:
            os.replace(tmp_path, path)
            return
        except OSError:
            if attempt >= 4:
                raise
            time.sleep(0.2 * (attempt + 1))


def _load_json_fast(path: str) -> Any:
    if _orjson is not None:
        with open(path, "rb") as bf:
            return _orjson.loads(bf.read())
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _load_raw_candidates_for_spec(spec: Dict[str, Any], cand_dir: str) -> List[Dict[str, Any]]:
    cid = spec["id"]
    cand_name = CANDIDATE_FILE_MAP.get(cid)
    cand_path = os.path.join(cand_dir, cand_name) if cand_name else None
    if cand_path and os.path.exists(cand_path):
        raw = _load_json_fast(cand_path)
        print(f"Loaded {len(raw)} candidates from {cand_name}")
        return raw
    if cid == "all-time":
        return get_all_time_top100_raw()
    if cid == "2026-winter":
        return get_winter_2026_raw()
    if cid == "2026-spring":
        return get_spring_2026_raw()
    if cid == "2026-summer":
        return get_summer_2026_candidates()
    if cid == "2026-fall":
        return get_fall_2026_ongoing_raw()
    if cid in ("era-2010s", "era-2000s", "era-classic"):
        al_cache = _load_json_fast(os.path.join(base_dir, "data", "anilist_metadata_cache.json"))
        all_time_raw = _load_raw_candidates_for_spec({"id": "all-time"}, cand_dir)
        y_min, y_max = (2010, 2019) if cid == "era-2010s" else ((2000, 2009) if cid == "era-2000s" else (1970, 1999))
        filtered = []
        for it in all_time_raw:
            ae = al_cache.get(str(it.get("anilist_id") or it.get("id"))) or {}
            y = (ae.get("startDate") or {}).get("year") or it.get("release_year") or it.get("year")
            if y and str(y).isdigit() and y_min <= int(y) <= y_max:
                filtered.append(it)
        print(f"Loaded {len(filtered)} era candidates ({y_min}-{y_max}) for {cid}")
        return filtered
    return get_year_top_raw(int(spec["year"]))


def _process_single_collection_worker(args: tuple[Dict[str, Any], Dict[str, str], str, str, str, int]) -> Dict[str, Any]:
    spec, posters_cache, cand_dir, data_coll_dir, public_coll_dir, item_workers = args
    cid = spec["id"]
    fname = spec["file_name"]
    raw = _load_raw_candidates_for_spec(spec, cand_dir)
    enriched = build_collection(
        cid,
        raw,
        max_items=spec["target_count"],
        posters_cache=posters_cache,
        season=spec.get("season"),
        year=spec.get("year"),
        max_workers=item_workers,
    )

    # Save full audit dataset to data/collections/
    data_out_path = os.path.join(data_coll_dir, fname)
    _dump_json_fast(data_out_path, enriched, pretty=True)

    # Save lean UI-ready copy to public/data/collections/
    lean_enriched = strip_heavy_frontend_fields(enriched)
    pub_out_path = os.path.join(public_coll_dir, fname)
    _dump_json_fast(pub_out_path, lean_enriched, pretty=False)

    # Sync canonical Summer 2026 to data/anime_top50_enriched.json and export assets
    if cid == "2026-summer":
        canonical_path = os.path.join(base_dir, "data", "anime_top50_enriched.json")
        _dump_json_fast(canonical_path, enriched, pretty=True)
        pub_export_json = os.path.join(base_dir, "public", "animetop_export.json")
        _dump_json_fast(pub_export_json, lean_enriched, pretty=False)
        pub_export_xml = os.path.join(base_dir, "public", "animetop_export.xml")
        xml_content = generate_mal_xml(enriched, collection_label=spec["label"])
        with open(pub_export_xml, "w", encoding="utf-8") as xf:
            xf.write(xml_content)

    avg_cqi = round(sum(x.get("cqi", 0) for x in enriched) / len(enriched), 3) if enriched else 0.0
    top_title = enriched[0].get("en", "Unknown") if enriched else ""
    print(f"[OK] Saved {len(enriched)} items for {cid} -> {fname} (Top 1: {top_title}, Avg CQI: {avg_cqi})")

    return {
        "id": cid,
        "file_name": fname,
        "url": f"/data/collections/{fname}",
        "label": spec["label"],
        "group": spec["group"],
        "type": spec["type"],
        "icon": spec["icon"],
        "year": spec["year"],
        "season": spec["season"],
        "status": spec["status"],
        "status_badge": spec["status_badge"],
        "description": spec["description"],
        "items_count": len(enriched),
        "avg_cqi": avg_cqi,
        "top_title": top_title,
    }


def main():
    data_coll_dir = os.path.join(base_dir, "data", "collections")
    public_coll_dir = os.path.join(base_dir, "public", "data", "collections")
    ensure_dirs([data_coll_dir, public_coll_dir])

    # 1. Define all 12 collections specifications
    collections_specs = [
        # 1. All-Time Top 500
        {
            "id": "all-time",
            "file_name": "all_time_top100.json",
            "label": "Топ-500 всех времён",
            "group": "all_time",
            "type": "all_time",
            "icon": "",
            "year": "All-Time",
            "season": None,
            "status": "Hall of Fame",
            "status_badge": "Золотой фонд аниме",
            "description": "500 лучших аниме в истории по версии Honest CQI v1.13 с 5-платформенной калибровкой (MAL, AniList, Bangumi, AniDB, Filmarks), воронкой франшиз и 2-модельным слепым ансамблем LLM-ABSA.",
            "target_count": 500,
            "raw_loader": get_all_time_top100_raw,
        },
        # 2. 2026 Seasons (Winter, Spring, Summer, Fall)
        {
            "id": "2026-winter",
            "file_name": "season_2026_winter.json",
            "label": "Зима 2026",
            "group": "season_2026",
            "type": "season",
            "icon": "",
            "year": 2026,
            "season": "winter",
            "status": "Finished Airing",
            "status_badge": "Сезон завершён",
            "description": "Аудит сезона Зима 2026: Вечная ведьма (Journal with Witch), Звёздное дитя 3, Медалистка 2, Адский рай 2, Фрирен 2 и Магическая битва 3.",
            "target_count": 50,
            "raw_loader": get_winter_2026_raw,
        },
        {
            "id": "2026-spring",
            "file_name": "season_2026_spring.json",
            "label": "Весна 2026",
            "group": "season_2026",
            "type": "season",
            "icon": "",
            "year": 2026,
            "season": "spring",
            "status": "Finished Airing",
            "status_badge": "Сезон завершён",
            "description": "Аудит сезона Весна 2026: Re:ZERO 4 (старт 2-кура), Ателье колдовских колпаков, Повелитель тайн: Спешлы, Ледяная стена, Демоны загробного мира.",
            "target_count": 50,
            "raw_loader": get_spring_2026_raw,
        },
        {
            "id": "2026-summer",
            "file_name": "season_2026_summer.json",
            "label": "Лето 2026",
            "group": "season_2026",
            "type": "season",
            "icon": "",
            "year": 2026,
            "season": "summer",
            "status": "Finished Airing",
            "status_badge": "Канонический аудит",
            "description": "Канонический аудит сезона Лето 2026: Re:ZERO 4, Steel Ball Run, Блич ТКВ: Бедствие, Неправильная память, Реинкарнация безработного 3, Агент времени 3.",
            "target_count": 50,
            "raw_loader": get_summer_2026_candidates,
        },
        {
            "id": "2026-fall",
            "file_name": "season_2026_fall.json",
            "label": "Осень 2026",
            "group": "season_2026",
            "type": "season",
            "icon": "",
            "year": 2026,
            "season": "fall",
            "status": "Finished Airing",
            "status_badge": "Сезон завершён (22.12.2026)",
            "description": "Финальный аудит сезона Осень 2026 на 22.12.2026: Steel Ball Run, Блич ТКВ (финал), Чёрный клевер 2, Монолог фармацевта 3, Агент времени 3.",
            "target_count": 50,
            "raw_loader": get_fall_2026_ongoing_raw,
        },
        # 3. Annual Tops (2026 down to 2020)
        {
            "id": "2026-year",
            "file_name": "year_2026.json",
            "label": "Топ 2026 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2026,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2026",
            "description": "Итоговый взвешенный кросс-сезонный баланс лучших аниме-релизов 2026 года: Re:ZERO 4, Вечная ведьма, Steel Ball Run, Jaadugar, Блич ТКВ.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2026),
        },
        {
            "id": "2025-year",
            "file_name": "year_2025.json",
            "label": "Топ 2025 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2025,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2025",
            "description": "Итоговый рейтинг 2025 года: Монолог фармацевта 2, Девушка-пони: Золушка Грей, Царство 6, Необъятный океан 2, Моя геройская академия: Финал, Первородный грех Такопи.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2025),
        },
        {
            "id": "2024-year",
            "file_name": "year_2024.json",
            "label": "Топ 2024 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2024,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2024",
            "description": "Итоговый рейтинг 2024 года: О движении Земли (Orb), Опасность в моём сердце 2, Царство 5, Тетрадь дружбы Нацумэ 7, Подземелье вкусностей.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2024),
        },
        {
            "id": "2023-year",
            "file_name": "year_2023.json",
            "label": "Топ 2023 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2023,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2023",
            "description": "Итоговый рейтинг 2023 года: Провожающая в последний путь Фрирен, Агент времени 2, Монолог фармацевта, BanG Dream! It's MyGO!!!!!, Благословение небожителей 2.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2023),
        },
        {
            "id": "2022-year",
            "file_name": "year_2022.json",
            "label": "Топ 2022 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2022,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2022",
            "description": "Итоговый рейтинг 2022 года: Госпожа Кагуя 3: Ультра-романтика, Первый слэм-данк, Одинокий рокер!, Сделано в Бездне 2, Семья шпиона, Летнее время.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2022),
        },
        {
            "id": "2021-year",
            "file_name": "year_2021.json",
            "label": "Топ 2021 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2021,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2021",
            "description": "Итоговый рейтинг 2021 года: Корзинка фруктов: Финал, Гинтама: Финал, Агент времени, Необычное такси, 86: Восемьдесят шесть (ч. 2).",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2021),
        },
        {
            "id": "2020-year",
            "file_name": "year_2020.json",
            "label": "Топ 2020 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2020,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2020",
            "description": "Итоговый рейтинг 2020 года: Царство 3, Госпожа Кагуя 2, Благословение небожителей, Корзинка фруктов 2, Волейбол!! К вершине, Атака титанов: Финал.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2020),
        },
        {
            "id": "2019-year",
            "file_name": "year_2019.json",
            "label": "Топ 2019 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2019,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2019",
            "description": "Итоговый рейтинг 2019 года: Сага о Винланде, Атака титанов 3 (ч. 2), Моб Психо 100 II, Кагуя-сама, Обещанный Неверленд, Клинок, рассекающий демонов.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2019),
        },
        {
            "id": "2018-year",
            "file_name": "year_2018.json",
            "label": "Топ 2018 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2018,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2018",
            "description": "Итоговый рейтинг 2018 года: Человек-дьявол: Плакса, Атака титанов 3, Проза бродячих псов: Сгнившее яблоко, Девушки в последнем путешествии, Место, что дальше Вселенной, Банановая рыба.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2018),
        },
        {
            "id": "2017-year",
            "file_name": "year_2017.json",
            "label": "Топ 2017 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2017,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2017",
            "description": "Итоговый рейтинг 2017 года: Сделано в Бездне, Мартовский лев 2, Оваримоногатари 2, Страна самоцветов, Сказ о девушках, Мастер из Киото.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2017),
        },
        {
            "id": "2016-year",
            "file_name": "year_2016.json",
            "label": "Топ 2016 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2016,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2016",
            "description": "Итоговый рейтинг 2016 года: Твоё имя, Форма голоса, Моб Психо 100, Re:Zero, Мартовский лев, Город, в котором меня нет, Сёва-Гэнроку ракуго.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2016),
        },
        {
            "id": "2015-year",
            "file_name": "year_2015.json",
            "label": "Топ 2015 года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": 2015,
            "season": None,
            "status": "Year Summary",
            "status_badge": "Итоговый топ 2015",
            "description": "Итоговый рейтинг 2015 года: Гинтама°, Ванпанчмен, Оваримоногатари, Звучи! Эуфониум, Парад смерти, Норагами Арагото, Дюрарара!! ×2.",
            "target_count": 100,
            "raw_loader": lambda: get_year_top_raw(2015),
        },
        # 4. Classic Era Archives (derived cleanly from verified All-Time pool — zero drift)
        {
            "id": "era-2010s",
            "file_name": "era_2010s.json",
            "label": "Эпоха 2010–2019",
            "group": "classic_eras",
            "type": "era",
            "icon": "",
            "year": "2010–2019",
            "season": None,
            "status": "Classic Era",
            "status_badge": "Золотая декада 2010-х",
            "description": "Топ-130 лучших аниме десятилетия 2010–2019 по версии Honest CQI v1.13 (Врата Штейна, Hunter × Hunter 2011, Сказ о четырёх с половиной татами, Мартовский лев 2, Пинг-Понг, Моногатари).",
            "target_count": 130,
            "raw_loader": get_all_time_top100_raw,
        },
        {
            "id": "era-2000s",
            "file_name": "era_2000s.json",
            "label": "Эпоха 2000–2009",
            "group": "classic_eras",
            "type": "era",
            "icon": "",
            "year": "2000–2009",
            "season": None,
            "status": "Classic Era",
            "status_badge": "Культовые 2000-е",
            "description": "Топ-50 главных шедевров 2000–2009 (Кланнад: Продолжение, Стальной алхимик: Братство, Монстр, НАНА, Гинтама, Гуррен-Лаганн, Мастер муси, Код Гиас).",
            "target_count": 50,
            "raw_loader": get_all_time_top100_raw,
        },
        {
            "id": "era-classic",
            "file_name": "era_1980_1999.json",
            "label": "Классика 1970–1999",
            "group": "classic_eras",
            "type": "era",
            "icon": "",
            "year": "1970–1999",
            "season": None,
            "status": "Classic Era",
            "status_badge": "Фундамент жанра",
            "description": "Топ-30 вечной классики до 2000 года (Легенда о героях Галактики, Завтрашний Джо 2, Ковбой Бибоп, Крутой учитель Онидзука, Берсерк, Конец Евангелиона, Утэна).",
            "target_count": 30,
            "raw_loader": get_all_time_top100_raw,
        },
    ]

    manifest = []
    total_built = 0

    # Load posters cache if available
    posters_cache_path = os.path.join(base_dir, "data", "posters_cache.json")
    posters_cache = {}
    if os.path.exists(posters_cache_path):
        posters_cache = _load_json_fast(posters_cache_path)
        print(f"Loaded {len(posters_cache)} verified posters from cache.")

    cand_dir = os.path.join(base_dir, "data", "candidates")
    t_start = time.perf_counter()

    cpu_n = max(1, (os.cpu_count() or 4))
    worker_specs = [
        ({k: v for k, v in spec.items() if k != "raw_loader"}, posters_cache, cand_dir, data_coll_dir, public_coll_dir, 1)
        for spec in collections_specs
    ]

    max_workers = min(len(worker_specs), cpu_n)
    results_by_id: Dict[str, Dict[str, Any]] = {}
    if max_workers > 1 and os.environ.get("ANIMETOP_BUILD_SEQUENTIAL") != "1":
        heavy_specs = [ws for ws in worker_specs if ws[0]["id"] == "all-time"]
        balanced_specs = [ws for ws in worker_specs if ws[0]["id"] != "all-time"]

        if balanced_specs:
            with concurrent.futures.ProcessPoolExecutor(max_workers=min(len(balanced_specs), cpu_n)) as pool:
                for res in pool.map(_process_single_collection_worker, balanced_specs):
                    results_by_id[res["id"]] = res

        for hw in heavy_specs:
            # Spread 410 all-time candidates across all cores so no single worker bottlenecks
            hw_parallel = (hw[0], hw[1], hw[2], hw[3], hw[4], min(8, cpu_n))
            res = _process_single_collection_worker(hw_parallel)
            results_by_id[res["id"]] = res

        manifest = [results_by_id[ws[0]["id"]] for ws in worker_specs]
    else:
        manifest = [_process_single_collection_worker(ws) for ws in worker_specs]

    # Build 3 zero-drift themed shelves straight from the enriched 580-title pool (prioritizing All-Time)
    enriched_pool_by_id: Dict[str, Dict[str, Any]] = {}
    for ws in worker_specs:
        cpath = os.path.join(data_coll_dir, ws[0]["file_name"])
        if not os.path.exists(cpath):
            continue
        for it in _load_json_fast(cpath):
            key = str(it.get("mal_id") or it.get("id") or "")
            if not key:
                continue
            if key not in enriched_pool_by_id or ws[0]["id"] == "all-time":
                enriched_pool_by_id[key] = it

    # Load eastern platform vote counts to enrich catalog_index/East-West clash confidence badges
    bgm_votes_map: Dict[str, int] = {}
    adb_votes_map: Dict[str, int] = {}
    fm_votes_map: Dict[str, int] = {}
    for fn, dst in (("bangumi_cache.json", bgm_votes_map), ("anidb_cache.json", adb_votes_map), ("filmarks_cache.json", fm_votes_map)):
        fp = os.path.join(base_dir, "data", fn)
        if os.path.exists(fp):
            try:
                for mid_k, row in _load_json_fast(fp).items():
                    if isinstance(row, dict) and int(row.get("votes") or 0) > 0:
                        dst[str(mid_k)] = int(row["votes"])
            except Exception:
                pass
    for key, it in enriched_pool_by_id.items():
        cult = it.get("cultural")
        if isinstance(cult, dict):
            votes_obj: Dict[str, int] = {}
            if key in bgm_votes_map:
                votes_obj["bangumi"] = bgm_votes_map[key]
            if key in adb_votes_map:
                votes_obj["anidb"] = adb_votes_map[key]
            if key in fm_votes_map:
                votes_obj["filmarks"] = fm_votes_map[key]
            if votes_obj:
                cult["platform_votes"] = votes_obj

    # Propagate real eastern vote counts into all 15 main public collection JSONs so
    # EastWestClashView (collection & global), catalog_index, catalog_lite, CSV & Parquet stay aligned.
    for ws in worker_specs:
        pub_fp = os.path.join(public_coll_dir, ws[0]["file_name"])
        if not os.path.exists(pub_fp):
            continue
        rows_pub = _load_json_fast(pub_fp)
        changed = False
        for it in rows_pub:
            key = str(it.get("mal_id") or it.get("id") or "")
            cult = it.get("cultural")
            if isinstance(cult, dict):
                votes_obj = {}
                if key in bgm_votes_map:
                    votes_obj["bangumi"] = bgm_votes_map[key]
                if key in adb_votes_map:
                    votes_obj["anidb"] = adb_votes_map[key]
                if key in fm_votes_map:
                    votes_obj["filmarks"] = fm_votes_map[key]
                if votes_obj and cult.get("platform_votes") != votes_obj:
                    cult["platform_votes"] = votes_obj
                    changed = True
        if changed:
            _dump_json_fast(pub_fp, rows_pub, pretty=False)

    themed_specs = [
        {
            "id": "movies-top",
            "file_name": "movies_top50.json",
            "label": "Топ-100 фильмов",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "Films",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Полнометражки и спешлы",
            "description": "100 лучших полнометражных фильмов и спешлов из верифицированного архива AnimeTop без дрейфа относительно All-Time.",
            "target_count": 100,
            "pred": lambda x: "movie" in str(x.get("format_type") or x.get("category") or "").lower(),
        },
        {
            "id": "niche-gems",
            "file_name": "niche_gems_top50.json",
            "label": "Нишевые находки",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "<200K",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Скрытые шедевры (<200K)",
            "description": "Топ-100 недооценённых и нишевых тайтлов (корневая аудитория < 200 000 зрителей), отобранных Honest CQI.",
            "target_count": 100,
            "pred": lambda x: 0 < int(x.get("members") or 0) < 200_000 and not bool((x.get("sequel_info") or {}).get("is_sequel")),
        },
        {
            "id": "donghua-top",
            "file_name": "donghua_top30.json",
            "label": "Топ-40 дунхуа",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "CN",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Китайская анимация",
            "description": "40 сильнейших китайских дунхуа архива с честной калибровкой Bangumi/MAL без двойного нишевого бонуса.",
            "target_count": 40,
            "pred": lambda x: bool(x.get("is_donghua")) or str(x.get("country") or "").upper() == "CN",
        },
        {
            "id": "short-gems",
            "file_name": "short_gems.json",
            "label": "Короткие шедевры",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "≤13 ep",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Сериалы на один вечер",
            "description": "Топ-60 сериалов и OVA длиной 2–13 серий (без фильмов и клипов) по Honest CQI.",
            "target_count": 60,
            "pred": lambda x: (
                not bool(x.get("is_mv_or_short"))
                and "movie" not in str(x.get("format_type") or "").lower()
                and 2 <= int(x.get("episodes_total") or x.get("episodes") or 0) <= 13
            ),
        },
        {
            "id": "psych-mystery",
            "file_name": "psych_mystery.json",
            "label": "Психология и детектив",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "Mind",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Триллеры и расследования",
            "description": "Топ-60 психологических триллеров, детективов и майндгеймов по жанрам Psychological / Mystery / Thriller / Suspense.",
            "target_count": 60,
            "pred": lambda x: bool(
                {"Psychological", "Mystery", "Thriller", "Suspense"} & set(x.get("genres") or [])
                and "Sports" not in (x.get("genres") or [])
            ),
        },
        {
            "id": "scifi-cyberpunk",
            "file_name": "scifi_cyberpunk.json",
            "label": "Sci-Fi и меха",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "Sci-Fi",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Космос, киберпанк, меха",
            "description": "Топ-60 лучших научно-фантастических, космических, киберпанк- и меха-тайтлов архива Honest CQI.",
            "target_count": 60,
            "pred": lambda x: bool(
                {"Sci-Fi", "Mecha"} & set(x.get("genres") or [])
                and (
                    "Slice of Life" not in (x.get("genres") or [])
                    or bool({"Mecha", "Action", "Cyberpunk"} & set(x.get("genres") or []))
                    or any(k in str(t).lower() for t in (x.get("tags_top") or []) for k in ("cyberpunk", "mecha", "space", "time manipulation"))
                )
            ),
        },
        {
            "id": "grounded-sports",
            "file_name": "sports_top.json",
            "label": "Спорт и драма",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "Sports",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Спортивные вершины",
            "description": "Топ-40 спортивных аниме (бокс, бег, баскетбол, волейбол, гонки) по Honest CQI.",
            "target_count": 40,
            "pred": lambda x: "Sports" in (x.get("genres") or []),
        },
        {
            "id": "iyashikei",
            "file_name": "iyashikei_top.json",
            "label": "Уют и повседневность",
            "group": "themed",
            "type": "themed",
            "icon": "",
            "year": "Chill",
            "season": None,
            "status": "Themed Shelf",
            "status_badge": "Ияшикей и Slice of Life",
            "description": "Топ-50 по-настоящему уютных историй и ияшикей (без бокса, экшена, триллеров и тяжёлых драм) по Honest CQI.",
            "target_count": 50,
            "pred": lambda x: (
                (
                    any("iyashikei" in str(t).lower() for t in (x.get("tags_top") or []))
                    or (
                        "iyashikei_comfort" in (x.get("tropes") or [])
                        and not bool({"Action", "Sports", "Thriller", "Horror", "Drama"} & set(x.get("genres") or []))
                    )
                    or (
                        "Slice of Life" in (x.get("genres") or [])
                        and not bool({"Action", "Sports", "Thriller", "Psychological", "Horror", "Drama"} & set(x.get("genres") or []))
                    )
                )
                and not bool({"Action", "Sports", "Thriller", "Horror"} & set(x.get("genres") or []))
            ),
        },
    ]

    for ts in themed_specs:
        seen_t_titles: set[str] = set()
        seen_t_al: set[Any] = set()
        candidates = []
        for it in sorted(
            enriched_pool_by_id.values(),
            key=lambda x: (x.get("cqi_rank", x.get("cqi", 0)), x.get("cqi", 0), x.get("mal_score", 0)),
            reverse=True,
        ):
            if not ts["pred"](it):
                continue
            tk = _norm_title_key(str(it.get("en") or it.get("title") or ""))
            alid = it.get("anilist_id")
            if (tk and tk in seen_t_titles) or (alid and alid in seen_t_al):
                continue
            seen_t_titles.add(tk)
            if alid:
                seen_t_al.add(alid)
            cp = dict(it)
            candidates.append(cp)
            if len(candidates) >= ts["target_count"]:
                break
        for idx, it in enumerate(candidates, 1):
            it["rank"] = idx
            it["quality_rank"] = idx
            it["is_curated_top20"] = bool(idx <= 20)
            it["collection_id"] = ts["id"]
        _dump_json_fast(os.path.join(data_coll_dir, ts["file_name"]), candidates, pretty=True)
        _dump_json_fast(os.path.join(public_coll_dir, ts["file_name"]), strip_heavy_frontend_fields(candidates), pretty=False)
        avg_cqi_t = round(sum(x.get("cqi", 0) for x in candidates) / max(1, len(candidates)), 3)
        top_t = candidates[0].get("en", "") if candidates else ""
        manifest.append(
            {
                "id": ts["id"],
                "file_name": ts["file_name"],
                "url": f"/data/collections/{ts['file_name']}",
                "label": ts["label"],
                "group": ts["group"],
                "type": ts["type"],
                "icon": ts["icon"],
                "year": ts["year"],
                "season": ts["season"],
                "status": ts["status"],
                "status_badge": ts["status_badge"],
                "description": ts["description"],
                "items_count": len(candidates),
                "avg_cqi": avg_cqi_t,
                "top_title": top_t,
            }
        )
        print(f"[OK] Saved {len(candidates)} themed items for {ts['id']} -> {ts['file_name']} (Top 1: {top_t}, Avg CQI: {avg_cqi_t})")

    total_built = sum(item["items_count"] for item in manifest)

    # Enrich manifest with clean English localization (100% RU/EN hero parity)
    en_manifest_map = {
        "all-time": ("All-Time Top-500", "Golden Canon", "Top 500 anime in history by Honest CQI v1.13: 5-platform zero-drift calibration (MAL, AniList, Bangumi, AniDB, Filmarks), sequel funnel adjustment, and 2-model blind LLM-ABSA ensemble."),
        "2026-winter": ("Winter 2026", "Season Finished", "Winter 2026 audit: Journal with Witch, Oshi no Ko S3, Medalist S2, Hell's Paradise S2, Frieren S2, and Jujutsu Kaisen S3."),
        "2026-spring": ("Spring 2026", "Season Finished", "Spring 2026 audit: Re:ZERO S4, Witch Hat Atelier, Lord of the Mysteries Specials, Ice Wall, and Daemons of the Shadow Realm."),
        "2026-summer": ("Summer 2026", "Canonical Audit", "Canonical Summer 2026 audit: Re:ZERO S4, Steel Ball Run, Bleach TYBW, False Memory, Mushoku Tensei S3, and Link Click S3."),
        "2026-fall": ("Fall 2026", "Finished (2026-12-22)", "Final Fall 2026 audit: Steel Ball Run, Bleach TYBW finale, Black Clover S2, Apothecary Diaries S3, and Link Click S3."),
        "2026-year": ("2026 Annual Top", "Year Summary", "Weighted cross-season ranking of the best anime releases of 2026."),
        "2025-year": ("2025 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2025 releases: Apothecary Diaries S2, Cinderella Gray, Kingdom S6, Grand Blue S2, and Takopi's Original Sin."),
        "2024-year": ("2024 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2024: Orb, Dangers in My Heart S2, Kingdom S5, Natsume S7, and Dungeon Meshi."),
        "2023-year": ("2023 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2023: Frieren, Link Click S2, Apothecary Diaries, It's MyGO!!!!!, and Heaven Official's Blessing S2."),
        "2022-year": ("2022 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2022: Kaguya-sama S3, The First Slam Dunk, Bocchi the Rock!, Made in Abyss S2, and Summertime Rendering."),
        "2021-year": ("2021 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2021: Fruits Basket Final, Gintama The Final, Link Click, Odd Taxi, and 86 Part 2."),
        "2020-year": ("2020 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2020: Kingdom S3, Kaguya-sama S2, Heaven Official's Blessing, Haikyu!! To the Top, and Attack on Titan Final."),
        "2019-year": ("2019 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2019: Vinland Saga, Attack on Titan S3 Part 2, Mob Psycho 100 II, Kaguya-sama, The Promised Neverland, and Demon Slayer."),
        "era-2010s": ("2010–2019 Era", "Golden Decade", "Top-130 anime of the 2010s by Honest CQI v1.13 (Steins;Gate, Hunter x Hunter 2011, Tatami Galaxy, March Comes in Like a Lion S2, Ping Pong, Monogatari)."),
        "era-2000s": ("2000–2009 Era", "Cult 2000s", "Top-50 classics of the 2000s (Clannad: After Story, FMA: Brotherhood, Monster, NANA, Gintama, Gurren Lagann, Mushishi, Code Geass)."),
        "era-classic": ("1970–1999 Classics", "Foundations", "Top-30 timeless classics before 2000 (LoGH, Ashita no Joe 2, Cowboy Bebop, GTO, Berserk, End of Evangelion, Utena)."),
        "movies-top": ("Top-100 Movies", "Films & Specials", "100 highest-ranked anime films and specials across the verified archive with zero drift vs All-Time."),
        "niche-gems": ("Niche Gems (<200K)", "Hidden Classics", "Top-100 acclaimed niche titles (root audience < 200,000) surfaced by Honest CQI."),
        "donghua-top": ("Top-40 Donghua", "Chinese Animation", "Top-40 Chinese donghua calibrated across Bangumi and MAL with zero double niche bonus."),
        "short-gems": ("Short Gems (≤13 eps)", "One-Evening Series", "Top-60 acclaimed short anime series and OVAs (2–13 episodes, excluding feature films)."),
        "psych-mystery": ("Psychological & Mystery", "Mind Games & Thrillers", "Top-60 psychological dramas, detective stories, and suspense thrillers in the archive."),
        "scifi-cyberpunk": ("Sci-Fi & Mecha", "Space & Cyberpunk", "Top-60 science fiction, space opera, cyberpunk, and mecha series by Honest CQI."),
        "grounded-sports": ("Sports Drama", "Athletic Peaks", "Top-40 sports anime across boxing, baseball, running, basketball, and racing."),
        "iyashikei": ("Slice of Life & Comfort", "Iyashikei", "Top-50 comforting slice-of-life and iyashikei series ranked by Honest CQI."),
    }
    for m in manifest:
        en_t = en_manifest_map.get(m["id"])
        if en_t:
            m["label_en"], m["status_badge_en"], m["description_en"] = en_t

    # Save manifest
    manifest_data_path = os.path.join(base_dir, "data", "collections_manifest.json")
    manifest_pub_path = os.path.join(base_dir, "public", "data", "collections_manifest.json")
    _dump_json_fast(manifest_data_path, manifest, pretty=True)
    _dump_json_fast(manifest_pub_path, manifest, pretty=True)

    # Emit compact global catalog index across ALL 12 collections for global search,
    # cross-year 1v1 comparison, and full-archive MAL XML watchlist alignment.
    catalog_by_id: Dict[str, Dict[str, Any]] = {}
    for ws in worker_specs:
        cid = ws[0]["id"]
        cpath = os.path.join(public_coll_dir, ws[0]["file_name"])
        if not os.path.exists(cpath):
            continue
        for it in _load_json_fast(cpath):
            key = str(it.get("mal_id") or it.get("id") or "")
            if not key:
                continue
            existing = catalog_by_id.get(key)
            if existing is None or cid == "all-time":
                catalog_by_id[key] = {
                    "id": it.get("id"),
                    "mal_id": it.get("mal_id") or it.get("id"),
                    "en": it.get("en") or it.get("title"),
                    "ru": it.get("ru") or "",
                    "jp": it.get("jp") or "",
                    "poster": it.get("poster") or "",
                    "studio": it.get("studio") or "Unknown",
                    "genres": it.get("genres") or [],
                    "primary_genre": it.get("primary_genre") or "",
                    "year": it.get("year") or it.get("release_year"),
                    "country": it.get("country") or "JP",
                    "is_donghua": bool(it.get("is_donghua")),
                    "format_type": it.get("format_type") or it.get("category") or "TV",
                    "episodes": it.get("episodes_total") or it.get("episodes") or None,
                    "tropes": it.get("tropes") or [],
                    "tags_top": it.get("tags_top") or [],
                    "rating_timeline": it.get("rating_timeline") or [],
                    "timeline_trend": it.get("timeline_trend"),
                    "members": it.get("members"),
                    "mal_score": it.get("mal_score"),
                    "cqi": it.get("cqi"),
                    "cqi_rank": it.get("cqi_rank"),
                    "delta": it.get("delta"),
                    "ci_95": it.get("ci_95"),
                    "kemeny_rank": it.get("kemeny_rank"),
                    "aspects": it.get("aspects"),
                    "aspect_mentions": it.get("aspect_mentions"),
                    "aspect_confidence": it.get("aspect_confidence"),
                    "aspect_score": it.get("aspect_score"),
                    "absa_source": it.get("absa_source"),
                    "absa_is_llm": bool(it.get("absa_is_llm")),
                    "absa_models": it.get("absa_models") or [],
                    "absa_disagreement": it.get("absa_disagreement"),
                    "cultural": it.get("cultural"),
                    "retention": {"retention_rate": (it.get("retention") or {}).get("retention_rate")},
                    "sequel_info": {
                        "is_sequel": bool((it.get("sequel_info") or {}).get("is_sequel")),
                        "franchise_id": (it.get("sequel_info") or {}).get("franchise_id"),
                        "root_title": (it.get("sequel_info") or {}).get("root_title"),
                        "members_root": (it.get("sequel_info") or {}).get("members_root"),
                        "depth": (it.get("sequel_info") or {}).get("depth", 0),
                        "discount": (it.get("sequel_info") or {}).get("discount", 0.0),
                    },
                    "why_loved": it.get("why_loved") or "",
                    "main_complaint": it.get("main_complaint") or "",
                    "similar_to": it.get("similar_to") or [],
                    "rev_adj": it.get("rev_adj"),
                    "passion_adj": it.get("passion_adj"),
                    "peak_adj": it.get("peak_adj"),
                    "niche_adj": it.get("niche_adj"),
                    "is_hidden_gem": bool(it.get("is_hidden_gem")),
                    "is_mv_or_short": bool(it.get("is_mv_or_short")),
                    "confidence_score": it.get("confidence_score"),
                    "confidence_tier": it.get("confidence_tier") or "medium",
                    "preset_scores": {
                        pk: {"cqi": pv.get("cqi"), "cqi_rank": pv.get("cqi_rank"), "delta": pv.get("delta")}
                        for pk, pv in (it.get("preset_scores") or {}).items()
                        if isinstance(pv, dict)
                    },
                    "collection_id": cid,
                }
            if existing is not None and cid not in existing.get("collections", []):
                existing.setdefault("collections", [existing.get("collection_id")]).append(cid)
            elif key in catalog_by_id:
                catalog_by_id[key].setdefault("collections", [cid])

    # Load English ABSA summary cache (generated by translate_absa_en.py)
    en_absa_path = os.path.join(base_dir, "data", "absa_en_cache.json")
    en_absa_map: Dict[str, Dict[str, str]] = _load_json_fast(en_absa_path) if os.path.exists(en_absa_path) else {}

    # Restore any newly active posters from data/posters_archive/ into public/posters/
    import shutil
    pub_posters_dir = os.path.join(base_dir, "public", "posters")
    arc_posters_dir = os.path.join(base_dir, "data", "posters_archive")
    restored_posters = 0

    catalog_index = sorted(
        catalog_by_id.values(),
        key=lambda x: (x.get("cqi_rank") or x.get("cqi") or 0.0, x.get("mal_score") or 0.0),
        reverse=True,
    )
    # Compute genre-relative Honest CQI (z_genre) across the catalog
    import math as _math
    by_genre: Dict[str, List[float]] = {}
    for row in catalog_index:
        g = str(row.get("primary_genre") or (row.get("genres") or ["Other"])[0])
        val = float(row.get("cqi_rank") if row.get("cqi_rank") is not None else row.get("cqi") or 0.0)
        by_genre.setdefault(g, []).append(val)
    genre_stats: Dict[str, tuple[float, float, int]] = {}
    for g, vals in by_genre.items():
        n_g = len(vals)
        mu_g = sum(vals) / n_g
        sd_g = _math.sqrt(sum((v - mu_g) ** 2 for v in vals) / max(1, n_g - 1)) if n_g >= 5 else 0.35
        genre_stats[g] = (mu_g, max(0.15, sd_g), n_g)

    for r_idx, row in enumerate(catalog_index, 1):
        row["global_rank"] = r_idx
        mid_k = str(row.get("mal_id") or row.get("id") or "")
        en_ent = en_absa_map.get(mid_k) or {}
        if en_ent.get("why_loved_en"):
            row["why_loved_en"] = en_ent["why_loved_en"]
        if en_ent.get("main_complaint_en"):
            row["main_complaint_en"] = en_ent["main_complaint_en"]
        g = str(row.get("primary_genre") or (row.get("genres") or ["Other"])[0])
        mu_g, sd_g, n_g = genre_stats[g]
        val = float(row.get("cqi_rank") if row.get("cqi_rank") is not None else row.get("cqi") or 0.0)
        row["genre_z"] = round(max(-4.0, min(4.0, (val - mu_g) / sd_g)), 3)
        row["genre_total"] = n_g
        # Ensure poster file exists in public/posters/
        poster_ref = str(row.get("poster") or "")
        if poster_ref.startswith("/posters/"):
            p_name = os.path.basename(poster_ref)
            dst_p = os.path.join(pub_posters_dir, p_name)
            src_p = os.path.join(arc_posters_dir, p_name)
            if not os.path.exists(dst_p) and os.path.exists(src_p):
                shutil.copy2(src_p, dst_p)
                restored_posters += 1
    if restored_posters:
        print(f"Restored {restored_posters} posters from data/posters_archive/ -> public/posters/")
    cat_pub_path = os.path.join(base_dir, "public", "data", "catalog_index.json")
    _dump_json_fast(cat_pub_path, catalog_index, pretty=False)
    print(f"Global catalog index written: {len(catalog_index)} unique titles -> {cat_pub_path}")

    # Emit ultra-lean catalog_lite.json for instant /catalog/, Ctrl+K command palette, /developers/ & /versus/
    catalog_lite = [
        {
            "id": x.get("id"),
            "mal_id": x.get("mal_id"),
            "global_rank": x.get("global_rank"),
            "en": x.get("en"),
            "ru": x.get("ru") or "",
            "jp": x.get("jp") or "",
            "year": x.get("year"),
            "studio": x.get("studio") or "",
            "format_type": x.get("format_type") or "TV",
            "episodes": x.get("episodes") or None,
            "genres": x.get("genres") or [],
            "primary_genre": x.get("primary_genre") or "",
            "country": x.get("country") or "JP",
            "is_donghua": bool(x.get("is_donghua")),
            "is_hidden_gem": bool(x.get("is_hidden_gem")),
            "is_mv_or_short": bool(x.get("is_mv_or_short")),
            "is_sequel": bool((x.get("sequel_info") or {}).get("is_sequel")),
            "confidence_score": x.get("confidence_score"),
            "confidence_tier": x.get("confidence_tier") or "medium",
            "cqi": x.get("cqi"),
            "cqi_rank": x.get("cqi_rank"),
            "mal_score": x.get("mal_score"),
            "delta": x.get("delta"),
            "rev_adj": x.get("rev_adj"),
            "poster": x.get("poster") or "",
            "tropes": x.get("tropes") or [],
            "tags_top": (x.get("tags_top") or [])[:6],
            "why_loved": x.get("why_loved") or "",
            "why_loved_en": x.get("why_loved_en") or "",
            "similar_to": (x.get("similar_to") or [])[:4],
            "genre_z": x.get("genre_z"),
            "aspects": x.get("aspects"),
            "collections": x.get("collections") or [x.get("collection_id")],
            "preset_scores": x.get("preset_scores") or {},
            "platform_votes": ((x.get("cultural") or {}).get("platform_votes")) or {},
            "east_z": (x.get("cultural") or {}).get("z_east"),
            "west_z": (x.get("cultural") or {}).get("z_west"),
            "tl": [
                [int(pt["year"]), round(float(pt["mean"]), 2)]
                for pt in (x.get("rating_timeline") or [])
                if isinstance(pt, dict) and pt.get("year") and pt.get("mean") is not None
            ] if len(x.get("rating_timeline") or []) >= 2 else [],
        }
        for x in catalog_index
    ]
    cat_lite_path = os.path.join(base_dir, "public", "data", "catalog_lite.json")
    _dump_json_fast(cat_lite_path, catalog_lite, pretty=False)
    print(f"Lite catalog index written -> {cat_lite_path} ({os.path.getsize(cat_lite_path) / 1024:.1f} KB)")

    # Emit ultra-compact search_index.json for Ctrl+K Command Palette (~4-6x smaller than catalog_lite.json)
    search_index = [
        {
            "id": x.get("id"),
            "mal_id": x.get("mal_id"),
            "en": x.get("en"),
            "ru": x.get("ru") or "",
            "year": x.get("year"),
            "studio": x.get("studio") or "",
            "cqi_rank": x.get("cqi_rank"),
            "genres": (x.get("genres") or [])[:4],
            "tropes": (x.get("tropes") or [])[:5],
            "tags_top": (x.get("tags_top") or [])[:5],
            "similar_to": (x.get("similar_to") or [])[:3],
        }
        for x in catalog_index
    ]
    search_idx_path = os.path.join(base_dir, "public", "data", "search_index.json")
    _dump_json_fast(search_idx_path, search_index, pretty=False)
    print(f"Compact search index written -> {search_idx_path} ({os.path.getsize(search_idx_path) / 1024:.1f} KB)")

    elapsed_s = time.perf_counter() - t_start
    print("\n==========================================")
    print(f"All {len(manifest)} collections successfully built in {elapsed_s:.2f}s (workers={max_workers})!")
    print(f"Total anime titles processed: {total_built}")
    print(f"Manifest written to {manifest_pub_path}")
    print("==========================================")


if __name__ == "__main__":
    main()
