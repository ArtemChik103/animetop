"""Collection specifications, candidate file mappings, themed predicates, and EN labels."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

CANDIDATE_FILE_MAP: Dict[str, str] = {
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
    "2014-year": "candidates_2014_year.json",
    "2013-year": "candidates_2013_year.json",
    "2012-year": "candidates_2012_year.json",
    "2011-year": "candidates_2011_year.json",
    "2010-year": "candidates_2010_year.json",
}

ANNUAL_DESCRIPTIONS_RU: Dict[int, str] = {
    2026: "Итоговый взвешенный кросс-сезонный баланс лучших аниме-релизов 2026 года: Re:ZERO 4, Вечная ведьма, Steel Ball Run, Jaadugar, Блич ТКВ.",
    2025: "Итоговый рейтинг 2025 года: Монолог фармацевта 2, Девушка-пони: Золушка Грей, Царство 6, Необъятный океан 2, Моя геройская академия: Финал, Первородный грех Такопи.",
    2024: "Итоговый рейтинг 2024 года: О движении Земли (Orb), Опасность в моём сердце 2, Царство 5, Тетрадь дружбы Нацумэ 7, Подземелье вкусностей.",
    2023: "Итоговый рейтинг 2023 года: Провожающая в последний путь Фрирен, Агент времени 2, Монолог фармацевта, BanG Dream! It's MyGO!!!!!, Благословение небожителей 2.",
    2022: "Итоговый рейтинг 2022 года: Госпожа Кагуя 3: Ультра-романтика, Первый слэм-данк, Одинокий рокер!, Сделано в Бездне 2, Семья шпиона, Летнее время.",
    2021: "Итоговый рейтинг 2021 года: Корзинка фруктов: Финал, Гинтама: Финал, Агент времени, Необычное такси, 86: Восемьдесят шесть (ч. 2).",
    2020: "Итоговый рейтинг 2020 года: Царство 3, Госпожа Кагуя 2, Благословение небожителей, Корзинка фруктов 2, Волейбол!! К вершине, Атака титанов: Финал.",
    2019: "Итоговый рейтинг 2019 года: Сага о Винланде, Атака титанов 3 (ч. 2), Моб Психо 100 II, Кагуя-сама, Обещанный Неверленд, Клинок, рассекающий демонов.",
    2018: "Итоговый рейтинг 2018 года: Человек-дьявол: Плакса, Атака титанов 3, Вайолет Эвергарден, Девушки в последнем путешествии, Место, что дальше Вселенной, Банановая рыба.",
    2017: "Итоговый рейтинг 2017 года: Сделано в Бездне, Мартовский лев 2, Оваримоногатари 2, Страна самоцветов, Сказ о девушках, Мастер из Киото.",
    2016: "Итоговый рейтинг 2016 года: Твоё имя, Форма голоса, Моб Психо 100, Re:Zero, Мартовский лев, Город, в котором меня нет, Сёва-Гэнроку ракуго.",
    2015: "Итоговый рейтинг 2015 года: Гинтама°, Ванпанчмен, Оваримоногатари, Звучи! Эуфониум, Парад смерти, Норагами Арагото, Дюрарара!! ×2.",
    2014: "Итоговый рейтинг 2014 года: Пинг-Понг, Твоя апрельская ложь, Волейбол!!, Паразит, Широбако, Баракамон, Мушиши: Следующая глава.",
    2013: "Итоговый рейтинг 2013 года: Атака титанов, Моногатари 2, Сад изящных слов, Сказание о принцессе Кагуя, Титаны, Kill la Kill, Тетрадь дружбы Нацумэ.",
    2012: "Итоговый рейтинг 2012 года: Психопаспорт, Невероятные приключения ДжоДжо, Бакэмоногатари: Нисэ, Космические братья, Шинсекай Йори, Волчьи дети Амэ и Юки.",
    2011: "Итоговый рейтинг 2011 года: Врата Штейна, Hunter × Hunter (2011), Девочка-волшебница Мадока, Fate/Zero, Гинтама', Дневник будущего, Повседневная жизнь.",
    2010: "Итоговый рейтинг 2010 года: Сказ о четырёх с половиной татами, Дюрарара!!, Исчезновение Харухи Судзумии, Радуга, Ангельские ритмы!, Бакуман, К-Он!!.",
}

EN_MANIFEST_MAP: Dict[str, tuple[str, str, str]] = {
    "all-time": ("All-Time Top-500", "Golden Canon", "Top 500 anime in history by Honest CQI: 5-platform zero-drift calibration (MAL, AniList, Bangumi, AniDB, Filmarks), sequel funnel adjustment, and 2-model blind LLM-ABSA ensemble."),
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
    "2018-year": ("2018 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2018: Violet Evergarden, Devilman Crybaby, A Place Further Than the Universe, Banana Fish, and Attack on Titan S3."),
    "2017-year": ("2017 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2017: March comes in like a lion S2, Made in Abyss, Owarimonogatari S2, Land of the Lustrous, and Girls' Last Tour."),
    "2016-year": ("2016 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2016: Your Name., A Silent Voice, Mob Psycho 100, Re:ZERO, March comes in like a lion, and Shouwa Genroku Rakugo."),
    "2015-year": ("2015 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2015: Gintama S3, One-Punch Man, Owarimonogatari, Sound! Euphonium, Death Parade, and Noragami Aragoto."),
    "2014-year": ("2014 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2014: Ping Pong the Animation, Your Lie in April, Haikyu!!, Parasyte, Shirobako, Barakamon, and Mushishi Zoku Shou."),
    "2013-year": ("2013 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2013: Attack on Titan, Monogatari Series Second Season, Kill la Kill, The Tale of The Princess Kaguya, and Garden of Words."),
    "2012-year": ("2012 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2012: Psycho-Pass, JoJo's Bizarre Adventure, Shinsekai yori, Space Brothers, Wolf Children, and Gintama': Enchousen."),
    "2011-year": ("2011 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2011: Steins;Gate, Hunter x Hunter (2011), Madoka Magica, Fate/Zero, Gintama', and Nichijou."),
    "2010-year": ("2010 Annual Top", "Year Summary", "Annual Honest CQI ranking of 2010: The Tatami Galaxy, The Disappearance of Haruhi Suzumiya, Durarara!!, Rainbow, Bakuman, and K-On!!."),
    "era-2010s": ("2010–2019 Era", "Golden Decade", "Top-130 anime of the 2010s by Honest CQI (Steins;Gate, Hunter x Hunter 2011, Tatami Galaxy, March Comes in Like a Lion S2, Ping Pong, Monogatari)."),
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

    for yr in range(2026, 2009, -1):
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
