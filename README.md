# AnimeTop: Honest CQI v1.3 («Кураторский CQI») — 5 реальных платформ, LLM-ABSA и Топ-250

### Стек: Astro + Svelte 5 + Tailwind CSS & Python Statistical Core

Аналитическая система и интерактивный веб-дашборд для аудита аниме-релизов (**All-Time Топ-250**, сезоны 2026 года и годовые итоги 2020–2026 — **`582` уникальных тайтла**) на основе открытых данных **5 реальных платформ**: **MyAnimeList**, **AniList**, **Bangumi** (`586/589` в кэше, `517/582` в каталоге), **AniDB** (`504/540` валидных с `votes >= 50`, официальный клиент `animetop` v1, `457/582` в каталоге), **Filmarks** (`346/594` в кэше, `339/582` в каталоге), а также **`22 417`** реальных рецензий (**`8 782`** автора) и **`540`** оффлайн LLM-ABSA профилей (**Groq `qwen/qwen3.8-27b`** с русскими `pros`/`cons`; `100/100` Топ-100, `248/250` Топ-250, `536/582` в каталоге — `100%` всех тайтлов с рецензиями).

---

## Возможности продукта v1.3
- **3 интерактивных пресета:** «Кураторский» (по умолчанию), «Выбор критиков», «Зал славы» (`v1.0`-эталон).
- **Индикаторы сдвига `▲ / ▼` к MAL** и тултип позиций во всех пресетах.
- **Глобальный поиск по всем 12 коллекциям** (`public/data/catalog_index.json`, `582` уникальных тайтла) и кросс-годовое сравнение `1v1`.
- **Локальный импорт `Мои просмотры` (MAL XML / ID):** скрытие просмотренного, корреляция вкусов с пресетами и экспорт «Топ-10 непросмотренных» обратно в **MAL XML (`Plan to Watch`)**.
- **Шеринг и карточки:** двусторонние deep-links в URL (`?col=&preset=&dedup=&view=&anime=&compare=`), PNG-карточки `1200×630` для `1v1` и «Карточка вкуса».
- **Вкладка «Аналитика»** (эпохи, студии, главные открытия/переоценки к MAL) и **воронка сезонов франшизы** внутри карточки тайтла.
- **WebP-оптимизация постеров** в `astro.config.mjs`, **0 overflow** на `390×844` и готовый **GitHub Actions CI + Pages** (`.github/workflows/ci.yml`, `.github/workflows/pages.yml`).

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
6. **3 интерактивных пресета и исправления `v1.1` (`SmartToolbar.svelte`, `LeaderboardTable.svelte`):**
   - **«Кураторский»** (по умолчанию), **«Выбор критиков»**, **«Зал славы»** (чистый консервативный эталон `v1.0` без культовых/нишевых надбавок).
   - Долгострои (`One Piece` 1999, `Detective Conan` 1996) получают реальный возраст от `startDate` и `σ_age = 0.0` без ложной иконки `⏳`; значок `⏳` и строка `прогноз` строго синхронизированы (`|forecast - rank| >= 0.03`).
   - ABSA заякорён к фиксированной базе `Base_ref` (`50/50`) и не «плавает» при смене пресетов.

---

## Out-of-Time валидация и Ablation (`scripts/run_oot_ablation.py`)

Эксперимент на **118** исторических релизах 2019–2022 годов (параметры `v1.2`: `k_EB = 7.0`, `cool = 0.08`, прогноз консенсуса 2026 года строго по **ранним текстовым рецензиям MAL** до `endDate + 45 дней`, см. [oot_ablation_report.json](data/oot_ablation_report.json)):

- **Сырой бейзлайн (`baseline_raw_mean`):** RMSE `1.2892`, MAE `0.9786`, Spearman $\rho = 0.1264$
- **Полная модель (`full_model`):** RMSE **`0.8930`** (`-30.7%`), MAE **`0.6231`**, Spearman $\rho =$ **`0.2097`** (`+0.0833`)
- **1000x парный бутстрап 95% ДИ:** $\Delta\text{RMSE} \in [-0.4522, -0.3363]$, $\Delta\rho \in [+0.0130, +0.1584]$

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

# Пересборка всех 12 коллекций (All-Time, сезоны 2026, годы 2020–2026):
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

# JS/Svelte фронтенд-тесты (5 тестов):
pnpm run test:frontend

# Полный Python + Playwright E2E набор (93 теста):
pytest -q
```

---

## Лицензия
MIT.
