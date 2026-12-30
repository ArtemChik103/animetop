# AnimeTop 2026 Year-End Retrospective — Ready-to-Publish Article Pack (RU + EN)

> Ready for **Habr / VC / DTF (RU)** and **Show HN / Reddit `r/anime` / Dev.to (EN)**.
> Every figure comes strictly from observed platforms (MAL, AniList, Bangumi, AniDB, Filmarks, Shikimori, MangaDex) — **zero synthetic ratings or reviews**.
> Permanent CC-BY-4.0 dataset download: <https://github.com/ArtemChik103/animetop/releases/latest>

---

## Part 1 — English (Show HN / Reddit / Dev.to)

### Title
**I audited 3,835 anime (1960–2026) and 1,024 manga/novels across 7 platforms to separate hype from quality — here's what 2026 actually looked like**

### Body
Over 2026 I built **AnimeTop Honest CQI** — an open-source, zero-backend statistical audit and static dashboard covering **3,835 unique anime (83 collections, 1960–2026)** and **1,024 Reading Edition titles** (manga, light novels, manhwa, manhua, web novels).

Instead of trusting a single Western score (where recency bias, sequel survivorship, and front-page review selection distort rankings), Honest CQI calibrates real observed ratings across **MyAnimeList, AniList, Bangumi (CN), AniDB, Filmarks (JP), Shikimori, and MangaDex**, adds review retention, franchise funnel attrition, Empirical Bayes shrinkage, and **blind two-model 5D LLM-ABSA** (`Qwen` + `Gemini`, reference scores omitted from prompts).

#### 5 findings from the frozen 2026 audit
1. **Top 3 of 2026 after removing sequel hype:**
   - **#1 Journal with Witch** (`Honest CQI 8.638` vs `MAL 8.70`, `Δ −0.062`)
   - **#2 False Memory (2026)** (`8.560` vs `8.71`, `Δ −0.150`)
   - **#3 Re:ZERO Season 4** (`8.554` vs `9.04`, `Δ −0.486`, `East − West = −1.639`)
   - Biggest raw-MAL hype drops of 2026: **Steel Ball Run** (`8.291` vs `9.00`, `−0.709`), **Jujutsu Kaisen S3** (`7.872` vs `8.57`, `−0.698`), **Frieren S2** (`8.187` vs `8.83`, `−0.643`).
2. **MyAnimeList `sort=suggested` inflates review polarity:** comparing page-1 `sort=suggested` against chronological `sort=newest` cuts dispersion vs MAL score by **`17.8%` on anime** and **`32.2%` on manga/novels**.
3. **Decade rating inflation is real and huge:** MAL means climb from **`6.443` (1960s)** to **`7.969` (2020s)** (`+1.526` points; AniList `+1.991`), while Japanese **Filmarks** stays nearly flat (`7.76 → 7.91` scaled ×2) and Chinese **Bangumi** sits at `6.93` in the 2020s.
4. **Adding `+271` real Bangumi ratings to Reading Edition (`626 → 897 / 1,024`) cut low-confidence entries in half (`83 → 42`):** while global ranking remained highly stable (`ρ = 0.9793`), Chinese readers scored **manhwa** sharply lower than Western readers (`BGM − ref = −1.289`, mean rank shift **`−62.5`** places) and **light novels** (`−1.192`, `−16.1` places), vs **manga** (`−0.585`, `+10.9` places).
5. **Naive cross-set East–West shifts fool you — within-title calibration fixes it:** on Reading Bangumi ZH comments, the naive cross-set gap was **`−1.015`**, but a stratified **`n = 60` (12 per format)** within-title audit revealed **`45.3%` catalog composition bias** and a true ZH harshness shift of **`−0.555` (`95% CI [−0.780, −0.331]`)**. A Kruskal–Wallis test across all 5 formats shows the shift is consistent (**`H = 2.1171, p = 0.7142`**).

#### Pre-registered 2027 forecasts
Four SHA-256-locked pre-airing baselines (`winter_t0`, `winter_v2_t0`, `spring_t0`, `adaptation_2027_predictions_t0.json`) are already frozen ahead of Winter 2027 (`Jan 15, 2027`), so we can measure real out-of-time RMSE / Spearman / Kendall τ without hindsight editing.

- Live dashboard (EN): <https://artemchik103.github.io/animetop/en/>
- 2026 Year in Review: <https://artemchik103.github.io/animetop/en/retro-2026/>
- Open dataset (`.tar.gz` + Parquet/CSV + SHA-256, CC-BY-4.0): <https://github.com/ArtemChik103/animetop/releases/latest>
- Browser extension / userscript (`v2.18.0`) overlays Honest CQI directly on MAL, AniList, Bangumi, Shikimori, AniDB, Filmarks, MangaDex, RanobeDB, and NovelUpdates.
- Reproducibility notebook: `notebooks/reproduce_honest_cqi.ipynb` · Full code & tests: <https://github.com/ArtemChik103/animetop>

---

## Part 2 — Русский (Habr / VC / DTF)

### Заголовок
**Я проаудировал 3 835 аниме (1960–2026) и 1 024 манги/ранобэ по 7 платформам, чтобы отделить хайп от качества — вот реальные итоги 2026 года**

### Текст
За 2026 год я собрал открытую систему **AnimeTop Honest CQI** без бэкенда и без единой синтетической оценки: **3 835 уникальных аниме (`83` коллекции 1960–2026)** и **1 024 тайтла Reading Edition** (манга, ранобэ, манхва, маньхуа, веб-новеллы).

Вместо слепой веры в один западный балл MAL алгоритм калибрует реальные оценки с **MyAnimeList, AniList, Bangumi (CN), AniDB, Filmarks (JP), Shikimori и MangaDex**, учитывает удержание аудитории, отток на сиквелах, Empirical Bayes shrinkage и **слепой 2-модельный 5D LLM-ABSA** (`Qwen` + `Gemini`, без передачи оценки в промпт).

#### 5 главных находок по замороженному снимку 2026 года
1. **Тройка 2026 года после снятия накрутки сиквелов:**
   - **#1 Journal with Witch** (`Honest CQI 8.638` vs `MAL 8.70`, `Δ −0.062`)
   - **#2 False Memory (2026)** (`8.560` vs `8.71`, `Δ −0.150`)
   - **#3 Re:ZERO Season 4** (`8.554` vs `9.04`, `Δ −0.486`, разрыв `East − West = −1.639`)
   - Самые сильные коррекции «хайпа» MAL: **Steel Ball Run** (`8.291` vs `9.00`, `−0.709`), **Jujutsu Kaisen S3** (`7.872` vs `8.57`, `−0.698`), **Frieren S2** (`8.187` vs `8.83`, `−0.643`).
2. **Витрина рецензий MAL (`sort=suggested`) завышает полярность:** хронологический `sort=newest` снижает разброс отклонений от балла MAL на **`17.8%` для аниме** и на **`32.2%` для манги/ранобэ**.
3. **Инфляция оценок по десятилетиям огромна:** средний балл MAL вырос с **`6.443` (1960-е)** до **`7.969` (2020-е)** (`+1.526`; AniList `+1.991`), тогда как японский **Filmarks** почти ровный (`7.76 → 7.91` ×2), а китайский **Bangumi** в 2020-х держится на `6.93`.
4. **Добор `+271` реальной оценки Bangumi в Reading Edition (`626 → 897 / 1 024`) вдвое сократил `low`-доверие (`83 → 42`):** общий порядок почти не изменился (`ρ = 0.9793`), но китайские читатели заметно строже к **манхве** (`BGM − ref = −1.289`, средний сдвиг ранга **`−62.5`** позиции) и **ранобэ** (`−1.192`, `−16.1`), чем к **манге** (`−0.585`, `+10.9`).
5. **Ловушка наивного сравнения культур:** наивная разница Bangumi ZH vs MAL/AniList давала **`−1.015`**, но стратифицированный внутритайтловый аудит **`n = 60` (по 12 на формат)** показал, что **`45.3%`** — это эффект состава каталога, а истинная строгость ZH — **`−0.555` (`95% CI [−0.780, −0.331]`)**. Тест **Kruskal–Wallis** подтверждает однородность сдвига по всем 5 форматам (`H = 2.1171, p = 0.7142`).

#### Ссылки и воспроизводимость
- Живой дашборд: <https://artemchik103.github.io/animetop/> · Итоги 2026: <https://artemchik103.github.io/animetop/retro-2026/>
- Открытый датасет в 1 клик (`.tar.gz` + Parquet/CSV + SHA-256, CC-BY-4.0): <https://github.com/ArtemChik103/animetop/releases/latest>
- Расширение / юзерскрипт **`v2.18.0`** (overlay прямо на MAL, Shikimori, AniList, Bangumi, AniDB, Filmarks, MangaDex, RanobeDB, NovelUpdates)
- Замороженные SHA-256 прогнозы **Winter/Spring 2027** ждут старта сезона `15 января 2027`.
- Код, тесты и ноутбук `notebooks/reproduce_honest_cqi.ipynb`: <https://github.com/ArtemChik103/animetop>
