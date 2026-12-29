# AnimeTop: Honest CQI v1.42 — 3 835 аниме (83 коллекции 1960–2026, 5 222 позиции) + Reading Edition (1 019 тайтлов, Ext v2.13)

### Стек: Astro + Svelte 5 + Tailwind CSS & Python Statistical Core

**Онлайн-демо (GitHub Pages):** [https://artemchik103.github.io/animetop/](https://artemchik103.github.io/animetop/)

Аналитическая система и интерактивный веб-дашборд для кураторского аудита аниме (**All-Time Топ-500**, классические эпохи **1960–2019**, **8 тематических полок**, сезоны 2026 и **67 годовых топов 1960–2026** — **`83` коллекции, `5 222` позиции, `3 835` уникальных тайтлов, `9 028` кандидатов `all-time`, `2 002` `high` conf, `3 749` ансамблей `Qwen+Gemini` (`3 627` в каталоге), `0` студий `Unknown`**) и раздела **Reading Edition** (**`1 019` тайтлов**: манга, ранобэ, манхва, маньхуа и web novel, **`998/1 019` авторов (97.9%)**, **`761/761` двумодельных ABSA (`708` активных пар, `ρ=0.8337`, `45/45` `web_novel` с отзывами)**, **`717` тайтлов с реакциями MAL**, **`745` RU-названий**).

---

## Новое в v1.28–v1.42
- **v1.42.0:** облегчение **`/lab/` и `/en/lab/`** — ленивая клиентская загрузка `disagreement_explorer_data.json` (`4 335` строк, `428.8 KB`) и `absa_arbitration_list.json` (`74.9 KB`) в `DisagreementExplorer.svelte` и `ArbitrationExplorer.svelte` сбросила HTML-вес **`dist/lab/index.html` `1 884.7 → 420.4 KB` (`−77.7%`)** и **`dist/en/lab/index.html` `→ 417.4 KB`** (**`TOTAL dist/`: `669.21 → 667.32 MB`**), выделен интерактивный [RankTrajectoryChart.svelte](src/components/RankTrajectoryChart.svelte) с hover-подсветкой линий Топ-15; **точечный добор приоритетов** — добавлен [backfill_priority_gaps.py](scripts/backfill_priority_gaps.py) (встроен в `refresh-data.yml` с проверкой `abs(bgm_year - target_year) <= 1`, dict-схемой `anilist_tags_cache.json`, пересжатием `jikan_reviews_supplement.json.gz` и авто-синхронизацией `mal_reviews_newest_cache.json.gz` — **`+46` прямых отзывов MAL `sort=newest` 7/7**, *BNA* (`40060`): `Совершенно новый зверь`, `6` тегов, `14` реакций, **`low → medium`**; *Holy Knight Light* (`45574`) → Bangumi `326110`, **`obs=2: 459 → 458`**; отфильтрована коллизия *Tom & Jerry* `132372` для 2025 *Quiet Please!*); **наука и релиз-ассеты** — `edge_item_type`/`edge_title` для всех `13` `boundary_truncated_collections`, аудит **`2M mean` vs `3M median`** на спорных срезах [absa_arbitration_slice_audit.json](public/data/absa_arbitration_slice_audit.json) (`vs rev_adj`: `ALL_DISPUTES 0.0436 → 0.1455`, `Horror 0.1229 → 0.2202`, `Ecchi −0.3449 → +0.1339`, `Mecha 0.1829 → 0.2414`, `2020s 0.1187 → 0.2628`, но `Pre-2010 0.1607 vs 0.1060`; `vs east_z`: `2M mean` побеждает везде `0.3952 vs 0.2232`), 4-й график [04_dispute_odds_ratios.png](docs/release_v140/04_dispute_odds_ratios.png) (forest plot OR + 95% ДИ) и готовые посты [PUBLISH_PACK_V142.md](docs/PUBLISH_PACK_V142.md); **кросс-линки и QA** — блок **Топ-3 споров `Qwen vs Gemini`** на `/methodology/` со ссылкой на `/lab/#guess-who-agreed`, тест форматирования Winter 2027 `DONE` в RSS, assert **`3M Arb → Gemini`** в `test_extension_e2e.py` и синхронизация `refresh-data.yml` с аудитами `v1.40–v1.42`.
- **v1.41.0:** пройдены три ключевых рубежа — **`high` conf `1 999 → 2 002 / 3 835` (`52.2%`)**, единый пул **`all-time`: `8 835 → 9 028`** (**`+207` кандидатов** в `2001–2005` и `2017/2021/2022/2024–2026`; `5/5`: **`858 → 860`**, `obs=2`: **`465 → 459`**, `Filmarks`: **`2 057 → 2 065`**, кэш `2 217/3 926`, `boundary_truncated_count: 15 → 13`), **`0 / 3 835` студий `Unknown`** (`MAL 3098 Shutsugeki! Machine Robo Rescue` → `Sunrise`); **наука и API v1** — нормированный Fisher odds-ratio аудит споров [absa_dispute_rates.json](public/data/absa_dispute_rates.json) (база `8.44%`: **`Horror 14.12% (OR=1.88, p=0.0103 ★)`**, **`Ecchi 12.80% (OR=1.67)`**, **`Mecha 11.33%`**, **`2020s 11.11% (OR=1.48, p=0.0082 ★)`**, `Comedy 7.50%` ниже базы!), **мини-квиз `Who did gpt-oss-120b agree with?`** в [ArbitrationExplorer.svelte](src/components/ArbitrationExplorer.svelte), 4 зеркала `/api/v1/` (`ranking-sensitivity`, `absa-arbitration-list`, `absa-arbitration-lookup`, `absa-dispute-rates`) + `ApiExplorer`, очередь `top_priority_gaps` (`50` популярных `obs=2`/`low`, `#1 BNA`) в `data_health_matrix.json`; **расширение и юзерскрипт `v2.13.0`** (единый источник: бейдж **`3M Arb → Gemini/Qwen`**, ссылка **`2026 Recap / DNA`** в `popup.html`, обновлён `SUBMISSION_CHECKLIST.md`); **багфиксы и релизы** — поправлены `og:image:width/height` **`1200×630 → 960×504`** в [Layout.astro](src/layouts/Layout.astro), `RELEASE_POST_V140.md`, авто-changelog в `release-extension.yml` (YAML проверен), smoke-чек живого сайта `7/7 200 OK` и перевыполненный [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb).
- **v1.40.0:** предполётная готовность к **Winter 2027** (старт 15.01.2027) — авто-записи в **`/feed.xml`** при переходе чекпоинтов `done` и `Live Pulse`, head-to-head таблица в `generate_pr_summary.py`, шаблон постмортема [WINTER_2027_POSTMORTEM_TEMPLATE.md](docs/WINTER_2027_POSTMORTEM_TEMPLATE.md), сухой прогон `40 tracked, 1 rated`; **CI-гигиена и экономия** — `actions/upload-artifact@v4 → @v7` в `release-extension.yml`, синхронизация `refresh-data.yml` (`build_absa_ensemble`, `run_absa_weight_sweep`, `audit_absa_v2`), верхнеуровневый `boundary_truncated_count=15` в `data_health_matrix.json`, сжатие `mal_reviews_top500.csv → .csv.gz` (**`125.82 → 44.29 MB`**, **`−81.53 MB`**) и компактные CSS-классы `.ad-*` для `/anime/[id]/` (**`dist/anime/` + `dist/en/`: `−22.05 MB`**, **`TOTAL dist/`: `691.13 → 669.39 MB`**); **доборы** — Gemini recovery **`+4/19`** `qwen_only` (`absa_ensemble_cache: 3 746 → 3 749`, каталог **`3 625 → 3 628`**, **`qwen_only: 47 → 44`**; `32/44` имеют непустую ось без пересечения с Qwen) и расширение пулов **`2009–2006`** (**`+44` кандидата**, `all-time: 8 791 → 8 835`, фикс защиты `keep_n` в `fetch_year_candidates.py`), Bangumi/MangaDex RU/AniList `lexicon` подтверждены насыщенными; **интерактив и графика** — [ArbitrationExplorer.svelte](src/components/ArbitrationExplorer.svelte) (`308` споров на `/lab/`), [RankingSensitivityPanel.svelte](src/components/RankingSensitivityPanel.svelte) (Top-100 матрица 6 режимов: `LCB −90% 96%`, `Critics 89%`, `Hall of Fame 75%`, `Reviews-First 72%`, **`MAL Raw 52%`**), кнопка **`2026 Recap PNG`** в [AnimeDnaPanel.svelte](src/components/AnimeDnaPanel.svelte), 3 PNG-графика 1200×675 в `docs/release_v140/` и перевыполненный [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb).
- **v1.39.0:** облегчение деплоя и репозитория — **`dist/og/` `250.6 → 172.43 MB` (`960×504 q=52`, `−78.2 MB`)**, **`dist/posters/` `168.6 → 80.24 MB` (`w≤320 q=72`, `−88.4 MB`, оригиналы в `public/posters/` не тронуты; `TOTAL dist/`: `~841 → 691.13 MB`)**, обновлены `public/sw.js` (`animetop-v1.39.0`) и единый `load_json_or_gz()` ([io_utils.py](src/animetop/core/io_utils.py)), удалены 4 дублирующих несжатых JSON-кэша рецензий в `data/` (**`−133.20 MiB`** локально, запись `39178` сохранена в `jikan_reviews_supplement.json.gz`); восстановление пропусков **Qwen null-ABSA `+43/57`** → ансамбль **`3 704 → 3 746`** (`absa_models==2: 3 583 → 3 625`, **`qwen_only: 89 → 47`**, `n=3 625: ρ=0.7689, MAE=0.6346`, свип подтвердил **`KEEP_BALANCED_50_50`**); строгий exact-match добор авторов **Reading Edition `994 → 998 / 1 019` (`97.9%`, `280` авторов / `215 ≥2`)** без ложных совпадений; вывод науки `v1.38` в UI — блок **3-Model Blind Arbitration (`gpt-oss-120b`)** в `ModalOverviewTab` и `ConformalReliabilityPanel` (`absa_arbitration_lookup.json`, `308` записей), интерактивный выбор номинала `50%..95%`, переключатель **`Raw CQI ↔ Z-aligned`** в `SourceVsAnimeScatter`, неразрушающие студии **`CONNECT*` / `Atra*`** в `Spring2027RadarPanel`, бейджи **`review-backed` / `rating-only`** на `/reading/` и `/reading/[id]/`, **`conf90 ± / LCB`** на `/anime/[id]/`, полоса **`Live Pulse`** (`40` tracked, `1` releasing/rated dry-run) на `/winter-2027/`, черновик статьи/релиз-поста [RELEASE_POST_V139.md](docs/RELEASE_POST_V139.md) и перевыполненный [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb).
- **v1.38.0:** расширение пулов **`2001–2009` (+313)** и узких **`2017–2018` (+48)** (**`+361` кандидат**, `all-time: 8 433 → 8 791`, `2021–2026` насыщены `new=0`, **`boundary_truncated: 17 → 15`**, `2005–2009` чистые `headroom 31–71`, **`3 996` неиспользуемых постеров (`176.37 MB`)** перенесены в `data/posters_archive/`); **`100%` студий (`0 / 3 834 Unknown`)** после закрытия `10` классических и `3` новых записей `2001–2005`; восстановление Gemini ABSA (**`+248/267`**, **`absa_models==2: 3 381 → 3 583`**, **`qwen_only: 302 → 89`**, ансамбль **`3 704`**) и **`92/92` пустых `why_loved` + `why_loved_en` (`missing: 239 → 158`)**; **слепой арбитраж 3-й моделью `openai/gpt-oss-120b`** на спорных тайтлах (`>1.5`, **`306/307` аниме + `8/8` Reading**, `vs rev_adj`: `Gemini +0.1615`, `gpt-oss-120b +0.1488`, `Qwen −0.0733`, голоса `Gemini 177 vs Qwen 127`; `vs east_z`: `2M mean +0.3947`) — `absa_arbitration_report.json`; **Reading авторы `725 → 994 / 1 019` (97.5%, `shiki=+203, md=+62, bgm=+4`, `278` авторов / `213 ≥2`)** + кросс-корпусная калибровка **`reading_absa_cross_corpus_calibration.json`** (`n=285`, `offset=-1.157`, **`ρ(raw)=0.1738 → ρ(z)=0.3370`**); **EB-сглаживание Mondrian `low` (`±0.343 → ±0.456`, OOF `90.25%`)** + линза сортировки **`LCB −90%`** в `SmartToolbar`; OOT-абляция **`reaction_cqi_ablation_report.json`** (`promote=False`: `analysis_2x_no_meme` равен `uniform` `ρ=0.9131`); аудит **`spring_2027_audit.json`** (неразрушающие студии `CONNECT`, `Atra`, `12/12` приквелов, LF SHA-256 совпадает) и dry-run `Winter 2027 week2`; **исключение `dist/data/collections/` (~52.6 MB)** из деплоя Pages; календарь **`/winter-2027.ics`** + RSS; **единый источник правды для расширения и юзерскрипта `v2.12.0`** ([build_userscript.py](scripts/build_userscript.py), бейджи `2M disagree`, `conf90 ±`, `Adaptation Δ`); исправлен дублирующийся префикс `docs/store/05_` → `07_mal_reviews_sort_bias.png`; `+4` пресета в `ApiExplorer.svelte` и синхронизация `refresh-data.yml`.
- **v1.37.0:** двухконтурный добор кандидатов **`Popularity + Score DESC`** (`--score-tail-min`, `--pop-pages`, [fetch_year_candidates.py](scripts/fetch_year_candidates.py)) — **`+502` кандидата в `2010–2026`** (`all-time: 7 981 → 8 433`, **все 17 лет `2010–2026` теперь `≥3.0×`!**, **`under_3x: 35 → 30`**, **`modern_under_3x: 14 → 9`**, `8` новых тайтлов вошли в Топ-100, `720` неиспользуемых постеров архивированы); аудит **`Boundary Truncation Check`** в `data_health_matrix.json` честно доказал: **`2010–2015` — `0` обрезки** (`headroom 21–129`), `2016–2026` — нишевый `SCORE_DESC` хвост (`headroom 1–14`, `17` флагов всего); **Winter 2027 `v2`** (`Golden Kamuy → Brain's Base`, **`0` Unknown студий**, #1 `8.03`, замороженные `t0`/`v2_t0` не тронуты) + мультисезонная навигация `Winter / Spring 2027`; **Mondrian OOF кросс-платформенный коридор `90%`** в `ModalMetrologyTab` (`conformalLookup.js`, `n=3 373: OOF 90%=90.04% ±0.487, 95%=94.90% ±0.601`), бейдж **`2M disagree`** (`|Qwen−Gemini|>1.5`, `n=238 / 7.04%`) и подсказка продолжения (`ch`/`vol`/`st` из `anime_to_reading.json`) на `/anime/[id]/`; сжатие `preset_scores` внутри **`collections_lite/*.json`** (7 ключевых полей вместо 20 × 4); `Filmarks` авто-дедуп `92` OVA/Special (`Valid=2 207/3 916`, насыщен), `analysis_2x_no_meme` `n=1 852: ρ_east=0.5005`; синхронизирован `refresh-data.yml` (`+3` скрипта `v1.36`), E2E на `#conformal-audit` / `#source-vs-anime-scatter` / `#spring-2027-t0`, **`05_mal_reviews_sort_bias.png`** в `docs/store/` и перевыполненный [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb).
- **v1.36.0:** облегчённые **`collections_lite/*.json`** (стрип модальных полей + ленивая гидратация `/api/v1/anime/{id}.json` в `App.svelte` без ломки контрактов `dist/data/collections/`); заморозка **`spring_2027_predictions_t0.json`** (`40` тайтлов, `SHA-256: a37f0104c35e...`, мультисезонный бенчмарк с Winter 2027); 5-fold OOF аудит **`conformal_calibration_report.json`** (`n=3 377`: **`OOF 90%=90.1% (±0.480), 95%=95.0% (±0.593)`** vs `param ci_95=10.0% (±0.044)`) и **`absa_disagreement_root_cause.json`** (Anime `n=3 389: mean=0.6795, >1.5: 7.05%`, Reading `n=708: mean=0.3859, >1.5: 1.13%`) + **`ConformalReliabilityPanel.svelte`** на `/lab/`; квадрантный scatter **`SourceVsAnimeScatter.svelte`** на `/reading/` (`331` пара); **`+73` кандидата `2010–2020`** (`2020: 305`, `2019: 304`, **`under_3x: 37 → 35`**, **`modern_under_3x: 16 → 14`**, `214` неиспользуемых постеров архивированы); **`Filmarks` авто-дедуп `92` OVA/Special** (`2 055 → 2 062` активных / `2 206` валидных в кэше), **`Bangumi 3 163`** (`3 322` в кэше), `5/5: 856 → 858`, `2`-платформенных `462 → 456`, **`analysis_2x_no_meme` `n=1 853: ρ_east=0.5000`**, **`mal_sort_bias n=892: std −17.8%`**; безопасное усиление **`fetch_anidb_cache.py`** (дедуп `anidb_id`, `4.5s + jitter`, `--limit 100`, без обхода бана и без запросов к AniDB); унификация последних 3 пар **`index`/`embed`**; E2E-стражи `#spot-the-bias` и `Top Unadapted`, `audit_reaction_weights.py` в `refresh-data.yml`, `data-i18n` тест; **`ApiExplorer`** + OpenAPI (`+3` эндпоинта); расширение и юзерскрипт **`v2.11.0`** (плашка **Sort Bias** на MAL `/reviews`) + `docs/store/SUBMISSION_CHECKLIST.md` и перевыполненный [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb).
- **v1.35.0:** закрыт Groq Qwen-бэклог **`274/274` Reading** (**`761/761 = 100%` 2M кэш**, `absa_active_models={2: 708, 1: 30, 0: 23}` + `258` без ABSA, **`web_novel 45/45 = 100%` 2M**, **`n=708, 2 123 осей: ρ=0.8337 (+0.0363!), bias=+0.0143`**, **`285` пар source↔anime ABSA**) и **`+421` Anime Qwen (`3 391 → 3 812`)** + **`+422` Gemini (`3 794`)** + **`+378` `why_loved_en` (`3 605/3 605 = 100%`!)** → ансамбль **`3 491`** (`3 390` в каталоге, **`n=3 391: ρ=0.8011, ICC=0.7937, MAE=0.593`**, **`no_absa_plot: 368 → 235`**, `high: 1 948 / medium: 1 684 / low: 201`); добор **`+40` кандидатов `2011–2020`** (`2014-year: 299 → 301`, **`under_3x: 38 → 37`**, **`modern_under_3x: 17 → 16`**, `universe_capped: 21`, **`180`** неиспользуемых постеров архивированы в `data/posters_archive/`); реакция **`+52` MAL-отзыва (`n=1 852`)**: `analysis_2x_no_meme` `ρ_east=0.4994` (`mal_sort_bias n=891: std −17.5%, RMSE −12.2%`); интерактивный квиз **`SpotTheBiasQuiz.svelte`** на `/methodology/#spot-the-bias`, кнопка **«Без экранизации» / `Top Unadapted`** на `/reading/`, **6 новых эндпоинтов в `ApiExplorer.svelte`**, **11 унифицированных RU/EN Astro-страниц** (`22` тонкие обёртки), pytest-стражи **`test_reading_exports_and_audits.py`**, баннеры `docs/store/` под **`EXT v2.10`** и перевыполненный [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb).
- **v1.34.0:** переключены `mal_reactions` Reading Edition на беспристрастный `sort=newest` (`159` тайтлов `==20`) и выполнен 2000× bootstrap ablation **`rev_adj` для Reading** (`n=387`: `EB Δρ=+0.0022 [-0.0274, +0.0320], P=0.564` → честное **`KEEP_DIAGNOSTIC_ONLY`**); открытые таблицы **`reading.csv` (`313 KB`) & `reading.parquet` (`178 KB`, `1 019×47`)** + `/api/v1/`; второй dumbbell-SVG **Reading `−32.2%`** (*Berserk*, *Solo Leveling*, *Vinland Saga*) на `/methodology/`; **`universe_capped`** (`≤2000`) в `data_health_matrix.json`; чистка `PytestConfigWarning` в `pyproject.toml`; **`+52` MAL-отзыва** (`3 069` ключей в `jikan_reviews_supplement.json.gz`); **~147 KB RU/EN дедупликации** (`DevelopersPage`, `InsightsPage`, `ReadingDetailPage`, `AnimeDetailPage`); E2E-стражи `/movers/`, `/winter-2027/`, `/reading/`, `/reading/30002/`, `/dna/`; расширение и юзерскрипт **`v2.10.0`** (`ABSA 2M/1M/prose`, `MAE`, `/methodology/#sort-bias` в Reading hover).
- **v1.33.0:** независимое подтверждение смещения витрины MAL на **Reading Edition** (`159/159` `sort=newest`, `n=155` парных `==20`: **`std −32.2%`** `0.9069 → 0.6151`, *Berserk* `6.15→8.45`, *Solo Leveling* `4.35→6.15`, *Vinland Saga* `7.30→9.05`) и весов реакций (`n=387`, `4 908` rx-рецензий: `funny_only 0.2936`, `overall_helpful 0.3081`, **`analysis_2x_no_meme 0.3356`**); честный **`absa_active_models`** (`{2: 437, 1: 300, 0: 24}`) для 50 Reading-тайтлов без общих числовых осей; интерактивный **`DisagreementExplorer.svelte`** (Anime + Reading `Qwen↔Gemini`); дайджест **`/movers/`** & **`/en/movers/`** + предполётный блок Winter 2027 (`T−19d`); единые RU/EN шаблоны **`MethodologyPage.astro`** (якоря + `?`-ссылки из `AnimeModal`) и **`LabPage.astro`**; зеркала **`/api/v1/reading-reaction-weights.json`** и **`/api/v1/reading-mal-sort-bias.json`**; **`+89`** кандидатов в `2010–2023` (`under_3x: 42 → 38/83`); синхронизирован `refresh-data.yml` и перевыполнен [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb) (`10` ячеек).
- **v1.32.0:** пересчитан воспроизводимый ноутбук [reproduce_honest_cqi.ipynb](notebooks/reproduce_honest_cqi.ipynb) под `v1.32` (`3 833` аниме, `eb_log_members (k=3.0)`, `analysis_2x_no_meme`, `mal_sort_bias`, `5-Year Survival east_guard`, `Reading Edition 1 019`, `ρ=0.7974`); per-title бейдж расхождения **`Qwen↔Gemini MAE`** (`absa_disagreement`) на `/reading/[id]/` и `/en/reading/[id]/`; 2 inline-SVG графика на `/methodology/` и `/en/methodology/` (dumbbell `sort=suggested → sort=newest` vs MAL и кривые `Raw Mean` / `Student-t IRLS` / `Median` при 0–25% атаке `1.0`) + глобальная навигация `/methodology/` (`Navbar.svelte`, фикс `/en/developers/`, `/reading/`, `/winter-2027/`); API-зеркала **`/api/v1/mal-sort-bias.json`** и **`/api/v1/reading-absa-calibration.json`**; вежливый title-search добор MangaDex (`scripts/backfill_reading_mangadex_search.py`).
- **v1.31.0:** синхронизирован еженедельный [refresh-data.yml](.github/workflows/refresh-data.yml) со всеми скриптами `v1.27–v1.30`; исправлен ключ кэша в [generate_og_cards.py](scripts/generate_og_cards.py) (удалён `pkg_ver`, чтобы релизные бампа не сбрасывали все `4 852` OG-карты); добавлены публичные лонгриды **`/methodology/`** и **`/en/methodology/`** («Почему нельзя верить рейтингу MAL напрямую»); расширение и юзерскрипт **`v2.9.0`** с **hover-превью Reading Edition** (`RX`, 5D-бары, `why_loved`, `anime_delta`); актуализированы `README.md` и `/developers/`.
- **v1.30.0:** 5-fold CV аффинной калибровки Reading ABSA (`n=437`, `ρ=0.7974`, `MAE raw=0.3895 → shift=0.4016 → affine=0.4057`, `bias=−0.075`); аудит смещения MAL **`sort=suggested` vs `sort=newest`** (`n=892`, **`std −17.3%`**, `|d|>1: 172 → 133`, разборы *Frieren*, *FLCL*, *Toradora!*, *Paprika*); матрица покрытия Reading в `data_health_matrix.json`; живой `k_sweep` в `LabInteractiveSliders.svelte`; `+34` RU-названия Reading через MangaDex `altTitles["ru"]` (`708 → 742/1 019`); `why_loved_en: 3 229/3 229` (`100%`); `catalog_lite.json` **`3 680 → 3 343 KB`**, `reading_lookup.json v2` **`1 038 → 475.6 KB` (`−54.2%`, с `rx`)**; полная EN-локализация вкладок `AnimeModal`; `--qwen-only` в `build_reading_absa_cache.py`; тест перехода `pending → done` для Winter 2027; `E2E & Subpath QA` зелёный.
- **v1.29.0:** честный аудит **5-летнего выживания (`N=1 205`)** (`mal + rev_adj = 0.5419` vs `MAL = 0.5248`; активный срез `≥150K`: `EB rev_adj = 0.6172` vs `0.5833`; гард `<100K/30+`: без EB `Δρ = −0.0314`); паритет `analysis_2x_no_meme` в `strategy_proof_aggregation.py`; Reading MAL reactions (`717/1 019`) и первая межмодельная проверка Reading (`n=487`, `ρ=0.7974`, `MAE=0.3895`); `EB w_rev`, `Qwen↔Gemini MAE` и реакции в `AnimeModal` и `/reading/[id]/`; стражи `.json.gz` кэшей.
- **v1.28.0:** прямой бэкфилл MAL-отзывов (`96.2%` аниме, `820/820` Reading) взамен закрытого 1 октября 2026 публичного `api.jikan.moe` v4; защита от смещения `sort=suggested` (`mal_reviews_newest_cache.json.gz`, `903` тайтла `==20`); промоушен **`eb_log_members (k=3.0)`** и **`analysis_2x_no_meme`**; слепой 2-модельный ABSA аниме **`ρ = 0.8056`, `MAE = 0.5971` (`n=2 983`)**.

---

## Новое в v1.26
- **Углубление `1990–1999` (`3 704` аниме, `5 095` позиций, `99.8%` студий):** `1990–1999` подняты до `43–70`/год (`+293` тайтла, `12/12` постеров скачаны, `+286` точных MAL-баллов и RU, `Unknown`-студий всего **`9 / 3 704`**!); тяжёлый `catalog_index.json` (**`10.14 MB`**) исключён из деплоя `dist/data/`.
- **Покрытие и рекорды (`Bangumi 3 080+`, `Filmarks 2 099`, `ICC = 0.7316`, `ABSA v2 ρ = +0.5558`):** **Bangumi: `3 212/3 703` (`votes>0: 3 080`)**, **Filmarks: `2 099/3 619` (`+156` нетто, `votes>0: 1 847`, `0` дублей URL)**, **AniDB: `1 381`**; `obs={2: 424, 3: 1 031, 4: 1 378, 5: 871}`, `RU: 3 614 (97.6%)`, `tags: 3 577 (96.6%)`, **`why_loved_en: 1 940/1 940 = 100.0%`**. **`Inter-model (n=1 696): ρ = 0.7454, ICC(2,1) = 0.7316, MAE = 0.649, bias = -0.367`**, **`ABSA v2: ρ vs rev_adj = +0.5558`**, **`5-Yr Survival (N=696): rev_adj ρ = +0.5740`**, **`3-Platform Holdout (N=486): West+Rev +0.0592 (P=1.0 ★), MAL+Rev +0.0444 (P=1.0 ★)`**, **`Signal Dilution (N=3 280): High +0.0232 ★, 3/3 East +0.0178 ★, 150K–400K +0.0356 ★`**.
- **Reading Edition (`632 → 777` тайтлов, `100%` обложек):** `manga: 305`, `light_novel: 150`, `manhwa: 150`, `manhua: 120`, `web_novel: 52`, `multi: 716`, `linked_anime: 290`, `Bangumi: 499`, `MangaDex: 449`, `RU/Shiki: 554`, `Reading ABSA: 390` (`387/390 = 99.2%` 2M, `drop_rho=-0.3160`, **`adapt_rho=+0.5257`**!). Новые страницы **`/reading/creators/`** (`251` автор, `166` `≥2` работ), **`/reading/embed/[id]/`**, permalink `?a=&b=` в `ReadingComparePanel` и фикс Tailwind-бейджей на `/reading/[id]/`.
- **2026 Retro, EB `Adaptation Paradox`, Winter 2027 `Top Movers` и расширение `v2.4.0`:** панель **`Retro2026Panel.svelte`** (`/insights/#2026-retro`, освежены `50/50` Fall 2026); **EB-сжатие + тест регрессии к среднему** в `AdaptationParadoxPanel` (`Shaft #1 EB −0.021, n=21`, `Studio Pierrot −0.021, n=11`; `Akiyuki Shinbou −0.021, n=21`; `ρ(Src, Δ)=+0.0706`); блок **`Top Movers vs t0`** в `Winter2027Tracker`; зеркала API v1 (`retro-2026.json`, `reading-creators.json`, `winter-2027-lookup.json`); расширение/userscript **`v2.4.0`** (`SCHEMA_VERSION=13`, прогноз Winter 2027 `t0 → v2`, обновлён `popup.html` и баннеры `EXT v2.4`); вынесен `appRankHelpers.js`; `47/47` frontend-тестов green; пересчитан `reproduce_honest_cqi.ipynb` на `3 704` строках.

---

## Новое в v1.25
- **Углубление `2000–2003` (`83` коллекции `1960–2026`, `3 411` аниме, `4 803` позиций):** `2000` (`54→88`, `#1 Hajime no Ippo`), `2001` (`66→100`, `#1 Spirited Away`), `2002` (`83→100`, `#1 Princess Tutu`), `2003` (`84→100`, `#1 Kino's Journey`); `fix_unknown_studios.py` закрыл `64/73` классических пропусков (`73 → 9`, с учётом волны `2000–2003` осталось `41` для следующего добора); **`why_loved_en: 1 850/1 850 = 100.0%`**; исправлен первый бакет декад в `/insights/` (`1970–1989` → **`1960–1989`**).
- **Покрытие и рекорды (`ρ = 0.7406`, `ICC = 0.7174`, `ABSA v2 ρ = +0.5446`):** **`+114`** точных баллов MAL и RU (`RU: 3 330 = 97.6%`, `tags: 3 308 = 97.0%`, `staff_search: 1 306`, `franchises_index: 231`); **Bangumi: `2 974/3 411` (`votes>0: 2 847`)**, **Filmarks: `1 943/3 246` (`votes>0: 1 714`, `0` дублей URL)**, **AniDB: `1 381`**; `obs_platforms={2: 381, 3: 886, 4: 1 284, 5: 860}`, `conf: high 895 / medium 1 533 / low 983`. **`Inter-model (n=1 651): ρ = 0.7406, ICC(2,1) = 0.7174, MAE = 0.6521`**, **`ABSA v2 (n=1 828): ρ vs rev_adj = +0.5446`**, **`Signal Dilution (N=3 030): High +0.0252 ★, 3/3 East +0.0189 ★, 150K–400K +0.0360 ★`**, **`3-Platform Holdout (N=486): West+Rev 0.5659 (P=1.0 ★), MAL+Rev 0.5923 (P=1.0 ★)`**, **`5-Yr Survival (N=707): rev_adj ρ = +0.5702`**, **`EB Shrinkage: eb_2d_log_neff +0.0039 vs Flat (P=1.0 ★)`**.
- **Reading Era Evolution, 3-Click Roulette, живые слайдеры и Winter 2027 Scatter:** **`ReadingEraChart.svelte`** (пики: `Anime 2010–14 (8.01)`, `Manga 2010–14 (8.55)`, `LN 2000s (8.48)`, `Manhwa 2015–19 (8.27)`, `Manhua 2010–14 (7.75)`, `WN 2020–26 (8.29)`) и **`ReadingRouletteWidget.svelte`** (`391` неэкранизированный тайтл) на `/reading/`; живые ползунки **`wG` & `EB k`** (`LabInteractiveSliders.svelte`) на `/lab/`; scatter **`t0` vs `v2_t0`** в `Winter2027Tracker.svelte` + блок Winter 2027 в `generate_pr_summary.py` + mock-тест `fetch_winter_2027_live.py`.
- **API v1, сторы и рефакторинг:** зеркала **`/api/v1/reading-lite.json`** и **`/api/v1/adaptation-paradox.json`** + пресеты `ApiExplorer.svelte`; обновлённые PNG в `docs/store/` (динамический бейдж `EXT v2.3`); вынесен **`GlobalCatalogWizard.svelte`**; `44/44` frontend-тестов green; пересчитан `reproduce_honest_cqi.ipynb` на `3 411` строках.

---

## Новое в v1.24
- **67-летний архив (`1960–2026`, `83` коллекции, `3 310` аниме, `4 702` позиций):** открыта эпоха **`1960–1969`** (`56` пионеров, `56/56` постеров: `1969` `#1 Puss 'n Boots`, `1968` `#1 Sabu & Ichi`, `1967` `#1 Speed Racer`, `1963` `#1 Astro Boy`, `1960` `#1 Alakazam the Great`) и углублены **`1970–1979` (`28 → 78`)** и **`1980–1989` (`134 → 258`)** (`+230` тайтлов, `+226` точных MAL-баллов и RU).
- **Рекордный кросс-платформенный скачок (`5/5`: `720 → 860`!):** **AniDB снова онлайн — `+301` постоянная оценка (`votes_anidb>0: 1 079 → 1 381`)**; **Filmarks `2000–2004` + `1995–1999` + `1960–1989`: `1 682 → 1 892/3 145` (`+210` нетто, `0` дублей, `votes_filmarks>0: 1 501 → 1 675`)**; **Bangumi `2 799 → 2 914` (`votes_bangumi>0: 2 795`)**; `obs_platforms={2: 346, 3: 843, 4: 1 261, 5: 860}`, `conf: high 893 / medium 1 501 / low 916`, `RU: 3 227 (97.5%)`, `tags: 3 218 (97.2%)`.
- **Новые научные рекорды (`Reading 334/334 100% 2M!`):** **Inter-model (`n=1 611`): `ρ = 0.7340`, `ICC(2,1) = 0.7080`, `MAE = 0.6572`, `bias = -0.387`**; **ABSA v2 (`n=1 781`): `ρ vs rev_adj = +0.5394`**; **Signal Dilution (`N=2 964`): `High +0.0243 P=1.0 ★`, `3/3 East (n=860!) +0.0176 P=1.0 ★`, `150K–400K +0.0360 P=1.0 ★`**; утечка-защищённый свип весов **`KEEP_BALANCED_50_50_LOW_LEAK`** (`ΔMAL leak=+0.0374`); **Adaptation Paradox** расширен на **`22` режиссёра** (`Naokatsu Tsuda +0.144` vs `Masayuki Kojima −0.754`).
- **Winter 2027, `reading_lite.json`, DNA v2, расширение `v2.3.0` и рефакторинг:** скрипт **`fetch_winter_2027_live.py`** (`--dry-run` `40/40` AniList, `38/40` Shikimori) встроен в `refresh-data.yml`; **`reading_lite.json` (`502.6 KB` vs `955.2 KB`, `−47.4%`)** на `/reading/` и `/en/reading/`; мини-вердикт адаптации на `/anime/[id]/`; объединённый **`Anime + Reading DNA` (`animetop_profile_v2`)**; расширение и userscript **`v2.3.0`** (`SCHEMA_VERSION=12`, **inline-чипы `R-CQI`** на сетках манги/ранобэ + **`Copy MD Badge`**); вынесены `GlobalCatalogRadar.svelte` и `AppStatusBanners.svelte`; **`42/42`** frontend-теста green; пересчитан `reproduce_honest_cqi.ipynb` на `3 310` строках.

---

## Новое в v1.23
- **Reading Edition (`519 → 632` тайтла, `+113`):** добавлена классическая японская манга (`startDate_lesser: 20060101`), расширены `manga_jp` и `web_novel` → `manga: 242`, `light_novel: 120`, `manhwa: 121`, `manhua: 95`, `web_novel: 54`, `Bangumi: 425`, `MangaDex: 357`, `Shikimori/RU: 450`, **`577/578` локальных обложек**, **`241` связанная аниме-адаптация**. Добрано **`+288` реальных рецензий AniList** (`578` ключей) и **`334` слепых ABSA-профиля** (`318` dual-model + `16` Qwen-only, `334` `why_loved_en`). **`drop_rho=-0.2974 (n=597)`**, **`adapt_rho=+0.4597 (n=241, mean Δ=-0.240)`**, `z Δ` (`paired=147`): `plot +0.243 (89A/47S)`, `characters +0.199 (85A/49S)`, `animation/art +0.033 (39A/31S)`, `pacing +0.021 (56A/50S)`.
- **Filmarks (`1 501` активных голосов!) и покрытие `3 080`:** доборы `2005–2009` (`+43`, `17` дублей вычищено) и `2015–2019` (`+30`, `4` дубля вычищено) → **`1 630 → 1 682/2 761 (+52 нетто, 0 дублей URL)`** (`votes_filmarks>0: 1 458 → 1 501`). **`obs_platforms={2: 286, 3: 979, 4: 1 095, 5: 720}`**, **`conf: high 824 / medium 1 364 / low 892`** (`low` впервые `<900`!), `Bangumi: 2 680`, `AniDB: 1 079`, `RU: 3 001 (97.4%)`, `tags: 3 000 (97.4%)`.
- **Новые аналитические панели и отчёты:** **Adaptation Paradox** (`241` пара, **`32` студии `≥2` пар**: лучшие адаптеры `ufotable +0.041`, `david production +0.024`, `Tokyo Movie Shinsha +0.014`; сильнее первоисточник — `LIDENFILMS −0.593`, `Kinema Citrus −0.509`, `Ajiado −0.505`) на `/reading/`; все **7 методов EB-сжатия с 95% Bootstrap CI SVG** на `/lab/` (`eb_2d_log_neff +0.0027` vs West / `+0.0047` vs Flat, `eb_3d_age_volume +0.0025` / `+0.0046`, `P=1.000 ★`); **интерактивный API Explorer** (`ApiExplorer.svelte` с `cURL+jq`/`pandas`) на `/developers/`; живой **отсчёт `T−Xd` до Winter 2027 (`2027-01-15`)** в `Winter2027Tracker.svelte`.
- **Скорость загрузки, расширение `v2.2.0` и рефакторинг:** лёгкий **`anime_to_reading.json` (`19.2 KB` вместо `332.6 KB`)** в `LeaderboardTable.svelte`; **расширение и юзерскрипт `v2.2.0`** (`SCHEMA_VERSION=11`, добавлено поле `y` в `lookup.json`, исправлен расчёт перцентиля эпохи `e.cqi` и синхронизирован блок **`→ Compare with Source`**); вынесен `VersusSharedPanel.svelte` из `VersusArena.svelte`; пересчитан `reproduce_honest_cqi.ipynb`; добавлены тесты `tests/frontend/v123_features.test.mjs` (`39/39` frontend green).

---

## Новое в v1.22
- **57-летний архив (`1970–2026`, `73` коллекции, `3 080` аниме, `4 472` позиций):** добавлены 10 классических годовых топов 1970-х (`28/28` постеров, `28/28` точных MAL-баллов через Shikimori, `+26` RU, `+25/26` Bangumi, `+20/26` Filmarks, `+26` tags, `+60` staff, `+53` рецензии AniList, `21/21` слепых Qwen ABSA): **`1979` (`#1 Rose of Versailles 8.805`)**, **`1978` (`#1 Treasure Island 8.594`)**, **`1977` (`#1 Lupin III Part 2 8.429`)**, **`1976` (`#1 3000 Leagues 8.329`)**, **`1975` (`#1 Grendizer 7.755`)**, **`1974` (`#1 Heidi 8.462`)**, **`1973` (`#1 Doraemon 8.020`)**, **`1972` (`#1 Mazinger Z 7.736`)**, **`1971` (`#1 Lupin III 8.373`)**, **`1970` (`#1 Tomorrow's Joe 8.853`)**.
- **Доборы и покрытие:** **Filmarks `2010–2014` + `1970–1979`: `1 566 → 1 630/2 665 (+64 нетто, 0 дублей URL)`**, **Bangumi: `2 766 → 2 799/3 080 (+33)`**, **`RU: 3 001 (97.4%)`**, **`tags: 3 000 (97.4%)`**, **`4/5` платформ `1 008 → 1 069`**, `2`-платформенных `297 → 288`, `low` conf `923 → 911` даже при `+27` новых тайтлах.
- **Научные рекорды и новые графики:** **Inter-model (`n=1 571`): `ρ = 0.7306`, `ICC(2,1) = 0.7033`, `MAE = 0.658`**, **ABSA v2 (`n=1 737`): `ρ vs rev_adj = +0.5337`**, **Reading Validation (`n=519`): `adapt_rho = +0.5331`**, **5-Yr Survival (`N=715`): `rev_adj ρ = +0.5632`**, **Signal Dilution (`N=2 792`): High `+0.0238 P=1.0 ★`, `150K–400K +0.0383 P=1.0 ★`**, **2D EB-Shrink vs Flat: `+0.0049 P=1.0 ★`**. Добавлены **57-летний график эволюции аниме** (`EraEvolutionChart.svelte` на `/insights/`), **внутрикорпусные `z Δ`** в `SourceVsAnimeHub.svelte` (`paired=108`: `plot z=+0.178`, `animation/art z=+0.128`, `characters z=+0.123`, `pacing z=+0.009`) и 3D `eb_age_volume` в `run_shrinkage_audit.py`.
- **Payload `−505 KB`, UX и CI-автоматизация:** компактный `catalog_lite.json` (`4 161.6 → 3 656.7 KB`) с гидратором `src/utils/catalogLite.js`; вынесен `src/utils/globalCatalogFilter.js`; бейдж первоисточника `КНИГА`/`SRC` прямо в `LeaderboardTable.svelte`; экспорт **PNG `1200×630`** в `ReadingComparePanel.svelte`; сухой стресс-тест Winter 2027 `week2`; Jikan вынесен за ручной флаг `run_jikan`; удалено `40` сиротских `.pyc`; закрыт `PytestDeprecationWarning`; добавлен **`.github/workflows/release-extension.yml`** для авто-релизов расширения на каждом теге `v*`.

---

## Новое в v1.21
- **47-летний архив (`1980–2026`, `3 053` аниме, `63` коллекции, `4 444` позиций):** добавлены 10 классических годовых топов 1980-х (`134/134` постеров, `132/134` точных MAL-баллов через Shikimori, `+124` RU, `+107` Bangumi, `+124` tags, `+158` staff, `+276` рецензий AniList, `79/79` слепых Qwen+Gemini ABSA + EN): **`1989` (`#1 Gundam 0080 8.794`)**, **`1988` (`#1 Legend of the Galactic Heroes 9.273`)**, **`1987` (`#1 Royal Space Force: Honnêamise 8.463`)**, **`1986` (`#1 Maison Ikkoku 8.784`)**, **`1985` (`#1 Zeta Gundam 8.679`)**, **`1984` (`#1 Macross: DYRL 8.653`)**, **`1983` (`#1 Armored Trooper Votoms 8.443`)**, **`1982` (`#1 Ideon: Be Invoked 8.330`)**, **`1981` (`#1 Dougram 8.410`)**, **`1980` (`#1 Tomorrow's Joe 2 9.257`)**.
- **Filmarks `1980–1994` и покрытие `3 053`:** добор `1990–1994` (`+30`) и `1980–1989` (`+47`, `3` дубля вычищено) → **`1 566/2 564 (+74 нетто, 0 дублей URL)`**, **`4/5` платформ перешли `1 000+` (`{2: 297, 3: 1 039, 4: 1 008, 5: 709}`)**, `RU: 2 974 (97.4%)`, `tags: 2 974 (97.4%)`, `Bangumi votes>0: 2 646`, `AniDB: 1 079`, `Filmarks: 1 408`, `0` неиспользуемых постеров (`3 056/3 056`), `catalog_lite.json = 4 161.6 KB`, `search_index.json = 855.5 KB`.
- **Новые научные рекорды (`ICC > 0.70` впервые!):** **Inter-model (`n=1 564`): `ρ = 0.7289`, `ICC(2,1) = 0.7024`, `raw MAE = 0.6584`, `aligned MAE = 0.6373`, `bias = -0.399`** (`1 633` ансамбль, **`1 730` `why_loved`**, **`1 727` EN**); **ABSA v2 (`n=1 713`): `ρ vs rev_adj = +0.5322`** vs `MAL +0.3116`; **3-платформенный Holdout (`N=486`): `West+Rev = 0.5644`** vs `West 0.5043` (**`Δρ=+0.0601, P=1.000 ★`**), **`MAL+Rev = 0.5892`** vs `MAL 0.5432` (**`Δρ=+0.0460, P=1.000 ★`**); **Signal Dilution (`N=2 756`): High `+0.0243 P=1.0 ★`, 3/3 East `+0.0102 P=0.9705 ★`, 150K–400K `+0.0384 P=0.9995 ★`**; **2D EB-Shrink vs Flat: `+0.0051 P=1.000 ★`**; **EB vs Curator (`N=3 053`): `Δρ=+0.0048 P=1.0`, overlap `89/100`**.
- **Reading Edition — `244/244` двумодельный слепой ABSA (`0` пропусков):** добраны `+129` рецензий AniList (`465/465` ключей), закрыты все пропуски Qwen/Gemini (`manhua: 2 → 24`, `manhwa: 13 → 47`, `light_novel: 50 → 60`, `manga: 111 → 113`); 5D-бары, `why_loved`, фильтр `Has ABSA` и график разрывов (`paired=107`) встроены в `ReadingCatalogView`, `SourceVsAnimeHub` и `ReadingComparePanel`.
- **Продукт, Парето-кривые, расширение `v2.1.0` и проверки:** **11-точечный Pareto-свип весов `wG · Gemini + (1-wG) · Qwen`** (`run_absa_weight_sweep.py`, оставляем `w=0.50/0.50` для защиты от утечки MAL) и **Mean-Shift vs Affine** на `/lab/`; поиск по **Reading Edition в `Ctrl+K`** (`reading_search.json`, `69.2 KB`); блок **«Что почитать дальше» (`readNextPicks`)** и прямые ссылки `/reading/[id]/` на `/anime/[id]/`; **расширение и юзерскрипт `v2.1.0`** (5D ABSA + `why_loved` на Reading + бейдж `Source rated +X higher` на аниме); вынесен `specs_data.py`; пересчитан `reproduce_honest_cqi.ipynb` на `3 053` строках; проверен `refresh-data.yml` `dry_run=true` на GitHub Actions (`51759568580`, `240 passed`; `api.jikan.moe` возвращает `Errno 101: Network is unreachable` даже с GH runners — предохранитель корректно останавливается на `[1/20]`).

---

## Новое в v1.20
- **37-летний архив (`1990–2026`, `2 929` аниме, `53` коллекции, `4 310` позиций):** добавлены ранние 90-е (**`1994` `#1 Mobile Fighter G Gundam 8.345`**, **`1993` `#1 Slam Dunk 8.721`**, **`1992` `#1 Yu Yu Hakusho 8.695`**, **`1991` `#1 Dear Brother 8.519`**, **`1990` `#1 Moomin 8.342`**; `114/114` постеров, `112/114` точных MAL-баллов через Shikimori, `+91` Bangumi, `+165` рецензий AniList, `63/63` слепых Qwen+Gemini ABSA).
- **Удар по `2000–2004` и студиям:** **`Filmarks +95` нетто (`1 492/2 355`, `0` дублей)**, **`Unknown`-студий `132 → 9` (`126` разрешено через AniList/Shikimori)**, **`Bangumi: 2 539` активных (`2 659` в кэше)**, **`RU: 2 852/2 929 (97.4%)`**, **`tags: 2 852/2 929 (97.4%)`**, **`4/5` платформ `851 → 942`**, `low` confidence снизился **`911 → 900`** даже при `+110` тайтлах.
- **Научный прорыв по ABSA (`n=1 507` / `1 637`):** диагностика `run_affine_absa_cv.py` показала, что **Gemini** сильнее отражает текст рецензий (`ρ vs rev_adj = 0.5958` vs Qwen `0.5125`, утечка к MAL `0.091` vs `0.269`), а аффинное сжатие `affine_ols` **снижает** корреляцию (`0.6007 → 0.5814`). Перевод `build_absa_ensemble.py` на **`mean_shift` с сохранением дисперсии** поднял **ABSA v2 (`n=1 637`): `ρ vs rev_adj = +0.5316` (+0.0097!)**, **Inter-model (`n=1 507`): `ρ=0.7237, ICC(2,1)=0.6944, MAE=0.667`**, **5-Yr Survival (`N=697`): `rev_adj ρ=+0.5624`**, **Signal Dilution (`N=2 643`): High `+0.0240 P=1.0 ★`, 3/3 East `+0.0105 P=0.9785 ★`, 150K–400K `+0.0385 P=1.0 ★`**, **2D EB-Shrink vs Flat: `+0.0054 P=1.000 ★`**.
- **Reading Edition (`519` тайтлов, `466` мульти-платформенных, `176` ABSA):** собрано **`+815` рецензий AniList**, **`176` слепых ABSA-профилей** (`qwen=168`, `gemini=172`), аудит `run_reading_absa_gap_audit.py` (`107` пар: `pacing −0.503` держится лучше всего vs `characters −1.303` с учётом сдвига позитивности), **Bangumi `type=1`: `326 → 344 (+18)`**.
- **Payload, архив постеров, Winter 2027, OG, `/en/embed/`, расширение `v2.0.0`:** `catalog_lite.json` **`4 102 → 3 992.7 KB`**, `search_index.json` **`933 → 822.1 KB`** (короткие ключи), перенесено **`863` неиспользуемых постеров (`133.96 MB`)** в `data/posters_archive/` (Git LFS), в `refresh-data.yml` добавлены поиск Filmarks, `enrich_web_novels_deep.py`, `fetch_jikan_reviews_supplement.py --missing-only` *(с текущей сети `api.jikan.moe` недоступен по TLS handshake)* и неизменяемые чекпоинты Winter 2027 (`Kendall τ` + кривая калибровки на `/winter-2027/`), OG-карты Reading Edition, `/en/embed/[id]`, расширение и юзерскрипт **`v2.0.0`** с **`mangadex.org` (`266` UUID)** и **`+ Reading List`**, вынесены `AppModals.svelte` и `validation_stats.py`.

---

## Новое в v1.19
- **32-летний архив (`1995–2026`, `2 819` аниме, `48` коллекций) и точные баллы MAL:** добавлены **`1999–1995`** (`#1 ONE PIECE`, `Cowboy Bebop`, `Berserk`, `Sailor Moon Sailor Stars`, `Neon Genesis Evangelion`; `189/189` локальных постеров, `0` дрифтов); **`2 185`** округлённых фоллбеков AniList заменены на точные 2-значные баллы MAL через Shikimori (`+812` RU). **Bangumi: `2 568`**, **Filmarks: `1 397` (`0` дублей)**, **RU: `2 744/2 819 (97.3%)`**, **`+491` классических рецензий AniList**, **2M ABSA: `1 525` ансамбль (`1 456` активных, `ABSA v2 ρ vs rev_adj = +0.5219`, `ICC = 0.6778`)**, **2D EB-Shrink vs Flat: `+0.0054 (P = 1.000 ★)`**.
- **Reading Edition (`519` тайтлов, `0` пустых обложек):** глубокий добор `web_novel` через `/api/ranobe/{id}` (**`52/54`** реальных голосов, **`40/54`** Bangumi, `low: 55/55 → 15/54`). **`multi_platform: 463/519 (89.2%)`**, **Bangumi: `326`**, **MangaDex: `268`**, **Shikimori/RU: `344`**, **`adapt_rho: +0.5245 (175 пар)`**. Новые виджеты: **«Что почитать по Anime DNA»** (`ReadingDnaRecommender.svelte`), **`1v1` сравнение и CSV-экспорт** (`ReadingComparePanel.svelte`), фильтр **«Без экранизации»**.
- **Скорость сборки и гигиена:** `globalThis`-кэш в `anime/[id].astro` (убрано ~39 GB повторного `JSON.parse()`), `actions/cache@v6`, компактные `catalog_lite.json` (`4 102.4 KB`) / `search_index.json` (`933.4 KB`), вынесен `cqi_primitives.py`, пересчитан `reproduce_honest_cqi.ipynb` на `2 819` строках.

---

## Новое в v1.18
- **27-летний архив аниме (`2000–2026`, `2 648` тайтлов, `43` коллекции):** добавлены **`2004–2000`** (`#1 Monster`, `Kino's Journey`, `Princess Tutu`, `Spirited Away`, `Hajime no Ippo`; `390/390` локальных постеров, `0` дрифтов). **Bangumi: `2 416/2 648`**, **Filmarks: `1 319` (`0` дублей)**, **RU-кириллица: `2 577/2 648 (97.3%)`**, **`tags_top: 2 574`**, **`staff_cache: 2 738`**, **2M ABSA: `1 436` ансамбль (`1 374` активных, `ABSA v2 ρ vs rev_adj = +0.514`)**.
- **Reading Edition (`405` тайтлов, прорыв покрытия):** исправлен `/api/ranobe` для ранобэ — **`multi_platform: 198 → 319`**, **`Bangumi: 66 → 208`**, **`MangaDex: 150 → 204`**, **`Shikimori: 218 → 273`**, **`RU: 217 → 272`** (`light_novel low: 85 → 6`, `manhua low: 39 → 8`). Добавлены страницы **`/reading/[id]/`**, **`SourceVsAnimeHub.svelte`** (`adapt_rho: +0.3941 → +0.4898`, `mean Δ = -0.322`), трекер чтения в `/dna/` и SVG-бейджи `/badge/reading-{id}.svg`.
- **Winter 2027, стресс-тест `EB-Shrink` и CI:** заморожен `winter_2027_predictions_v2_t0.json` (`SHA-256`) + парный эвалюатор `t0` vs `v2_t0`; стресс-тест **`EB-Shrink` vs `Curator` (`N=2 648`)**: East-blind **`Δρ = +0.0041 (P=0.9995 ★)`**, Top-100 overlap `89/100`, ниша `<200K` `50 → 44` (`KEEP_OPTIONAL_PRESET`); добавлен `actions/cache@v4` для WebP/OG в CI; вычищено `3.86 MB` сырых `reviews` из `public/data/collections/`; расширение **`v1.9.0`** с поддержкой Reading Edition.

---

## Новое в v1.17
- **Reading Edition (`/reading/` & `/en/reading/`):** отдельный кросс-платформенный рейтинг печатных и веб-форматов (**`manga: 100`, `light_novel: 90`, `manhwa: 90`, `manhua: 70`, `web_novel: 55`**, `400/405` локальных обложек, **AniList + Shikimori/MAL + MangaDex + Bangumi**, `198` мульти-платформенных) с бейджем **«Первоисточник / Source»** на `/anime/[id]/` и API **`/api/v1/reading.json`**.
- **22-летний архив аниме (`2005–2026`, `2 276` тайтлов, `38` коллекций):** добавлены **`2009–2005`** (`#1 FMA:B`, `Clannad: AS`, `Gurren Lagann`, `Gintama`, `MUSHI-SHI`; `0` внешних постеров и `0` MD5-коллизий). **Bangumi: `1 985/2 276`**, **Filmarks: `1 236` (`0` дублей URL)**, **RU-кириллица: `2 209/2 276 (97.1%)`**, **`tags_top: 2 170`**, **`staff_cache: 2 360`**, **`+574` рецензий AniList**.
- **Научные прорывы:** **OOF-аффинный ансамбль 2M ABSA** (`1 369` парных профилей, **`mean aligned MAE: 0.720 → 0.639`**, **`n=1 309: ρ=0.7185, ICC=0.6752`**; **ABSA v2 `n=1 465`: `ρ vs rev_adj = +0.5132`** против `MAL +0.2742`); **2D East-blind EB-Shrink (`N=2 005`, `k=16.0`)** статистически значимо бьёт и West (`+0.0055`), и плоский `rev_adj` (`+0.0050, P=0.999 ★`) — добавлен опциональным пресетом **`EB-Shrink`**; **5-летняя выживаемость (`N=544`)**: `rev_adj ρ = +0.5735`.
- **Новые страницы, скорость сборки и гигиена:** **`/winter-2027/`** (`t0` vs `v2`), **`/dna/`** (`My Anime DNA` + рулетка гемов в 3 клика), SHA-256 кэш WebP/OG, облегчённый `catalog_lite.json` в `App.svelte`, рефакторинг `leaderboardFilter.js` / `watchlistActions.js`, удалены 13 старых ZIP расширений, **`mypy src scripts`: 0 ошибок (102 файла)**, пересчитан `reproduce_honest_cqi.ipynb`.

---

## Новое в v1.16
- **Архив `2010–2026` (`1 812` тайтлов, `33` коллекции, `3 120` позиций):** добавлены 5 годовых коллекций золотой эры (`100` тайтлов каждая, `0` внешних постеров) — **`2014-year`** (`#1 Ping Pong the Animation 8.944`), **`2013-year`** (`#1 Gintama Final Chapter 8.778`), **`2012-year`** (`#1 Gintama S2 P2 8.924`), **`2011-year`** (`#1 Steins;Gate 9.135`), **`2010-year`** (`#1 The Tatami Galaxy 8.913`).
- **Добор данных и страж Filmarks:** **`5/5` платформ `712/1 812`**, `conf: high 770 / medium 655 / low 387`, **Bangumi `1 659` (+367)**, **Filmarks `1 046` (`0` дублей URL, вычищено 35 OVA/Special/Cour-2 + тест `test_filmarks_invariants.py`)**, **`ru_titles_cache: 1 993` (`1 754/1 812 = 96.8%` кириллицы)**, **`+894` рецензий AniList (`236` тайтлов)**, **`rating_timeline_cache: 9 033` (`5 576` с `≥2` лет)**, **2M ABSA `1 204` парных профиля**.
- **Новые научные аудиты на `/lab/` (`LabInsightsPanels.svelte`):** **EB-сжатие `rev_adj` (`N=1 642`)** (`eb_log_members +0.0041 P=0.9795 ★`, `eb_members +0.0036 P=0.9770 ★` vs West avg, flat `+0.0016 P=0.6955`), **Signal-Dilution (`N=1 642`: High `+0.0212 P=0.9995 ★`, 3/3 East `+0.0117 P=0.9845 ★`, 150K–400K `+0.0318 P=1.0000 ★`)**, **ABSA v2 (`n=1 252`): `ρ vs rev_adj = +0.4841`** vs `MAL +0.2231`, **аудит расхождений Qwen vs Gemini (`n=1 204`: `ρ = 0.7301`, aligned MAE `0.6467`)**, **5-летняя выживаемость (`N=397`): `rev_adj ρ = +0.6049`** vs `MAL +0.4900`, **матрица покрытия `33` коллекций** и параллельный EB-прогноз **Winter 2027 `v2`** рядом с замороженным `t0`.
- **Продукт, рефакторинг и расширение `v1.8.0`:** **My Anime DNA (`1200×630` PNG + единый JSON-бэкап)**, **Рулетка скрытых гемов (3 клика)**, модульная разбивка `collections_builder/` / `GlobalCatalogGrid` / `VersusStudioPanel` / `VersusQuizPanel`, PR-сводка `generate_pr_summary.py` в `refresh-data.yml`, удаление `public/data/anime_top50_enriched.json` и расширение **`v1.8.0`** (hover-превью и `+ Backlog`).

---

## Новое в v1.15
- **Архив `2015–2026` (`1 367` тайтлов, `28` коллекций, `2 620` позиций):** добавлены **`2016-year`** (`#1 Your Name. 8.73`, `Avg CQI 7.944`) и **`2015-year`** (`#1 Gintama Season 3 9.10`, `Avg CQI 7.953`), обновлён `season_2026_fall.json`, сохранена заморозка **Зимы 2027** (`frozen_at: 2026-12-22`, SHA-256).
- **Добор данных и чистота:** **`5/5` платформ `668 → 710/1 367`**, `high conf: 687 → 743`, **`ru_titles_cache: 1 554` (`1 317/1 367 = 96.3%` кириллицы)**, `tags_top: 1 313/1 367`, `staff_cache: 1 442`, `+479` рецензий AniList (`126` тайтлов), вычищено **`26` дублей TV-URL Filmarks**; в `2019-year` `low` упал **`7 → 4`**.
- **Диагностика размывания сигнала и рекорды:** новый модуль **`SignalDilutionLab.svelte`** на `/lab/` и `/en/lab/` (`N=1 268`) честно показывает, почему `West+Rev` размывается на общем пуле (`+0.0044 [-0.0024, +0.0116], P=0.892`), но статистически доказан на **`High conf` (`n=743, +0.0184, P=0.9995 ★`)**, **`3/3 East` (`n=710, +0.0114, P=0.9855 ★`)** и **`150K–400K` (`n=296, +0.0341, P=1.0000 ★`)**. **3-платформенный Holdout (`N=486`)**: **`West+Rev 0.5473`** vs `MAL 0.5054` (`Δρ=+0.0419, P=0.998 ★`); ниша `<400K` (`N=254`): `+0.0594, P=0.995 ★`; **ABSA v2 (`N=1 031`): `ρ vs rev_adj = +0.4489`** vs `MAL +0.2063`; **5-летняя выживаемость (`N=230`): `rev_adj ρ = +0.5827`**.
- **Продукт, паритет и производительность:** отвязан `pnpm run build` от устаревшего `main.py enrich`; подключён локальный кириллический **`@fontsource/manrope`**; компактный **`search_index.json` (`527.1 KB` вместо `2 048.3 KB`)** для `Ctrl+K`; полный паритет **`/en/anime/[id]/`**; **трекер прогресса по франшизам** (`/franchises/`); фильтр **Standalone («Без приквелов»)**; экспорт **CSV/JSON** на `/lab/` и `/insights/`; расширение и userscript **`v1.7.0`** (оверлей `Plan to Watch` с `GEM`, `LOW`, `1v1` и `Highlight GEMs`).

---

## Новое в v1.14
- **Архив `2017–2026` (`1 206` тайтлов, `26` коллекций, `2 420` позиций):** добавлены **`2018-year`** (`#1 Violet Evergarden`, `Avg CQI 8.031`, `5/5: 59`) и **`2017-year`** (`#1 March comes in like a lion S2`, `Avg CQI 7.967`), `0` внешних постеров.
- **Прорыв в покрытии `2019-year` и `5/5` платформ:** в `2019-year` доля `low` confidence упала **`63 → 7` (`−89%`)**, `2`-платформенных — **`63 → 3`**, `5/5` выросло **`21 → 53`**. По всему каталогу: **`5/5` платформ `512 → 668/1 206`**, `confidence_tier`: **`high 687 / medium 356 / low 163`**, RU-кириллица: **`1 157/1 206 (95.9%)`**, `rating_timeline_cache`: **`9 028` (`5 565` с `≥2` лет)**; вычищено `13` дублей OVA/Special Filmarks.
- **Бенчмарки:** **ABSA v2 (`N=919`): `ρ vs rev_adj = +0.4403`** vs `MAL +0.2099`; **3-платформенный Holdout (`N=486`)**: `West+Rev 0.5472` vs `MAL 0.5058` (`Δρ=+0.0414, P(>0)=0.999 ★`), ниша `<400K` (`N=254`): `West+Rev vs West Δρ=+0.0576, P(>0)=0.997 ★`, **Pareto peak `0.5472`**; **5-летняя выживаемость (`N=230`): `rev_adj ρ = +0.5827`**. *(Расширенный holdout с редкими 1-восточными тайтлами `N=1 141` / `<400K N=959`: честно указан `+0.0051 [-0.0033, +0.0135], P(>0)=0.872`.)*
- **Продукт и расширение `v1.6.0`:** фильтр **`confidence_tier` (`all / no_low / high`)**, кликабельные эпохи/жанры/студии и **East−West студии** на `/insights/`, **Backlog Advisor (`Plan to Watch` + PNG `1200×630`)**, **кривая Longevity** в `/versus/`, расширение и userscript **`v1.6.0`** (`CONF`-бейджи, фильтры `hideLowConf / hideMv / Δ≥+0.3`, `/insights/`).
- **CI, A11y и гигиена:** `heading-order` (`<h3> → <h2>` для Lighthouse Accessibility `100/100`), мульти-маршрутный Lighthouse CI (`/`, `/catalog/`, `/anime/820/`), мобильные E2E **`390×844`**, тесты готовности **Зимы 2027**, `data/collections/*.json` в Git LFS и убрано предупреждение pytest.

---

## Новое в v1.13
- **Каталог перешёл `1 000+` (`1 047` уникальных тайтлов, `24` коллекции, `2 220` позиций):** добавлен годовой топ **`2019-year`** (`#1 Attack on Titan S3 Part 2`, `#2 Mob Psycho 100 II`, `#3 Symphogear XV`).
- **Чистые полки и изоляция MV/промо:** исправлены предикаты `iyashikei_top` (`#1 ARIA The ORIGINATION`, `#2 MUSHI-SHI`, `#3 Nichijou`), `psych_mystery` (`#1 Steins;Gate`, `#2 Monster`, `#3 MUSHI-SHI`), `scifi_cyberpunk` (`#1 LoGH`, `#2 Steins;Gate`, `#3 Gintama S3`); вынесен общий классификатор [`src/animetop/core/classification.py`](src/animetop/core/classification.py) (исключает клипы/трейлеры/gacha-промо из топов, исправлен ложный флаг на *Mushoku Tensei S3* `59193`); в сезонах 2026 `newOnly=true` по умолчанию.
- **Добор данных и рост бенчмарков:** Filmarks `--retry-misses` (`+25/50`, **`574 → 599/870`**, `votes_fm>0: 536 → 559`), восстановлены `29/29` пустых пар Gemini (`763` в ансамбле, `757/780` в каталоге), `anilist_tags_cache` `1 352`, **`ru_titles_cache`: `1 174` (`1 010/1 047 = 96.5%` кириллицы)**, **`5/5` платформ: `489 → 512/1 047`**. **Pareto `rev_multiplier=1.0` вырос `0.5086 → 0.5351` (`+0.0265`)**, **5-летняя выживаемость (`N=198`): `rev_adj ρ = +0.5740`**, расширенный Holdout (`N=908`, `<400K N=739`): `West+Rev vs West Δρ=+0.0168 P(>0)=0.999`, `MAL+Rev vs MAL Δρ=+0.0108 P(>0)=0.985`, 3-платформенный Holdout (`N=488`): `West+Rev 0.5351` vs `MAL 0.4963` (`P(>0)=0.995`).
- **Новые фичи и EN-паритет:** индикатор **Data Confidence (`high: 587 / medium: 252 / low: 208`)**, страницы **«Карта жанров и эпох» (`/insights/`, `/en/insights/`)**, **Checklist PNG `1200×630`**, умный **`Ctrl+K`** (полки, синонимы `«таймлуп»`/`«уют»`/`«космос»`, запросы **`«как X» / «like X»`**), дочистка зашитых RU-строк в EN-режиме.
- **CI и надёжность:** 4-категорийный **Lighthouse CI** (`performance` `95/92`, `accessibility ≥ 95`, `best-practices ≥ 95`, `seo ≥ 95`), `audit_a11y.py` на `22` маршрутах, расширенный E2E `v1.13` и `git gc`.

---

## Новое в v1.12
- **Почти 100% двумодельный слепой ABSA и 100% EN-паритет:** `Qwen + Gemini 3.5 Flash Lite` (`790/790` кэш, `n=751` matched): **`ρ = 0.7054`** (`+0.0551` к `v1.11`), **`ICC(2,1) = 0.5867`**, `MAE = 0.743`; ансамбль **`753` профилей** (`748/781` в каталоге). `why_loved_en` **`781/781` (100%)**.
- **Добор восточных платформ, тегов и таймлайнов:** **AniDB** `798 → 897` (`847` валидных, **`+88`**, пройдены все смапленные тайтлы), **Bangumi** `896 → 927/977` (`+31`), **Filmarks** `801 → 870` (`555 → 574` валидных, `+19`), **`5/5` платформ: `472 → 489/978`**; `anilist_tags_cache` `1 313 → 1 344` (`919/978` с `tags_top`); в `rating_timeline_cache.json` влиты датированные рецензии `anilist_reviews_supplement.json` (**`8 981` тайтл, `5 495` с `≥2` годами**).
- **Обновлённые аудиты:** ABSA v2 (`N=779`, `ρ vs rev_adj = +0.4209` vs `MAL +0.2430`), Holdout (`N=898`, ниша `<400K N=731`: `West+Rev vs West Δρ=+0.0179 P(>0)=1.000 ★`, `MAL+Rev vs MAL Δρ=+0.0121 P(>0)=0.995 ★`), **5-летняя выживаемость (`N=198`): `rev_adj ρ = +0.5710`** vs `mal_score +0.3521`, `Pareto rev_multiplier=1.0` (`0.5086`).
- **5 новых zero-drift полок (`18 → 23` коллекций, `2 120` позиций):** `short-gems` (`60`), `psych-mystery` (`60`), `scifi-cyberpunk` (`60`), `grounded-sports` (`40`), `iyashikei` (`50`).
- **Продукт и аналитика:** карта **«Радар хайпа и переоценёнок» 2×2** (`HypeRadarView.svelte`), постоянный **«Мой пресет»** в `localStorage` (`customPreset.js`), фильтр **скрытия MV/PV/короткометражек** (`moodFilter.js`), кнопка **Share Card PNG `1200×630`** на страницах аниме и в модалке, **живая автосинхронизация цифр в `FormulaModal`** (`src/data/liveFormulaStats.js`), облегчённый **`/franchises/` + `/en/franchises/`** (`FranchisesHub.svelte` + `franchises_index.json`).
- **Эндпоинты, SEO и CI:** `/en/privacy/`, **Bump Chart `#rank-trajectory`** на `/en/lab/`, **`/llms.txt`**, **`/api/v1/summary.json`**, автогенерация **Зимы 2027** в `refresh-data.yml` при `date >= 20270115`, поднятые пороги Lighthouse CI **`95/92`** (gzipped).
- **Расширение и userscript `v1.5.0`:** **оверлей-бейджи на карточках Shikimori и AniList** (`MutationObserver`, защита от дублей), пилюля **межмодельного расхождения `±dis · 2M`**, кнопка **«Compare 1v1 ⚔»** (`/versus/?a=<mal_id>`), синхронизация Chrome/Firefox MV3 (`SCHEMA_VERSION=6`) и Tampermonkey.

---

## Новое в v1.11
- **Массовый добор данных:** `+1 223` реальных рецензий AniList (`245` ранее пустых тайтлов), `All-Time Reviewer Mean-Centering` **`98.8%` в Топ-250** (`centered==0`: `53 → 3/250`) и **`94.2%` в Топ-500** (`98 → 29/500`), `+252` новых слепых профиля Groq `balanced_v2` (`553 → 805`), **`532` парных двумодельных профиля `Qwen + Gemini`** (`330 → 532`), **`why_loved_en` `530 → 757/977`**, `AniDB 590 → 675/977`, `Filmarks 486 → 534/977`.
- **Исправлен баг `cultural.platform_votes`:** реальные счётчики голосов Bangumi/AniDB/Filmarks теперь попадают во все 15 основных коллекций, `EastWestClashView`, `catalog_index.json`, `catalog_lite.json`, `catalog.csv` и `catalog.parquet` (`827` / `734` / `521` ненулевых строк).
- **Мобильный перформанс и CI:** SSR `/` и `/en/` урезаны до первых `15` строк above-the-fold с немедленной гидратацией, CI Lighthouse переведён на gzipped сервер (`scripts/serve_dist_gzip.py`), гейт `axe-core` поднят до **`--fail-on serious` на всех 19 маршрутах**.
- **Новые фичи:** **«Два списка рядом» (Shared Picks)** и **`1200×630` PNG дуэлей + 3 готовых спора** в `/versus/`, расширенная **`1200×630` PNG карточка «Мой вкус»** (топ-3 жанра, ср. `Δ vs MAL`, любимая студия, `%` к пресету), расширенный **Mood Picker** (`≤13` серий, `CQI ≥ 8.2`, скрытие просмотренного, «Мне повезёт»), поиск по **режиссёрам/композиторам/студиям в `Ctrl+K`** (`staff_search.json`).
- **Научная прозрачность:** исполняемый ноутбук **[`notebooks/reproduce_honest_cqi.ipynb`](notebooks/reproduce_honest_cqi.ipynb)** на публичном `catalog.parquet`; расширенная holdout-валидация (`N=878`, ниша `<400K N=712`): `West+Rev vs West` **`+0.0197 [0.0088, 0.0316] P(>0)=0.999`**, `MAL+Rev vs MAL` **`+0.0136 [0.0038, 0.0241] P(>0)=0.996`**, `5-летняя выживаемость N=192` (`rev_adj ρ=+0.453`), блок **«Где сиквел реально превзошёл оригинал»** на `/franchises/`.
- **SEO и граф франшиз:** **7 новых статических `/en/`-хабов** (`/en/franchises/`, `/en/creators/`, `/en/lab/`, `/en/versus/`, `/en/tierlist/`, `/en/explore/`, `/en/developers/`), отдельный RSS **`/feed-gems.xml`**, чистое правило `ALTERNATIVE` в `franchise_dag.py` (`MAL 7472` `Gintama - The Movie` → `franchise_id=918`).

---

## Новое в v1.10
- **Масштабирование (`662 → 978` уникальных тайтлов, `1 850` позиций):** `All-Time 400 → 500` (весь Топ-5 на 5/5 платформах: *LoGH* `#1`, *Joe 2* `#2`, *Clannad: AS* `#3`, *Steins;Gate* `#4`, *FMA:B* `#5`), годовые топы `2020–2026` до `100`, `era-2010s → 130`, `era-2000s → 50`, `era-classic → 30`, `movies → 100`, `niche-gems → 100`, `donghua → 40`.
- **2-модельный слепой 5D ABSA ансамбль (`scripts/build_absa_ensemble.py`):** `330` парных слепых профилей (`Qwen + bias-aligned Gemini 3.5 Flash Lite`), композитный **`ρ = 0.6500`**, **`ICC(2,1) = 0.5076`**, **`MAE = 0.759`** (`pacing ρ = 0.7329`, `sound ICC = 0.7209`, `animation ICC = 0.6979`).
- **Мобильная скорость и облегчённые страницы:** `latin-{400..800}.css` (убраны 15 лишних `.woff2` сабсетов), облегчены `/versus/`, `/explore/`, `/tierlist/` с асинхронной гидратацией `catalog_lite.json`.
- **Статический English SEO (`/en/`, `/en/catalog/`, `/en/anime/[id]/`):** `<html lang="en">`, `hreflang="ru"/"en"/"x-default"`, `sitemap.xml` и завершённый EN-перевод таблиц/бейджей/подсказок.
- **Экспорт `CSV` и `Parquet`:** `/api/v1/catalog.csv` (`534.1 KB`) и `/api/v1/catalog.parquet` (`263.4 KB`) в `/developers/` и `openapi.json`.
- **Новые инструменты:** `scripts/fetch_season_candidates.py` (zero-touch генератор `Winter 2027`), **Top-15 Rank Trajectory Bump Chart** на `/lab/#rank-trajectory`, **`1200×630` PNG** экспорт для «Студия vs Студия» в `/versus/`, автоматический **`axe-core` WCAG 2.1 AA** аудит (`scripts/audit_a11y.py`) в CI.
- **Расширение и userscript `v1.4.0`:** переключатель `RU / EN` (`why_loved_en`), бейдж `z_genre`, синхронизация Chrome/Firefox MV3 и Tampermonkey.

---

## Новое в v1.9
- **Межмодельная слепая проверка ABSA (`Qwen` vs `Gemini 3.5 Flash Lite`, `n=98`):** `ρ = 0.5669` (`pacing 0.7265`, `sound 0.6613`, `animation 0.6166`), `ICC(2,1) = 0.3851`, `MAE = 0.859`, `bias = -0.614` (честная фиксация разной строгости шкалы на `/lab/`).
- **Полный `RU / EN` паритет (zero-CLS):** `533/533` EN-переводов `why_loved` / `main_complaint` (`data/absa_en_cache.json`), переведённые `hero`-заголовки, описания `18` коллекций и модалки (без скрытого авто-переключения на гидратации, ломавшего CLS).
- **Масштабирование каталога (`580 → 662` уникальных тайтлов, `1 267` позиций):** `All-Time 250 → 400`, `era-2010s 50 → 80`, `era-2000s 30 → 34`, `era-classic 20 → 23`, `movies-top 50 → 75`, `niche-gems 50 → 75`, `76` постеров восстановлены автоматически.
- **Жанрово-нормированный Honest CQI (`z_genre`)** в `/catalog/`.
- **Новые страницы и режимы:** конструктор тир-листов **`/tierlist/`** (`PNG 1200×630`), интерактивный граф **`/explore/`** (5D-сходство), режим **«Студия vs Студия»** в `/versus/`, политика приватности **`/privacy/`**, **`/api/v1/openapi.json`**, однострочный `Navbar` (`Разделы ▾`).
- **Операционная надёжность:** живой `refresh-data.yml` (`dry_run=true`, run `50957626431` зелёный за `3m04s`), архив рангов `data/history/2026-W52.json`, чекпоинты `Зимы 2027` (`week2 / week6 / final`), `check_dist_links.py` + Mobile Lighthouse в `e2e.yml`, промо-ассеты CWS/AMO (`128×128`, `440×280`, `1400×560`).

---

## Новое в v1.8
- **3 новых zero-drift тематических полки (`15 → 18` коллекций):** `movies-top` (**Топ-50 фильмов**), `niche-gems` (**Топ-50 нишевых жемчужин `<200K`**) и `donghua-top` (**Топ-30 дунхуа CN**), строго согласованных с `all-time`.
- **Командная палитра `Ctrl+K` / `Cmd+K` / `/` и облегчённый `catalog_lite.json` (`695.5 KB` вместо `1 500.5 KB`, `−53.6%`)** для мгновенного поиска по 580 тайтлам и страницам.
- **Арена 1v1 и квиз «Выше / Ниже» (`/versus/`):** дуэли с прямой ссылкой (`?a=&b=`), сравнение 5D-аспектов и викторина с сохранением рекорда в `localStorage`.
- **Портал для разработчиков (`/developers/`):** документация статического API v1, живой конструктор iframe-виджетов и SVG-бейджей с копированием сниппетов.
- **Трекер прогнозов «Зима 2027» (`t=0` заморозка):** `data/winter_2027_predictions_t0.json` (`37/40` с SHA-256), `scripts/evaluate_winter_2027_predictions.py` и карточка на `/lab/`.
- **Слепой аудит LLM-ABSA `balanced_v2` (`scripts/audit_absa_v2.py`):** `534` профиля без `Ref MAL` (`ρ(ABSA, rev_adj) = +0.3579` > `ρ(ABSA, MAL) = +0.2475`), фильтр `minVotes`, счётчики голосов и бейдж `1/3` в `Восток vs Запад`.
- **Добор отзывов AniList + ABSA:** `+48` реальных рецензий и `+3` новых слепых ABSA-профиля (`why_loved`: **`533/580`**, `553` записи в кэше; оставшиеся короткометражки/MV/рекапы честно не имеют рецензий на MAL/AniList).
- **Полный `RU / EN` паритет, прогресс по эпохам и полный JSON-бэкап** (`watchlist`, `bookmarks`, `lang`, рекорд `/versus/`) в `/catalog/` и `WatchlistDrawer`.
- **SEO, a11y, CI и Open-Source пакет:** `rel="canonical"`, `og:url`, skip-link, Lighthouse-бюджет в `e2e.yml`, `refresh-data.yml` под `18` коллекций, `docs/ARCHITECTURE.md` (Mermaid), `CONTRIBUTING.md`, `SECURITY.md`, шаблоны GitHub Issues, `docs/store/` скриншоты и `docs/LAUNCH_POST_DRAFT.md`.
- **Безопасная упаковка git:** `git gc --aggressive` (loose-объекты `344 / 112.52 MiB → 0`, история не переписывалась).

---

## Новое в v1.7
- **Исправлены все постеры под GitHub Pages subpath (`/animetop/`):** устранён двойной префикс `/animetop/animetop/posters/*.webp` на всех 580 страницах `/anime/[id]/`, в SSR `/catalog/` и в `<link rel="preload">` главной `/`; исправлены 107 битых `.jpg`-ссылок на `/franchises/`; добавлен SVG `onerror`-фоллбек и регресс-тест на `ASTRO_BASE=/animetop/`.
- **Радикальное облегчение `/catalog/` (`2.65 MB → ~120 KB`):** SSR отдаёт компактную проекцию первых 60 карточек, полный `catalog_index.json` подгружается асинхронно.
- **Предсезонный радар «Зима 2027» (`winter_2027_radar.json`):** `40` главных анонсов сезона с AniList GraphQL (`37` с историческим pedigree по режиссёрам/композиторам/сценаристам, студиям и приквелам).
- **Улучшенные страницы `/anime/[id]/` и `/creators/`:** SVG-график таймлайна оценок, кнопка `1v1`, кликабельные ссылки на авторов и франшизы, дуэты «Режиссёр × Студия» и метрика «автор vs медиана студии».
- **RSS-фид (`/feed.xml`), Embed-виджет (`/embed/[id]/`) и SVG-бейджи (`/badge/[id].svg`)** без раздувания git.
- **Полный `RU / EN` на подстраницах и модалках** (`?lang=en` больше не теряется в `urlState.js`), **прогресс просмотра по архиву** и **шеринг подборки `#pick=...`** в `/catalog/`.
- **Расширение и userscript `v1.3.0`:** **Firefox MV3** (`browser_specific_settings.gecko` + отдельный ZIP), поддержка **Bangumi (`bgm.tv`/`bangumi.tv`), AniDB (`anidb.net`) и Filmarks (`filmarks.com`)** через `/api/v1/east-lookup.json`, живое переключение пресетов (`chrome.storage.onChanged`), фильтр подстраниц и возврат исходного порядка MAL Top.
- **Лосслесс gzip-сжатие отзывов:** `data/full_aggregated_reviews.json` (`61.76 MB`) заменён в git на `data/full_aggregated_reviews.json.gz` (`20.36 MB`, без LFS и без warning GitHub `50 MB`); все загрузчики читают оба формата прозрачно.
- **Выделенный workflow `.github/workflows/e2e.yml`:** сборка с `ASTRO_BASE=/animetop/`, автопроверка на отсутствие двойных префиксов и битых `.jpg`, Playwright E2E для сайта и расширения.
- **Честный `rank_diff.json`:** базовая линия `rank_snapshot.json` не затирается повторным прогоном в тот же день (ротация только при возрасте `≥ 6` дней или `--force-snapshot`).
- **Исправлены баги:** автозагрузка `globalCatalog` для `#taste=...`, мгновенный `ensureActiveFullData()` и глобальный поиск для `?anime=`, `capC` по активному пресету в What-If, сырые `` ` `` на `/lab/` и в `TimeTestView`, число коллекций `15` вместо `12`, единая версия `v1.7`.

---

## Новое в v1.4–v1.6
- **LLM-ABSA `balanced_v2` (без `Ref MAL`)** на Топ-250 с полями `why_loved`, `main_complaint`, `similar_to` (сбалансированный отбор: 2 высоких + 2 критических + 2 полезных рецензии).
- **Реальные теги и вайбы AniList** (`data/anilist_tags_cache.json`, `584/584` тайтлов) + расширенный `tropes.py` (14 позитивных вайбов + 5 тропов-фильтров) и **`~100%` русских названий** в каталоге.
- **Витрина «Восток vs Запад» (`EastWestClashView.svelte`)** — главные расхождения знатоков (`Bangumi / AniDB / Filmarks`) и массовой аудитории (`MAL / AniList`).
- **Витрина «Проверка временем» (`TimeTestView.svelte`)** — кто переосмыслен вверх, а кто остыл на реальных датированных рецензиях `2006–2026`.
- **Архив классических эпох:** `Эпоха 2010–2019` (`Топ-50`), `Эпоха 2000–2009` (`Топ-30`), `Классика 1970–1999` (`Топ-20`) с нулевым дрейфом относительно Топ-250.
- **Внутренние рекомендации «Похожие по 5D-профилю»** в модалке и на каждой статической странице `/anime/[id]/` (косинусное сходство 5D-аспектов + жанры + LLM `similar_to`).
- **Импорт списков Shikimori (публичный ник / JSON) и AniList (GraphQL по нику)** в дополнение к **MAL XML**.
- **Разделение сезонных коллекций** на «Новинки сезона» и отдельный компактный блок «Продолжающиеся долгострои сезона».
- **Страница `/catalog/` (`GlobalCatalogView.svelte`)** — полный кросс-эпоховый каталог с фильтром по диапазону лет, пресетам, жанрам и мульти-тегам AniList.
- **SEO & PWA:** `sitemap.xml`, `robots.txt`, `application/ld+json` (`TVSeries`/`Movie` + `AggregateRating`) на каждой странице `/anime/[id]/`, `manifest.webmanifest` и `sw.js`.
- **Архивирование `1 982` неиспользуемых кандидатских JPG (`94.27 MB`)** в `data/posters_archive/` (`.gitignore`) — в `public/posters/` остались только активные постеры.

---

## Возможности продукта v1.3
- **4 интерактивных пресета:** «Кураторский» (по умолчанию), «Выбор критиков», **«Голос критиков»** (`reviews_first`: вес рецензий до `58%`, `k_EB=4.0`, `cap ±0.60`), «Зал славы» (`v1.0`-эталон) + кнопка **«Применить к лидерборду»** в What-If симуляторе с URL-параметрами (`?w_rev=&w_cur=&w_seq=`).
- **Переключатель «Только новинки сезона»** (`?newOnly=1`) — скрывает долгострои старше 12 месяцев на сезонных вкладках.
- **«Радар находок»** (отдельная вкладка `Находки`) — отсекает блокбастеры (`members_root ≤ 300K`) и ранжирует недооценённые шедевры по лифту, `CultResidual`, `Excess 10s` и силе рецензий.
- **«Машина времени»** — SVG-спарклайн динамики оценок реальных рецензий по годам (`2006–2026`, `data/rating_timeline_cache.json`: `8 975` тайтлов, `5 469` с ≥2 годами).
- **Мобильный `CQI` без горизонтального скролла** — компактный встроенный бейдж `CQI / MAL / Δ` в ячейке названия на `<640px`.
- **Локальные шрифты `@fontsource/plus-jakarta-sans`** (без блокирующего запроса к Google Fonts) и **статические SEO-страницы `/anime/[id]/`** с OG-тегами для всех уникальных тайтлов каталога.
- **Индикаторы сдвига `▲ / ▼` к MAL** и тултип позиций во всех пресетах.
- **Глобальный поиск по всем 18 коллекциям** (`public/data/catalog_index.json` / облегчённый `catalog_lite.json`, `580` уникальных тайтлов, `100%` с русскими названиями из Shikimori) и кросс-годовое сравнение `1v1`.
- **Локальный импорт `Мои просмотры` (MAL XML / ID):** скрытие просмотренного, корреляция вкусов с пресетами, **персональные 5D-рекомендации по косинусному сходству аспектов** и экспорт «Топ-10 непросмотренных» обратно в **MAL XML (`Plan to Watch`)**.
- **Шеринг и карточки:** двусторонние deep-links в URL, **PNG-карточки `1200×630` для `1v1` с реальными WebP-постерами** и «Карточка вкуса».
- **Вкладка «Аналитика»** (эпохи, студии, главные открытия/переоценки к MAL) и **воронка сезонов франшизы** внутри карточки тайтла (`deadzone r_funnel ≥ 0.70`, `cap 0.14` для мягких пресетов; строгие `1.0 / 0.35` в «Зале славы»).
- **WebP-оптимизация постеров** в `astro.config.mjs`, **Git LFS-правила `.gitattributes`** + `scripts/slim_unused_posters.py` (`1 980` неиспользуемых кандидатских JPG / `94.16 MB`), **автообновление данных** (`.github/workflows/refresh-data.yml`) и **GitHub Actions CI + Pages**.

---

## Ключевые механизмы Honest CQI v1.3 (замороженное ядро v1.2)

1. **Кластер знатоков (асимметричный баланс `35% / 65% → 75%`, `cultural.py`):**
   - $z_{\text{West}} = 0.50 \cdot z_{\text{MAL}} + 0.50 \cdot z_{\text{AniList}}$, $z_{\text{Conn}} = 0.45 \cdot z_{\text{Bangumi}} + 0.30 \cdot z_{\text{AniDB}} + 0.25 \cdot z_{\text{Filmarks}}$ (строго по наблюдаемым данным).
   - Когда кластер знатоков оценивает тайтл выше Запада, его вес плавно растёт до **75%**.
2. **`CultResidual` — очистка `Passion` от гейтвей-эффекта (`cqi.py`):**
   - Глобальная OLS-регрессия по **2 378** тайтлам AniList ($\widehat{\ln \text{Passion}} = -7.1155 + 0.1064 \cdot \ln N + 0.3599 \cdot \text{score}$) снимает «эффект первого аниме» с мега-хитов и направляет бюджет `±0.18` культовым работам.
3. **`PeakIntensity` (`Excess 10s`, `cqi.py`):**
   - По реальным 1–10 гистограммам (без `WAR`-атак `1/10`) вычисляется превышение доли `10/10` над ожиданием от среднего балла (`±0.18`).
4. **Лифт нишевых шедевров (`Δ_niche`, `cqi.py`) и единое насыщение:**
   - Глобальная аудитория корня $N_{\text{eff}}(S_1) = \max(N_{\text{West}}(S_1), \kappa_{\text{BGM}} \cdot N_{\text{Bangumi}})$ (исключает двойной бонус китайским блокбастерам; дунхуа без Bangumi получают `0`).
   - Центрированная $\Delta_{\text{niche}}^{\text{centered}}$ складывается с `CultResidual` и `Excess 10s` внутри **единого `0.36 · tanh(sum / 0.36)`** (`0.42` в «Выборе критиков»), сохраняя верхнюю границу шкалы `~9.3`.
   - Асимметрия `w_E^eff` использует строго `max(0, z_conn - z_west)` (без эффекта soft-max при $d < 0$).
5. **Reviewer Mean-Centering и Student-t IRLS (`student_bayes.py`, `enricher_helpers.py`):**
   - По **8 782** уникальным авторам (`5 116` с $\ge 2$ рецензиями) оценки центрируются относительно строгости автора с EB-сжатием ($k_u = 4.0$).
6. **4 интерактивных пресета и исправления (`SmartToolbar.svelte`, `LeaderboardTable.svelte`):**
   - **«Кураторский»** (по умолчанию), **«Выбор критиков»**, **«Голос критиков»** (`reviews_first`) и **«Зал славы»** (чистый консервативный эталон `v1.0` без культовых/нишевых надбавок).
   - Долгострои (`One Piece` 1999, `Detective Conan` 1996) получают реальный возраст от `startDate` и `σ_age = 0.0` без ложной иконки `⏳`; значок `⏳` и строка `прогноз` строго синхронизированы (`|forecast - rank| >= 0.03`).
   - ABSA заякорён к фиксированной базе `Base_ref` (`50/50`) и не «плавает» при смене пресетов.

---

## Out-of-Time валидация и Ablation (`scripts/run_oot_ablation.py`)

Эксперимент на **118** исторических релизах 2019–2022 годов (параметры `v1.2`: `k_EB = 7.0`, `cool = 0.08`, прогноз консенсуса 2026 года строго по **ранним текстовым рецензиям MAL** до `endDate + 45 дней`, см. [oot_ablation_report.json](data/oot_ablation_report.json)):

- **Сырой бейзлайн (`baseline_raw_mean`):** RMSE `1.2892`, MAE `0.9786`, Spearman $\rho = 0.1264$
- **Прокси-модель ранних отзывов (`full_model`):** RMSE **`0.8939`** (`-30.7%`), MAE **`0.6229`**, Spearman $\rho =$ **`0.2123`** (`+0.0859`)
- **Константные референс-бейзлайны (узкий разброс когорты, `std = 0.3079`):** `const(7.95)` RMSE `0.4793`, `const(mean=8.32)` RMSE `0.3079` (не ранжирует). В **`production_prior_oot`** (`loo_prior` RMSE `0.3106`, механически не ранжирует) продакшн-бленд `loo_prior + Δ_rev` даёт **`RMSE = 0.3279`** (**`+0.0173` к LOO-приору**, но **`−74.6%`** к сырым отзывам `1.2892`) и **`ρ = 0.1786`** (`+0.0522` к сырым отзывам) — честный trade-off между якорем RMSE и ранговым сигналом.
- **Zero-Leakage Holdout консенсуса знатоков (`n = 245`, `2000x` парный bootstrap):** без доступа к Bangumi/AniDB/Filmarks `rev_adj` даёт **устойчиво положительное направление, но не значимое при $p < 0.05$**: `West + rev_adj` vs `MAL` `Δρ = +0.0074` (`[-0.0366, +0.0527]`, `P(>0)=0.650`); `West + rev_adj` vs `West avg` `+0.0324` (`[-0.0133, +0.0790]`, `P(>0)=0.922`); `MAL + rev_adj` vs `MAL` `+0.0223` (`[-0.0247, +0.0715]`, на нише `<400K`: `+0.0478`, `P(>0)=0.899`). Надбавки **`passion_adj` и `peak_adj` — редакционная кураторская добавка, не предиктор восточного среднего**: они статистически значимо смещают ранг от восточного holdout (`West + passion + peak` vs `MAL`: `Δρ = −0.0852`, `[-0.1381, -0.0360]`, `P(>0)=0.001`; ниша `<400K`: `−0.1120`, `P(>0)=0.032`).
- **Reviewer Mean-Centering на золотом фонде (`v1.4.1`):** подключены **`1 192` авторские рецензии AniList** и **`760` zero-drift профилей авторов** — активное центрирование работает на **`245/250` (`98%`)** тайтлах All-Time и на **100% Топ-12**.
- **Чистота провенанса (`v1.4.1–v1.4.2`):** удалены легаси-заглушки из `scripts/apply_episodes_data_driven.py`, добавлен автотест-страж на отсутствие synthetic-токенов (включая `data/absa_llm_cache.json`, запись `61469` *Steel Ball Run* чистая), починен честный замер `FCP` в `scripts/audit_perf.py` (cold/warm без фоллбека `0ms`).
- **Производительность (Lighthouse на собранном `dist/`):** Desktop **`100/100`** (`FCP = 0.3s`, `LCP = 0.3s`, `CLS = 0.001`, `TBT = 29ms`, `render-blocking: none`); Mobile (4G throttling) **`100/100`** (`FCP = 1.2s`, `LCP = 1.2s`, `CLS = 0`, `TBT = 65ms` — снижено с `355ms` за счёт отложенной гидратации и отказа от мобильного `backdrop-blur`).
- **Full-Catalog Holdout & 5-летняя выживаемость (`v1.5.0–v1.7.0`):** на расширенной нишевой выборке `<400K` (`n = 425`) `rev_adj` достигает **строгой значимости `p < 0.05`**: `West + rev_adj` vs `West avg` **`Δρ = +0.0305`** (`[+0.0104, +0.0520]`, `P(>0)=0.998`), `MAL + rev_adj` vs `MAL` **`+0.0202`** (`[+0.0030, +0.0385]`, `P(>0)=0.989`). В Pareto-свипе **`rev_multiplier = 1.0`** является точным максимумом (`ρ = 0.5239`).
- **Платформа `v1.5.0–v1.7.0`:** статическое JSON API v1 (`/api/v1/{index,catalog,top50,lookup,anilist-lookup,east-lookup}.json` и `/api/v1/anime/{id}.json`), `1200×630` OpenGraph JPEG-карточки (`/og/*.jpg`), хаб франшиз (`/franchises/`), хаб создателей (`/creators/`, дуэты «Режиссёр × Студия», «автор vs медиана студии»), открытая лаборатория валидации (`/lab/`), предсезонный радар «Зима 2027» и визард «Подбери на вечер» в `/catalog/`, RSS-фид (`/feed.xml`), Embed-виджет (`/embed/[id]/`) и SVG-бейджи (`/badge/[id].svg`), полный **`RU / EN`** (`?lang=en`), **Weekly Movers** (`rank_diff.json`), shareable **Taste Match** (`#taste=...`) и **Chrome/Edge/Brave/Firefox MV3-расширение + Tampermonkey `v1.3.0`** в [`extension/`](extension/).
- **Кураторская валидация (All-Time Топ-50):** нишевых классик (`< 400K` корневой аудитории) **23** на MAL → **28** в «Зале славы» → **32** в «Голосе критиков» → **33** в «Кураторском» → **34** в «Выборе критиков»; средний Bangumi в Топ-50 вырос с **`8.034`** (MAL) до **`8.358`** («Кураторский»).
- **1000x парный бутстрап 95% ДИ (`full_model` vs `baseline_raw_mean`):** $\Delta\text{RMSE} \in [-0.4505, -0.3363]$, $\Delta\rho \in [+0.0162, +0.1595]$

Подробная математическая спецификация приведена в [docs/CQI_METHODOLOGY.md](docs/CQI_METHODOLOGY.md), разбор свежего летнего сезона — в [docs/top_20_summer_2026_anime_analysis.md](docs/top_20_summer_2026_anime_analysis.md).

---

## Структура кодовой базы

```text
animetop/
├── src/
│   ├── animetop/
│   │   ├── core/
│   │   │   ├── aspects.py                  # Честный 5-осевой ABSA (title-stripping, >=5 упоминаний)
│   │   │   ├── conformal_prediction.py     # Выборочные 95% интервалы неопределённости
│   │   │   ├── cqi.py                      # Ядро Honest CQI, темпоральный байес, гистограммный WAR, retention
│   │   │   ├── cultural.py                 # Zero-Drift ECDF/Probit & MAD-Z калибровка и CRI
│   │   │   ├── deep_absa.py                # Расширенный синтаксический ABSA-парсер
│   │   │   ├── delta.py                    # Метрики «Хайп vs Качество» и дельты жанров
│   │   │   ├── edt.py                      # Квантильная модель ожиданий EDT (верхние 12%)
│   │   │   ├── enricher.py                 # Главный конвейер обогащения датасетов и бейджи
│   │   │   ├── enricher_helpers.py         # Кэш AniList/MAL, age_months, observed-only извлечение
│   │   │   ├── franchise_dag.py            # Граф PREQUEL/PARENT и Franchise Funnel Attrition
│   │   │   ├── kemeny_young.py             # Ранговая агрегация Кондорсе и Кендалла W
│   │   │   ├── preference.py               # DPP-диверсификация и матрица вкусовых фичей
│   │   │   ├── sentiment.py                # Теги настроений, плюсы и минусы тайтлов
│   │   │   ├── strategy_proof_aggregation.py # Экзогенная медиана Мулена (strategy-proof)
│   │   │   ├── student_bayes.py            # Взвешенный Student-t IRLS (nu=4), HDI и Kish n_eff
│   │   │   ├── topology.py                 # 2D/3D-проекция кластеров коллекции
│   │   │   ├── validation.py               # Ядро Out-of-Time валидации и Ablation Study
│   │   │   └── xai_shap.py                 # SHAP-водопад разложения CQI_rank
│   │   ├── data_catalog/                   # Сырые каталоги All-Time, 2020–2026 и сезонов 2026
│   │   ├── generator/xml_exporter.py       # Экспорт в MyAnimeList / Shikimori XML
│   │   ├── scraper/                        # Клиенты и парсеры MAL, AniList, Bangumi, Filmarks
│   │   └── cli.py                          # CLI (build, serve, export, enrich)
│   ├── components/                         # Интерактивный UI на Astro + Svelte 5 + Tailwind CSS
│   │   ├── App.svelte
│   │   ├── SmartToolbar.svelte
│   │   ├── LeaderboardTable.svelte
│   │   ├── AnimeGrid.svelte
│   │   ├── AnimeModal.svelte               # 5 вкладок (Водопад, ABSA, Гистограмма, Франшиза, Кросс-платформа)
│   │   ├── FormulaModal.svelte             # Методология Honest CQI и OOT/Ablation отчёт
│   │   ├── CompareModal.svelte             # Сравнение тайтлов 1v1
│   │   ├── FranchiseDagViewer.svelte       # Граф франшиз и воронка дожития
│   │   ├── RadarCompatibilityOverlay.svelte # 5D радар совместимости
│   │   ├── TasteBanditQuiz.svelte          # Интерактивный подбор предпочтений
│   │   ├── TopologicalMap.svelte           # Топологическая карта сезонов
│   │   ├── WhatIfSimulator.svelte          # Сценарный симулятор
│   │   └── BingeWeeklyAdvisorModal.svelte  # Советник формата просмотра
│   └── data/formulaSpecs.js                # Спецификации формул для FormulaModal
├── scripts/
│   ├── build_all_collections.py            # Параллельная пересборка всех 12 коллекций
│   ├── run_oot_ablation.py                 # Запуск Out-of-Time валидации, бутстрапа и структурного аудита
│   ├── fetch_anilist_metadata_cache.py     # Полный BFS-сбор метаданных, гистограмм и связей AniList
│   ├── fetch_mal_statistics_cache.py       # Сбор 1–10 гистограмм MAL (/stats) для детектора WAR
│   ├── fetch_bangumi_cache.py              # Сбор реальных оценок Bangumi (api.bgm.tv) для кластера Восток
│   └── build_historical_reviews_cache.py   # Кэширование исторических отзывов MAL
├── data/                                   # Кэши, коллекции, отчёт OOT (oot_ablation_report.json)
├── public/                                 # Статические JSON-артефакты и локальные постеры для Astro
└── tests/                                  # Юнит-, интеграционные, фронтенд- и Playwright E2E-тесты
```

---

## Быстрый старт

### Требования
- **Python 3.10+**
- **pnpm** (для Astro / Svelte / Node-тестов)

```bash
# Режим разработки Astro (HMR):
pnpm dev

# Пересборка всех 15 коллекций (All-Time, классические эпохи, сезоны 2026, годы 2020–2026):
python scripts/build_all_collections.py

# Повторный запуск Out-of-Time валидации и Ablation:
python scripts/run_oot_ablation.py

# Статическая проверка типов, сборка и предпросмотр:
pnpm run check
pnpm run astro:build
pnpm run preview
```

### Тестирование и линтинг

```bash
# Линтинг Python:
ruff check src tests scripts

# Проверка типов Python:
mypy src

# JS/Svelte фронтенд-тесты (11 тестов):
pnpm run test:frontend

# Полный Python + Playwright E2E набор (122 теста):
pytest -q
```

### Хранение данных и размер репозитория

- `data/full_aggregated_reviews.json` (`61.32 MB` в распакованном виде, **`~20.2 MB`** в сжатом zlib-паке git) намеренно хранится без Git LFS, чтобы `AnimeTop CI` и еженедельный `Refresh Data (Weekly)` читали его напрямую без дополнительного `git lfs pull`.
- Старые неиспользуемые JPG-кандидаты (`1 977` файлов) удалены из истории git в ходе очистки `v1.4.2` (`251 → 69.84 MB`); существующие локальные клоны до `2026-12-20` (`dade91b`) следует переклонировать заново (`git pull --ff-only` не сработает). Подробности — в [CHANGELOG.md](CHANGELOG.md).

---

## Лицензия
MIT.
