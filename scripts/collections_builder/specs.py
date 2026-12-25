"""Collection specifications, candidate file mappings, themed predicates, and EN labels."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from .specs_data import ANNUAL_DESCRIPTIONS_RU, CANDIDATE_FILE_MAP, EN_MANIFEST_MAP

__all__ = [
    "ANNUAL_DESCRIPTIONS_RU",
    "CANDIDATE_FILE_MAP",
    "EN_MANIFEST_MAP",
    "build_main_collection_specs",
    "build_themed_specs",
]


def build_main_collection_specs() -> List[Dict[str, Any]]:
    specs: List[Dict[str, Any]] = [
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
            "description": "500 лучших аниме в истории по версии Honest CQI с 5-платформенной калибровкой (MAL, AniList, Bangumi, AniDB, Filmarks), воронкой франшиз и 2-модельным слепым ансамблем LLM-ABSA.",
            "target_count": 500,
        },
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
        },
    ]

    for yr in range(2026, 1979, -1):
        specs.append({
            "id": f"{yr}-year",
            "file_name": f"year_{yr}.json",
            "label": f"Топ {yr} года",
            "group": "years_archive",
            "type": "year",
            "icon": "",
            "year": yr,
            "season": None,
            "status": "Year Summary",
            "status_badge": f"Итоговый топ {yr}",
            "description": ANNUAL_DESCRIPTIONS_RU[yr],
            "target_count": 100,
        })

    specs.extend([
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
            "description": "Топ-130 лучших аниме десятилетия 2010–2019 по версии Honest CQI (Врата Штейна, Hunter × Hunter 2011, Сказ о четырёх с половиной татами, Мартовский лев 2, Пинг-Понг, Моногатари).",
            "target_count": 130,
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
        },
    ])
    return specs


def build_themed_specs() -> List[Dict[str, Any]]:
    pred_movies: Callable[[Dict[str, Any]], bool] = lambda x: "movie" in str(x.get("format_type") or x.get("category") or "").lower()
    return [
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
            "pred": pred_movies,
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
