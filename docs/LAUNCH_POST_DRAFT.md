# Launch Post Drafts (RU & EN)

## Russian Draft (Habr / VC / Telegram / Anime Communities)

**Заголовок:** Я собрал честный рейтинг аниме на 5 платформах (MAL, AniList, Bangumi, AniDB, Filmarks) без накруток и с учётом живых рецензий — Open Source

**Текст:**
Обычные рейтинги аниме часто ломаются о три вещи: хайп-бомбинг в момент выхода, эффект выжившего в сиквелах (3-й сезон всегда выше 1-го, потому что его смотрят только фанаты) и разницу культур (массовый Запад против японского Filmarks и китайского Bangumi).

Я сделал **AnimeTop (`v1.9.0`)** — полностью статический open-source дашборд с открытой методологией **Honest CQI**:
- **18 коллекций, 662 уникальных тайтла (1970–2026):** All-Time Топ-400, 3 классические эпохи, годовые топы 2020–2026, сезоны 2026 и 3 тематические полки (Топ-75 фильмов, Топ-75 нишевых жемчужин `<200K`, Топ-30 дунхуа).
- **Межмодельная проверка ABSA (`Qwen` vs `Gemini 3.5 Flash Lite`, `n=98`):** слепой тест на одинаковых рецензиях дал `ρ = 0.5669` (`pacing 0.7265`, `sound 0.6613`, `animation 0.6166`, `ICC = 0.3851`).
- **Виральные инструменты:** `/tierlist/` (`PNG 1200×630`), `/explore/` (интерактивный граф 5D-сходства), `/versus/` (1v1 + «Студия vs Студия» + Higher/Lower квиз), `/developers/` (`OpenAPI 3.1` + виджеты/SVG-бейджи), `/privacy/` и расширение Chrome/Firefox `v1.3.0`.
- **5 реальных платформ:** MyAnimeList, AniList, Bangumi (`597` в кэше), AniDB (`518/554`) и японский Filmarks (`428/603`). Zero-drift калибровка (Median/MAD + ECDF).
- **Авторские рецензии имеют реальный вес:** Reviewer Mean-Centering (центрирование строгости каждого автора на `245/250` тайтлах All-Time) + Student-t Empirical Bayes. На расширенной нишевой выборке `<400K` (`n = 425`) `rev_adj` даёт статистически значимый прирост к консенсусу знатоков (`p < 0.05`, `P(>0) = 0.998`).
- **Слепой 5D LLM-ABSA (`balanced_v2`, 534 профиля):** модель получает 2 лучших, 2 критических и 2 полезных отзыва **без оценки MAL** (`ref_mal_omitted: true`), поэтому `ρ(ABSA, rev_adj) = +0.3579` выше, чем `ρ(ABSA, MAL) = +0.2475`.
- **Никакой магии и «чёрных ящиков»:** в открытой лаборатории `/lab/` лежат кривые Парето, 2000x парный бутстрап и честное признание, где редакционная надбавка уводит ранг от среднего. Там же заморожен предсезонный радар **«Зима 2027»** (`t=0`, `37/40` с SHA-256).
- **Фишки продукта:** быстрый поиск `Ctrl+K`, арена `1v1` и квиз «Выше/Ниже» (`/versus/`), конструктор виджетов/SVG-бейджей и бесплатный статический JSON API v1 (`/developers/`), **расширение Chrome/Edge/Firefox + Tampermonkey `v1.3.0`** (работает прямо на MAL, AniList, Shikimori, Bangumi, AniDB и Filmarks).

Демо: https://artemchik103.github.io/animetop/
GitHub: https://github.com/ArtemChik103/animetop

---

## English Draft (Reddit r/anime / Hacker News / GitHub Show)

**Title:** Show HN / r/anime: AnimeTop v1.8 — Open-source anime ranking fusing MAL, AniList, Bangumi, AniDB, and Filmarks with author-centered reviews and blind 5D ABSA

**Body:**
Mainstream anime charts suffer from sequel survivorship bias, recency hype, and single-region blind spots. I built **AnimeTop (`v1.9.0`)**, a static zero-backend analytics platform powered by **Honest CQI**:

- **18 curated collections / 662 unique titles (1970–2026):** All-Time Top-400, 3 classic eras, annual archives (2020–2026), 2026 seasons, and 3 zero-drift themed shelves (Top-75 Movies, Top-75 Niche Gems `<200K`, Top-30 Donghua).
- **Inter-model blind ABSA reliability (`Qwen` vs `Gemini 3.5 Flash Lite`, `n=98`):** `ρ = 0.5669` (`pacing 0.7265`, `sound 0.6613`, `animation 0.6166`, `ICC = 0.3851`).
- **Tools & OpenAPI 3.1:** `/tierlist/` (`1200×630 PNG`), `/explore/` (5D similarity graph), `/versus/` (1v1 + Studio vs Studio + Higher/Lower quiz), `/developers/` (`openapi.json` + embeds/SVG badges), full `RU / EN` (`533` translated summaries + browser locale auto-detect), `/privacy/`, and Chrome/Firefox MV3 extensions.
- **5 real platforms calibrated with zero drift:** MyAnimeList, AniList, Bangumi, AniDB, and Filmarks (with vote counts and confidence gating in the East vs West clash view).
- **Author-centered reviews & blind ABSA v2:** `Reviewer Mean-Centering` covers `245/250` All-Time entries (`p < 0.05` lift vs eastern holdout on niche `<400K`, `n = 425`). All `534` `balanced_v2` LLM-ABSA profiles omit `Ref MAL` (`ρ(ABSA, rev_adj) = +0.3579` > `ρ(ABSA, MAL) = +0.2475`).
- **Transparent validation (`/lab/`):** paired 2000x bootstrap CIs, Pareto curves, blind ABSA audit, and a SHA-256 frozen **Winter 2027** pedigree forecast tracker (`t=0`).
- **Extras:** `Ctrl+K` command palette (`catalog_lite.json`), 1v1 Battle Arena & Higher/Lower quiz (`/versus/`), static CORS-* API v1 + live SVG badges/iframes (`/developers/`), full `RU / EN` toggle, and **Chrome/Firefox MV3 extensions + Tampermonkey userscript v1.3.0** for MAL, AniList, Shikimori, Bangumi, AniDB, and Filmarks.

Live site: https://artemchik103.github.io/animetop/
Source (MIT): https://github.com/ArtemChik103/animetop
