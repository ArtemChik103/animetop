# Launch Post Drafts (RU & EN)

## Russian Draft (Habr / VC / Telegram / Anime Communities)

**Заголовок:** Я собрал честный рейтинг аниме на 5 платформах (MAL, AniList, Bangumi, AniDB, Filmarks) без накруток и с учётом живых рецензий — Open Source

**Текст:**
Обычные рейтинги аниме часто ломаются о три вещи: хайп-бомбинг в момент выхода, эффект выжившего в сиквелах (3-й сезон всегда выше 1-го, потому что его смотрят только фанаты) и разницу культур (массовый Запад против японского Filmarks и китайского Bangumi).

Я сделал **AnimeTop (`v1.10.0`)** — полностью статический open-source дашборд с открытой методологией **Honest CQI**:
- **18 коллекций, 978 уникальных тайтлов (1 850 позиций, 1970–2026):** All-Time Топ-500, 3 классические эпохи (130/50/30), годовые топы 2020–2026 по 100, сезоны 2026 и 3 тематические полки (Топ-100 фильмов, Топ-100 нишевых жемчужин `<200K`, Топ-40 дунхуа).
- **2-модельный слепой ансамбль 5D ABSA (`Qwen` + `Gemini 3.5 Flash Lite`, `n=330`):** слепой тест на одинаковых рецензиях дал **`ρ = 0.6500`** (`pacing 0.7329`, `sound ICC 0.7209`, `animation ICC 0.6979`, `ICC = 0.5076`, aligned `MAE = 0.735`).
- **Инструменты и открытые данные:** `/en/` статические SEO-страницы (`hreflang`), `catalog.csv` / `catalog.parquet`, `/tierlist/` (`PNG 1200×630`), `/explore/` (5D-граф), `/versus/` (`PNG` дуэль студий + 1v1 + квиз), `/lab/#rank-trajectory` (Bump Chart), `/developers/` (`OpenAPI 3.1` + виджеты/SVG-бейджи), `axe-core` WCAG-аудит и расширение Chrome/Firefox `v1.4.0` (`RU / EN` + `z_genre`).
- **5 реальных платформ:** MyAnimeList, AniList (`1 313` тегов, `1 005` staff), Bangumi (`896` в кэше / `826` в каталоге), AniDB (`645` валидных / `589` в каталоге) и японский Filmarks (`504` валидных / `485` в каталоге). Zero-drift калибровка (Median/MAD + ECDF).
- **Авторские рецензии имеют реальный вес:** Reviewer Mean-Centering + Student-t Empirical Bayes. На расширенной нишевой выборке `<400K` `rev_adj` даёт статистически значимый прирост к консенсусу знатоков (`p < 0.05`, `P(>0) = 0.997`), а в 5-летнем тесте (`n=193`) корреляция с поздней оценкой **`ρ = +0.461`** (против `+0.173` у MAL).
- **Слепой 5D LLM-ABSA (`balanced_v2`, 534 профиля):** модель получает 2 лучших, 2 критических и 2 полезных отзыва **без оценки MAL** (`ref_mal_omitted: true`), поэтому `ρ(ABSA, rev_adj) = +0.3579` выше, чем `ρ(ABSA, MAL) = +0.2475`.
- **Никакой магии и «чёрных ящиков»:** в открытой лаборатории `/lab/` лежат кривые Парето, 2000x парный бутстрап и честное признание, где редакционная надбавка уводит ранг от среднего. Там же заморожен предсезонный радар **«Зима 2027»** (`t=0`, `37/40` с SHA-256).
- **Фишки продукта:** быстрый поиск `Ctrl+K`, арена `1v1` и квиз «Выше/Ниже» (`/versus/`), конструктор виджетов/SVG-бейджей и бесплатный статический JSON API v1 (`/developers/`), **расширение Chrome/Edge/Firefox + Tampermonkey `v1.3.0`** (работает прямо на MAL, AniList, Shikimori, Bangumi, AniDB и Filmarks).

Демо: https://artemchik103.github.io/animetop/
GitHub: https://github.com/ArtemChik103/animetop

---

## English Draft (Reddit r/anime / Hacker News / GitHub Show)

**Title:** Show HN / r/anime: AnimeTop v1.10 — Open-source anime ranking fusing MAL, AniList, Bangumi, AniDB & Filmarks (978 titles, 2-model blind ABSA, Parquet/CSV, static EN)

**Body:**
Mainstream anime charts suffer from sequel survivorship bias, recency hype, and single-region blind spots. I built **AnimeTop (`v1.10.0`)**, a static zero-backend analytics platform powered by **Honest CQI**:

- **18 curated collections / 978 unique titles (1,850 slots, 1970–2026):** All-Time Top-500, 3 classic eras (`130/50/30`), annual archives (`2020–2026`, `100` each), 2026 seasons, and 3 zero-drift themed shelves (Top-100 Movies, Top-100 Niche Gems `<200K`, Top-40 Donghua).
- **Two-model blind 5D ABSA ensemble (`Qwen` + `Gemini 3.5 Flash Lite`, `n=330`):** **`ρ = 0.6500`**, **`ICC(2,1) = 0.5076`**, aligned **`MAE = 0.735`** (`pacing ρ = 0.7329`, `sound ICC = 0.7209`, `animation ICC = 0.6979`).
- **Static EN SEO, Open Datasets & Tools:** `/en/` static pages (`hreflang`), `catalog.csv` / `catalog.parquet`, `/tierlist/` (`1200×630 PNG`), `/explore/` (5D similarity graph), `/versus/` (1v1 + Studio vs Studio PNG export + Higher/Lower quiz), `/lab/#rank-trajectory` (Bump Chart), `/developers/` (`openapi.json` + embeds/SVG badges), automated `axe-core` WCAG 2.1 AA audit, and Chrome/Firefox MV3 extensions + Tampermonkey userscript **`v1.4.0`** (`RU / EN` toggle + `z_genre`).
- **5 real platforms calibrated with zero drift:** MyAnimeList, AniList, Bangumi, AniDB, and Filmarks (with vote counts and confidence gating in the East vs West clash view).
- **Author-centered reviews & blind ABSA v2:** `Reviewer Mean-Centering` covers `245/250` All-Time entries (`p < 0.05` lift vs eastern holdout on niche `<400K`, `n = 425`). All `534` `balanced_v2` LLM-ABSA profiles omit `Ref MAL` (`ρ(ABSA, rev_adj) = +0.3579` > `ρ(ABSA, MAL) = +0.2475`).
- **Transparent validation (`/lab/`):** paired 2000x bootstrap CIs, Pareto curves, blind ABSA audit, and a SHA-256 frozen **Winter 2027** pedigree forecast tracker (`t=0`).
- **Extras:** `Ctrl+K` command palette (`catalog_lite.json`), 1v1 Battle Arena & Higher/Lower quiz (`/versus/`), static CORS-* API v1 + live SVG badges/iframes (`/developers/`), full `RU / EN` toggle, and **Chrome/Firefox MV3 extensions + Tampermonkey userscript v1.3.0** for MAL, AniList, Shikimori, Bangumi, AniDB, and Filmarks.

Live site: https://artemchik103.github.io/animetop/
Source (MIT): https://github.com/ArtemChik103/animetop
