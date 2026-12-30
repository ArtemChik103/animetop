# Полный гайд по публикации AnimeTop (`v1.55.0` / Extension `v2.18.0`)

Здесь собраны шаги и готовые тексты для публикации проекта на все площадки. Все файлы уже лежат в репозитории и на GitHub Releases:

- **Сайт (RU / EN):** https://artemchik103.github.io/animetop/ и https://artemchik103.github.io/animetop/en/
- **Релиз со всеми архивами:** https://github.com/ArtemChik103/animetop/releases/latest
- **Датасет (`dist_dataset/`):** 20 файлов, 6.02 МБ, лицензия CC-BY-4.0, DOI: https://doi.org/10.5281/zenodo.25789759, Hugging Face: https://huggingface.co/datasets/pechkurofff/animetop-honest-cqi
- **Расширение (`v2.18.0`):** `animetop-extension-v2.18.0.zip` и `animetop-extension-firefox-v2.18.0.zip` в корне репозитория
- **Юзерскрипт:** `extension/animetop-honest-cqi.user.js` · Greasy Fork: https://greasyfork.org/ru/scripts/613818-animetop-honest-cqi-overlay
- **Графика для магазинов:** `docs/store/`
- **Графики для статей (12 штук, 1200×675):** `docs/release_v140/`

---

## Порядок действий (чтобы ссылки совпадали)

1. Сначала выложите датасет на **Zenodo** и получите DOI.
2. По желанию впишите этот DOI в `CITATION.cff`, `README.md` и `README.en.md`.
3. Выложите датасет на **Hugging Face Datasets**.
4. Залейте расширение в **Chrome Web Store**, **Firefox AMO** и **Edge Add-ons** (модерация занимает от пары часов до 2–3 дней).
5. Опубликуйте юзерскрипт на **Greasy Fork**.
6. Когда датасет и хотя бы один магазин готовы, публикуйте посты на **Habr / DTF / VC**, **Show HN**, **Reddit** и **Dev.to**.

---

## 1. Zenodo (получить DOI на датасет)

1. Пересоберите папку `dist_dataset/`, если правили данные:
   ```powershell
   python scripts/build_open_dataset_bundle.py
   ```
2. Откройте https://zenodo.org/uploads/new и войдите через GitHub.
3. Загрузите все файлы из папки `dist_dataset/` (20 файлов данных плюс `README.md`, `CITATION.cff`, `.zenodo.json`, `datapackage.json`, `SHA256SUMS.txt`). Можно вместо отдельных файлов прикрепить архив `animetop-dataset-v1.55.0.tar.gz` из GitHub Releases.
4. Заполните поля (они же лежат в `.zenodo.json`):
   - **Resource type:** Dataset
   - **Title:** `AnimeTop — Honest CQI: Cross-Platform Anime & Reading Quality Audit (1960–2026)`
   - **Creators:** `pechkurofff` (`Independent researcher`)
   - **License:** Creative Commons Attribution 4.0 International (`CC-BY-4.0`)
   - **Keywords:** `anime`, `manga`, `recommendation-systems`, `debiasing`, `empirical-bayes`, `llm-absa`, `cross-cultural-ratings`
   - **Description:**
     > Cross-platform ratings dataset for 3,835 anime (1960–2026, 83 collections) and 1,024 manga, light novels, manhwa, manhua, and web novels. Uses only observed scores from MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex, with no synthetic ratings or fabricated reviews. Includes Parquet and CSV tables, blind Qwen/Gemini 5D ABSA outputs, validation reports, and SHA-256 frozen 2027 pre-season forecasts.
5. Нажмите **Publish**. Сохраните выданный DOI вида `10.5281/zenodo.XXXXXXX`.
6. Впишите DOI в `CITATION.cff` (строка `doi: "10.5281/zenodo.XXXXXXX"`) и добавьте бейдж в `README.md` и `README.en.md`. Не ставьте выдуманный DOI до публикации.

---

## 2. Hugging Face Datasets

1. Войдите на https://huggingface.co/datasets и создайте публичный датасет `pechkurofff/animetop-honest-cqi`.
2. Загрузите содержимое `dist_dataset/` через браузер или CLI:
   ```powershell
   hf auth login
   hf upload pechkurofff/animetop-honest-cqi dist_dataset . --repo-type dataset
   ```
   Если `huggingface-cli` не установлен, откройте вкладку **Files and versions**, нажмите **Add file**, выберите **Upload files** и перетащите все файлы из `dist_dataset/`.
3. Откройте вкладку **Dataset Viewer** и убедитесь, что отображаются обе конфигурации из `README.md`: `anime_catalog` (`catalog.parquet`) и `reading_catalog` (`reading.parquet`).

---

## 3. Chrome Web Store, Edge Add-ons и Firefox AMO

Перед загрузкой проверьте, что файлы свежие (либо возьмите их прямо из GitHub Releases `v1.55.0`):
- `animetop-extension-v2.18.0.zip` (Chrome, Edge, Brave, Opera)
- `animetop-extension-firefox-v2.18.0.zip` (Firefox, `strict_min_version: 121.0`)

### Куда загружать
- **Chrome Web Store:** https://chrome.google.com/webstore/devconsole (разовый сбор Google $5, проверка обычно 1–3 дня).
- **Firefox AMO:** https://addons.mozilla.org/developers/ (бесплатно, проверка от часов до пары дней; при запросе исходников укажите `https://github.com/ArtemChik103/animetop` и каталог `extension/`).
- **Edge Add-ons:** https://partner.microsoft.com/dashboard/microsoftedge/overview (бесплатно, подходит тот же ZIP, что для Chrome).

### Порядок загрузки картинок из `docs/store/`
- **Иконка (128×128):** `icon_128x128.png`
- **Promo tile (440×280):** `promo_tile_440x280.png`
- **Marquee (1400×560, по желанию):** `marquee_1400x560.png`
- **Скриншоты (1280×800, 5 штук по порядку):**
  1. `01_dashboard_all_time.png`
  2. `04_extension_mal_overlay.png`
  3. `07_mal_reviews_sort_bias.png`
  4. `02_versus_arena.png`
  5. `03_developers_api_embeds.png`

*(В запасе ещё есть `05_tierlist_maker.png` и `06_5d_similarity_graph.png` — их можно докинуть на Firefox AMO.)*

### Готовые тексты для карточки магазина (копируйте как есть)

- **Name:** `AnimeTop — Honest CQI Overlay`
- **Short description (до 132 символов):**
  `Shows calibrated Honest CQI anime and manga scores, 5D review breakdowns, and MAL sort-bias notes right on the page.`
- **Category:** Productivity (или Fun / Entertainment)
- **Language:** English (внутри расширения есть переключатель RU / EN)
- **Privacy Policy URL:** `https://artemchik103.github.io/animetop/privacy/`
- **Homepage / Support URL:** `https://github.com/ArtemChik103/animetop/issues`

**Detailed description:**
```text
Adds Honest CQI scores next to titles on MyAnimeList, Shikimori, AniList, Bangumi, AniDB, Filmarks, MangaDex, RanobeDB, and NovelUpdates.

What it shows:
- Calibrated cross-platform score (Honest CQI), difference vs MAL, and archive rank.
- Confidence band (90% interval) and a 2 to 4 year rating-aging estimate for recent releases (2024–2026).
- Inline chips in top charts, search results, and manga lists (plus a quick Sort by CQI button on MAL Top Anime).
- Hover tooltip with the main audience complaint (EN), Bangumi ZH shift tag (+0.555), and Reading Edition adaptation delta.
- 5D review aspect bars (Plot, Animation, Sound, Characters, Pacing) and links to the full title page on AnimeTop.
- Popup with 4 ranking presets (Curator, Critics, Reviews First, Hall of Fame), offline title search, RU/EN toggle, and links to the frozen 2026 snapshot.

Privacy:
No accounts, no cookies, no analytics, and no user tracking. The extension only sends read-only GET requests to static JSON files on artemchik103.github.io/animetop/ and caches them locally with chrome.storage.
```

**Single purpose statement (для анкеты Chrome Web Store):**
```text
Displays cross-platform Honest CQI ratings, 5D review summaries, and MAL review sort-bias indicators on supported anime and manga database websites.
```

**Permissions justification:**
- **`storage`:**
  `Saves the user's selected preset, language (RU/EN), enabled toggle, and a local 12-hour cache of the public lookup JSON files.`
- **`host_permissions`:**
  `Reads static public JSON lookup files from artemchik103.github.io/animetop/. Content script runs on MAL, Shikimori, AniList, Bangumi, AniDB, Filmarks, MangaDex, RanobeDB, and NovelUpdates to render local score badges and tooltips.`

---

## 4. Greasy Fork (юзерскрипт для Tampermonkey / Violentmonkey)

1. Откройте https://greasyfork.org/en/script_versions/new (войдите через GitHub).
2. Вставьте содержимое файла `extension/animetop-honest-cqi.user.js`.
3. В описании укажите короткий текст:
   > Adds Honest CQI cross-platform scores, 5D review breakdowns, Bangumi ZH tags, and MAL sort-bias notes directly on MyAnimeList, Shikimori, AniList, Bangumi, AniDB, Filmarks, MangaDex, RanobeDB, and NovelUpdates. Source and privacy policy: https://github.com/ArtemChik103/animetop
4. Можно включить синхронизацию по raw-ссылке с GitHub: `https://raw.githubusercontent.com/ArtemChik103/animetop/master/extension/animetop-honest-cqi.user.js`.

---

## 5. Пост для Habr / DTF / VC.ru (простой живой текст без штампов)

Какие картинки приложить: `docs/store/01_dashboard_all_time.png`, `docs/release_v140/01_mal_sort_bias.png`, `docs/release_v140/06_decade_inflation.png`, `docs/release_v140/10_bangumi_plus271_impact.png`, `docs/release_v140/11_studio_genre_specialization.png`, `docs/release_v140/12_most_divisive_1960_2026.png`.

**Заголовок (на выбор):**
- *Habr:* «Как я пересчитал оценки 3 835 аниме и 1 024 манги по 7 сайтам, и почему старые рейтинги ломаются»
- *DTF / Telegram:* «Собрал честный рейтинг аниме и манги по 7 базам (без накруток сиквелов). Вот что вышло по итогам 2026 года»

**Текст:**
```text
На MyAnimeList у свежих сиквелов почти всегда завышенный балл. Причин несколько: накрутка на старте, эффект выжившего (третий сезон смотрят в основном те, кому зашёл первый), разница между западной и восточной аудиторией и старые классические тайтлы, которые оценивали строже.

За 2026 год я собрал открытый статический сайт AnimeTop с формулой Honest CQI. Бэкенда нет, всё крутится на GitHub Pages. В базе 3 835 аниме с 1960 по 2026 год и 1 024 тайтла в разделе чтения (манга, ранобэ, манхва, маньхуа и веб-новеллы). Синтетических оценок и придуманных отзывов нет: беру только реальные цифры с MyAnimeList, AniList, китайского Bangumi, AniDB, японского Filmarks, Shikimori и MangaDex.

Поверх оценок я добавил анализ текстов рецензий двумя моделями (Qwen и Gemini) по пяти критериям: сюжет, графика или рисовка, звук или мир, персонажи и темп. Важная деталь: оценку тайтла я в промпт не передаю, поэтому модели не подгоняют разбор под цифру на MAL.

Вот что интересного нашлось в данных:

1. Топ 2026 года без накрутки сиквелов.
Если убрать завышение за статус продолжения, на первом месте оказывается Journal with Witch (CQI 8.64 против 8.70 на MAL), на втором False Memory (8.56 против 8.71), на третьем Re:ZERO 4 (8.55 против 9.04). Сильнее всего просели относительно MAL громкие релизы: Steel Ball Run (8.29 против 9.00), Jujutsu Kaisen 3 (7.87 против 8.57) и Frieren 2 (8.19 против 8.83).

2. Первая страница отзывов на MAL перекошена.
Если смотреть не вкладку «рекомендованные» (sort=suggested), а обычные свежие отзывы (sort=newest), разброс отклонений от реального балла тайтла падает на 17.8% в аниме и на 32.2% в манге и ранобэ. На первой странице просто чаще всплывают резкие полярные тексты с реакциями.

3. Инфляция оценок у аниме и дефляция у манги.
У аниме средний балл на MAL вырос с 6.44 в 1960-х до 7.97 в 2020-х (а на AniList вообще с 6.09 до 8.09). При этом японский Filmarks почти стоит на месте (7.76 против 7.91 в 10-балльной шкале), а китайский Bangumi в 2020-х держится около 6.93.
В разделе чтения картина обратная. С 1990-х к 2020-м средний балл на Bangumi упал на 1.160 (у аниме вырос на 0.321), на AniList упал на 0.322 (у аниме вырос на 1.468), а Honest CQI снизился на 0.477. Видимо, в каталоге старая манга уже отфильтрована временем, а в 2020-х добавилось много массовых вебтунов и ранобэ.

4. Китайский Bangumi заметно охладил манхву.
Когда я добрал 271 недостающую оценку с Bangumi (стало 897 из 1 024), число тайтлов с низким доверием упало с 83 до 42, а общий порядок почти не сдвинулся (корреляция 0.979). Зато внутри категорий разница большая: манхва потеряла в среднем 62.5 позиции (Bangumi ниже западной базы на 1.29 балла), ранобэ просели на 16.1 позиции, а манга даже выросла на 10.9.

5. Наивное сравнение культур врёт.
Если просто сравнить среднюю оценку отзывов с Bangumi и с MAL/AniList, разница кажется огромной: −1.02 балла. Я взял 60 одинаковых тайтлов (по 12 каждого формата) и прогнал обе выборки отзывов через те же модели. Оказалось, что 45.6% разницы дал разный состав списков (на Bangumi больше маньхуа), а реальная строгость китайских читателей составляет −0.555 балла (доверительный интервал от −0.780 до −0.331). По тесту Краскела–Уоллиса этот сдвиг одинаков для всех пяти форматов (p = 0.714).

6. Специализация студий и самые спорные тайтлы.
Посчитал по 77 студиям, в каких жанрах они выступают сильнее собственного среднего (например, у Bandai Namco Pictures лучший жанр sci-fi, у Ghibli приключения, у Shaft махо-сёдзё). Из самых спорных работ (если брать тайтлы от 25 тысяч зрителей) сильнее всего Восток любит 4-кому по «Стальному алхимику» (разрыв +1.87), а Запад финал «Гинтамы» (−1.87). Самый большой общий разброс (культурный разрыв плюс спор моделей по отзывам) у No Game, No Life.

Что можно пощупать прямо сейчас:
- Дашборд: https://artemchik103.github.io/animetop/
- Итоги 2026: https://artemchik103.github.io/animetop/retro-2026/
- Аналитика и тепловая карта студий: https://artemchik103.github.io/animetop/insights/
- SQL-песочница прямо в браузере (DuckDB-WASM поверх Parquet, движок грузится только по клику): https://artemchik103.github.io/animetop/developers/
- Расширение для Chrome/Firefox и юзерскрипт (подписывает оценки прямо на MAL, Shikimori, AniList, Bangumi, AniDB, Filmarks и MangaDex): https://github.com/ArtemChik103/animetop/releases/latest
- Код, тесты, ноутбук и датасет (CC-BY-4.0, 20 файлов): https://github.com/ArtemChik103/animetop

Отдельно перед стартом зимнего сезона 2027 (15 января) я заморозил прогнозы с хешами SHA-256, чтобы весной честно проверить ошибку, а не подкручивать модель задним числом. Если найдёте баг в данных или спорную привязку тайтла, закидывайте issue на GitHub.
```

---

## 6. Show HN (Hacker News)

**Важно для HN:** без восклицательных знаков, без маркетинга, максимум фактов. Ссылайтесь прямо на сайт или на страницу `/en/developers/` (HN любит живой DuckDB-WASM в браузере!).

- **Title:**
  `Show HN: AnimeTop – Cross-platform anime/manga rating audit with in-browser DuckDB-WASM`
- **URL:**
  `https://artemchik103.github.io/animetop/en/`
- **First comment:**
  ```text
  I built a static, zero-backend rating audit covering 3,835 anime (1960–2026) and 1,024 manga/light novels/manhwa/web novels.

  It combines real observed scores from MyAnimeList, AniList, Bangumi (CN), AniDB, Filmarks (JP), Shikimori, and MangaDex, then applies sequel-funnel adjustment, Empirical Bayes shrinkage, and blind 5D LLM review scoring (Qwen + Gemini, with reference scores omitted from prompts).

  A few things that stood out in the data:
  - Sorting MAL reviews by "suggested" instead of "newest" widens deviation vs the actual score (std drops 17.8% on anime and 32.2% on manga/novels with chronological sorting).
  - Anime and reading scores trend in opposite directions from the 1990s to the 2020s. Anime averages climbed on AniList (+1.47) and Bangumi (+0.32), while Reading averages dropped on AniList (-0.32) and Bangumi (-1.16).
  - On 60 matched reading titles (12 per format), Chinese Bangumi reviews scored 0.555 points harsher than MAL/AniList reviews on the same works (naive unpaired comparison looked like -1.02 due to catalog mix). Kruskal-Wallis across the 5 formats: H=2.12, p=0.714.

  The /en/developers/ page has a lazy-loaded DuckDB-WASM sandbox that runs SQL directly against catalog.parquet (3,835 x 56) and reading.parquet (1,024 x 47) in the browser (the engine only loads when you click the button).

  Pre-season Winter and Spring 2027 forecasts are frozen with SHA-256 hashes ahead of the Jan 15 season start so I can score them out-of-time later.

  Limitations: older titles naturally have sparser coverage on Filmarks/Bangumi (missing platforms stay missing; intervals widen instead of imputing). A few automated matches can still slip through. Happy to hear feedback on the methodology or UI.

  Source (MIT) & CC-BY-4.0 dataset (20 files, Parquet/CSV/JSON): https://github.com/ArtemChik103/animetop
  ```

---

## 7. Reddit (`r/anime`, `r/dataisbeautiful`)

### Вариант для `r/anime` (текстовый пост + 1–2 графика)
- **Title:** `I compared 3,835 anime across MAL, AniList, Bangumi, AniDB, and Filmarks — sequel hype, 1960s-2020s inflation, and the 2026 top 3`
- **Body:**
  ```text
  I got tired of MAL rankings rewarding sequels and recency hype, so I spent 2026 building a static site (no ads, no backend) that compares scores from 5 anime sites (MAL, AniList, Bangumi, AniDB, Filmarks) plus a separate Reading tab for 1,024 manga/LN/manhwa/manhua/web novels.

  I also ran two LLMs (Qwen and Gemini) on real reviews without showing them the score, so they grade plot, animation, sound, characters, and pacing blind.

  Quick highlights:
  - 2026 top 3 after adjusting for sequel bias: Journal with Witch (8.64 vs 8.70 MAL), False Memory (8.56 vs 8.71), Re:ZERO S4 (8.55 vs 9.04).
  - Biggest drops vs raw MAL in 2026: Steel Ball Run (8.29 vs 9.00), JJK S3 (7.87 vs 8.57), Frieren S2 (8.19 vs 8.83).
  - Decade inflation is huge on MAL (6.44 avg in the 1960s vs 7.97 in the 2020s) and AniList (6.09 vs 8.09). Filmarks barely moved (7.76 vs 7.91 on a 10-point scale).
  - MAL's default "suggested" review tab amplifies extreme takes compared to "newest" (dispersion drops 17.8% on anime and 32.2% on manga/novels).
  - Most culturally split notable titles (25k+ members): East likes Fullmetal Alchemist: Brotherhood 4-Koma Theater much more (+1.87), West likes Gintama: THE VERY FINAL much more (-1.87). No Game, No Life has the highest combined disagreement score.

  Site: https://artemchik103.github.io/animetop/en/
  2026 recap: https://artemchik103.github.io/animetop/en/retro-2026/
  Charts, SQL sandbox, and CC-BY-4.0 dataset: https://github.com/ArtemChik103/animetop

  If you spot a title with a weird studio, match, or score, let me know and I will fix it.
  ```

### Вариант для `r/dataisbeautiful` (`[OC]`)
- **Title:** `[OC] Score inflation vs deflation across 3,835 anime and 1,024 manga/novels on 7 rating platforms (1960–2026)`
- **Image:** загрузить `docs/release_v140/06_decade_inflation.png` или `12_most_divisive_1960_2026.png`
- **Source comment (обязательно на r/dataisbeautiful!):**
  ```text
  Source: Observed ratings collected from MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex (no imputed scores for missing platforms).
  Tools: Python (NumPy, SciPy, Pillow, PyArrow), DuckDB-WASM for interactive querying, Astro + Svelte 5 for the static dashboard.
  Full dataset (CSV/Parquet, CC-BY-4.0) and code: https://github.com/ArtemChik103/animetop
  Live chart and SQL sandbox: https://artemchik103.github.io/animetop/en/insights/
  ```

---

## 8. Dev.to (короткий технический пост)

- **Title:** `Running DuckDB-WASM over 4,800+ Anime and Manga Rows on GitHub Pages (0 KB Initial Cost)`
- **Tags:** `webdev`, `duckdb`, `svelte`, `opensource`
- **Body (каркас):**
  ```markdown
  AnimeTop is a static Astro + Svelte 5 site hosted on GitHub Pages with no backend. It tracks 3,835 anime (1960–2026) and 1,024 reading entries across 7 rating sites.

  Users wanted to run ad-hoc filters, joins, and group-bys beyond the preset buttons. Shipping a database server was out of scope, and bundling DuckDB-WASM eagerly would hurt load time.

  Instead, `DuckDbSandbox.svelte` on `/en/developers/` loads `@duckdb/duckdb-wasm@1.29.0` via dynamic `import()` from jsDelivr only after a user clicks "Load SQL Engine". Once initialized, it fetches `catalog.parquet` (3,835 x 56) and `reading.parquet` (1,024 x 47) from the same origin, registers them with `db.registerFileBuffer()`, and creates `anime` and `reading` SQL views.

  Using `registerFileBuffer` instead of HTTP range requests avoids server quirks on local previews and static hosts. Both files together are around 1 MB, so queries execute in 14–32 ms on a regular laptop.

  Initial page size stayed lean (`developers/index.html` is 80 KB, main dashboard chunks stayed under 112 KB, Lighthouse Desktop 100/100/100/100).

  Try it: https://artemchik103.github.io/animetop/en/developers/
  Code: https://github.com/ArtemChik103/animetop/blob/master/src/components/DuckDbSandbox.svelte
  ```

---

## Чеклист перед нажатием «Опубликовать»

- [ ] Заменён/добавлен DOI с Zenodo в `CITATION.cff` и README (после реальной публикации).
- [ ] Проверен Dataset Viewer на Hugging Face (`anime_catalog` и `reading_catalog`).
- [ ] Загружены ZIP `v2.18.0` в Chrome Web Store, Firefox AMO и Edge Add-ons.
- [ ] Выложен юзерскрипт на Greasy Fork.
- [ ] Опубликован пост на Habr/DTF и проверено, что все картинки подгрузились.
- [ ] Опубликован Show HN и первый комментарий к нему.
- [ ] Опубликован пост на `r/anime` (и при желании `[OC]` на `r/dataisbeautiful`).
