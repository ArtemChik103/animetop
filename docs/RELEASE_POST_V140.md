# AnimeTop Honest CQI v1.39/v1.40 — Case Study / Release Post Draft

> Ready-to-publish RU + EN drafts for Habr, Telegram, and `r/anime`.
> All statistics match committed repository reports (`public/data/*.json`, `data/winter_2027_eval_report.json`).
> Ready-to-attach 1200×675 PNG charts live in `docs/release_v140/`:
> - ![MAL Sort Bias](release_v140/01_mal_sort_bias.png)
> - ![3-Model Blind Arbitration](release_v140/02_absa_3m_arbitration.png)
> - ![Reading vs Anime Z-alignment](release_v140/03_reading_vs_anime_z.png)

---

## RU — Черновик для Habr / Telegram

**Заголовок:** Мы проверили 3 834 аниме и 1 019 манг/ранобэ против смещения витрины MyAnimeList — вот что нашли (Honest CQI v1.40)

**Лид:**
Почти все топы аниме слепо доверяют среднему баллу MyAnimeList. Но у этой оценки есть три системные проблемы: перекос витрины отзывов `sort=suggested`, расхождение между западной и восточной аудиториями (Bangumi / AniDB / Filmarks) и несопоставимость шкал между первоисточником (манга/ранобэ) и экранизацией.

**Ключевые цифры, которые воспроизводятся из открытого репозитория:**
1. **Смещение витрины MAL (`sort=suggested` vs `sort=newest`):**
   - На **892 аниме** (`==20` отзывов на оба среза): переход к `sort=newest` снизил разброс `std` относительно MAL на **−17.8%** (`0.7836 → 0.6438`), число выбросов `|Δ| > 1.0` упало со `173` до `132` (*FLCL*: `5.70 → 7.85`, *Toradora!*: `5.80 → 7.25`, *Frieren*: `6.40 → 7.45`).
   - На **Reading Edition (155 манг/ранобэ/манхв)**: эффект ещё сильнее — **−32.2%** `std` (`0.9069 → 0.6151`, *Berserk*: `6.15 → 8.45`, *Solo Leveling*: `4.35 → 6.15`, *Vinland Saga*: `7.30 → 9.05`).
2. **Слепой арбитраж 3-й моделью (`openai/gpt-oss-120b`) на 306 спорах `|Qwen − Gemini| > 1.5`:**
   - В голосовании ближе к истине: **Gemini 177 vs Qwen 127** (`2` ничьи).
   - На тех же спорах против `rev_adj`: `Gemini +0.1615`, `gpt-oss-120b +0.1488`, `Qwen −0.0733`.
   - Против восточной оси `east_z (n=288)`: **среднее 2 моделей (`+0.3947`)** бьёт медиану 3 моделей (`+0.3270`) и самого арбитра (`+0.0752`).
   - Свип весов `w_G · Gemini + (1 − w_G) · Qwen` по всему каталогу подтвердил: **оставляем честные 50/50** (`KEEP_BALANCED_50_50`), не подгоняясь под утечку MAL.
3. **Кросс-корпусная ловушка Reading vs Anime (`n=285` пар):**
   - Сырые LLM-оценки у экранизаций в среднем на **−1.157 балла** ниже, чем у манги/ранобэ, хотя реальный разрыв CQI составляет лишь **−0.182** (`−0.975` — чистый масштабный сдвиг).
   - После z-выравнивания внутри каждого корпуса корреляция с реальной `Adaptation Δ` удваивается: **`ρ(raw) = 0.1738 → ρ(z) = 0.3370`**.
4. **Conformal-коридоры надёжности и безопасная сортировка `LCB −90%`:**
   - Параметрический `ci_95` отражает только шум выборки голосов, тогда как 5-fold OOF split-conformal интервалы дают реальные ~**90%** и ~**95%** покрытия с EB-сглаживанием для малого тира `low`.
5. **Пререгистрированный эксперимент Winter 2027 & Spring 2027:**
   - Прогнозы **Winter 2027** (`t0` и `v2_t0`) и **Spring 2027** (`40` тайтлов) заморожены по `SHA-256` до старта эфира; чекпоинты `week2 / week6 / final` открыты через `/winter-2027/`, `.ics`-календарь и RSS.

**Ссылки:**
- Демо: `https://artemchik103.github.io/animetop/`
- Методология + мини-квиз `Spot the Bias`: `/methodology/`
- Открытые CSV/Parquet и API v1: `/developers/`
- Воспроизводимый ноутбук: `notebooks/reproduce_honest_cqi.ipynb`

---

## EN — Draft for `r/anime` / Technical Blog

**Title:** We audited 3,834 anime & 1,019 manga/LN/manhwa titles against MyAnimeList's review sort bias — open dataset, 3-model LLM arbitration & pre-registered 2027 forecasts (Honest CQI v1.40)

**TL;DR:**
- **Dataset:** `3,834` unique anime across `83` collections (`1960–2026`, `3,628` dual-model ABSA in catalog / `3,749` cached, `0` Unknown studios), + `1,019` Reading Edition titles (`manga`, `light_novel`, `manhwa`, `manhua`, `web_novel`, `998/1,019 = 97.9%` verified authors), backed by MAL, AniList, Bangumi, AniDB, Filmarks, and Shikimori.
- **Asset slimming:** `dist/og/` `250.6 → 172.4 MB` (`960×504 q=52`), `dist/posters/` `168.6 → 80.2 MB` (`w≤320 q=72`), HTML `.ad-*` slimming `−22.1 MB`, total `dist/` `~841 → 669.4 MB`, plus `214.7 MiB` raw review JSON/CSV slimmed locally (`.gz` only).
- **Ranking sensitivity (Top-100 vs `Curator`):** `LCB −90%`: **`96%`** (`ρ=0.9961`), `Critics`: **`89%`**, `Hall of Fame`: **`75%`**, `Reviews-First`: **`72%`**, **`MAL Raw`: `52%`** (`ρ=0.7816` — 48% of the Top-100 changes).
- **MAL `sort=suggested` bias is real (and even worse for manga):** Switching from `sort=suggested` to `sort=newest` cut review-vs-MAL dispersion (`std`) by **−17.8%** across `892` capped anime (*FLCL*: `5.70 → 7.85`, *Toradora!*: `5.80 → 7.25`, *Frieren*: `6.40 → 7.45`) and by **−32.2%** across `155` capped Reading titles (*Berserk*: `6.15 → 8.45`, *Solo Leveling*: `4.35 → 6.15`, *Vinland Saga*: `7.30 → 9.05`).
- **3-Model Blind Arbitration (`openai/gpt-oss-120b`) on `306` disputes (`|Qwen − Gemini| > 1.5`):** Tie-break votes leaned **Gemini 177 vs Qwen 127** (`2` ties), and vs `rev_adj` Gemini (`+0.1615`) & the arbiter (`+0.1488`) beat Qwen (`−0.0733`), yet **2-model mean (`+0.3947`)** still beat 3-model median (`+0.3270`) vs `east_z (n=288)`. Full-corpus weight sweep says **`KEEP_BALANCED_50_50`**.
- **Cross-Corpus Scale Trap (`n=285` source→anime pairs):** Raw LLM scores penalize anime adaptations by **−1.157** points while real CQI delta is **−0.182**. Aligning z-scores inside each corpus nearly doubles correlation with actual `Adaptation Δ`: **`ρ = 0.1738 → 0.3370`**. (Interactive `Raw CQI ↔ Z-aligned` scatter live on `/reading/`.)
- **Pre-Registered 2027 Forecasts:** Winter 2027 (`t0` vs `v2_t0`) and Spring 2027 (`40` titles) are SHA-256 locked before airing, with automated `week2 / week6 / final` checkpoints, `.ics` export, and non-destructive studio audits (`CONNECT*`, `Atra*`).
- **Zero-paywall reproducibility:** Open CSV/Parquet tables, static JSON API v1, interactive `Spot the Bias` quiz, MV3 browser extension + userscript `v2.12.0`, and `notebooks/reproduce_honest_cqi.ipynb`.
