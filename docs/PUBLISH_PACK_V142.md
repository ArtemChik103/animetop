# Publish Pack v1.42 — Ready-to-Paste Posts (Habr / Reddit `r/anime` / Telegram)

Attach the 4 verified 1200×675 PNG charts from `docs/release_v140/`:
1. `01_mal_sort_bias.png` — `sort=suggested` vs `sort=newest` dumbbell (`−17.8%` / `−32.2%`)
2. `02_absa_3m_arbitration.png` — 3-Model Blind Arbitration (`Gemini 177 vs Qwen 127`)
3. `03_reading_vs_anime_z.png` — Cross-Corpus Scale Trap (`ρ: 0.174 → 0.337`)
4. `04_dispute_odds_ratios.png` — Fisher Exact Forest Plot (`Horror OR=1.88 ★`, `2020s OR=1.48 ★`)

---

## 1. Telegram (короткий пост)

Закончили аудит **3 835 аниме (1960–2026)** и **1 019 манг/ранобэ/манхв** против перекосов MyAnimeList (**Honest CQI v1.42**).

Главные цифры, которые воспроизводятся из открытого репозитория:
- Смещение витрины MAL (`sort=suggested` vs `sort=newest`): **`−17.8%` `std`** на `892` аниме (*FLCL*: `5.70 → 7.85`) и **`−32.2%`** на `155` тайтлах манги/манхвы (*Berserk*: `6.15 → 8.45`, *Solo Leveling*: `4.35 → 6.15`).
- Слепой арбитраж **3-й LLM (`gpt-oss-120b`)** на `306` спорах `|Qwen − Gemini| > 1.5`: ближе к арбитру **Gemini `177` vs Qwen `127`**. Против тона отзывов (`rev_adj`) `3M` бьёт `2M` на **современных и жанровых** спорных срезах (`ALL: 0.044 → 0.146`, `2020s: 0.119 → 0.263`, `Ecchi: −0.345 → +0.134`, `Horror: 0.123 → 0.220`), но на классике `Pre-2010` (`0.161 vs 0.106`) и против восточных оценок (`east_z`: `0.395 vs 0.223`) побеждает **`2M mean`**.
- Какие жанры реально ссорят модели (Fisher exact, база `8.44%`): **`Horror 14.1% (OR=1.88 ★)`**, **`Ecchi 12.8% (OR=1.67 ★)`**, **`Mecha 11.3% ★`**, **`2020s 11.1% (OR=1.48 ★)`**. А `Comedy` (`7.5%`) — ниже среднего!
- Переход от сырого MAL к `Curator` меняет **48% Топ-100** (`MAL Raw` пересечение `52%`, `ρ=0.78`).

Демо + мини-квиз «Угадай, с кем согласилась `gpt-oss-120b`»: https://artemchik103.github.io/animetop/lab/#guess-who-agreed

---

## 2. Reddit `r/anime` (Markdown)

**Title:** [OC] I audited 3,835 anime & 1,019 manga/LN/manhwa against MyAnimeList's review sort bias, ran 3-model blind LLM arbitration on 306 disputes, and pre-registered 2027 forecasts (open CSV/Parquet + browser extension)

I built **AnimeTop Honest CQI** — an open, reproducible cross-platform audit combining MAL, AniList, Bangumi, AniDB, Filmarks, and Shikimori (`9,028` unified candidates, `0` Unknown studios, `2,002` high-confidence anime).

Four findings that genuinely surprised me:

| Finding | Sample | Key Result |
| --- | ---: | --- |
| **MAL `sort=suggested` bias (Anime)** | 892 capped | Switching to `sort=newest` cut dispersion vs MAL by **−17.8%** (*FLCL* `5.70 → 7.85`, *Toradora!* `5.80 → 7.25`) |
| **MAL `sort=suggested` bias (Manga/Manhwa)** | 155 capped | Dispersion fell **−32.2%** (*Berserk* `6.15 → 8.45`, *Solo Leveling* `4.35 → 6.15`) |
| **Cross-corpus LLM scale trap** | 285 pairs | Raw LLM scores penalize anime vs source by **−1.157** (actual CQI Δ = **−0.182**). Within-corpus z-alignment doubles correlation (`ρ: 0.174 → 0.337`). |
| **3-Model blind arbitration (`gpt-oss-120b`)** | 306 (`\|Δ\|>1.5`) | Votes: **Gemini 177 vs Qwen 127**. `3M median` wins vs prose sentiment (`2020s: 0.119 → 0.263`, `Ecchi: −0.345 → +0.134`), while `2M mean` wins vs East scores (`0.395 vs 0.223`). |

And after normalizing dispute rates by catalog share (baseline `8.44%`): **Horror (`14.1%`, OR=1.88, p=0.010)**, **Ecchi (`12.8%`, OR=1.67)**, **Mecha (`11.3%`)**, and **2020s (`11.1%`, OR=1.48, p=0.008)** drive disagreements — **Comedy (`7.5%`)** is actually *below* average.

- **Interactive Dashboard & Lab:** https://artemchik103.github.io/animetop/
- **Guess-Who-Agreed Quiz:** https://artemchik103.github.io/animetop/lab/#guess-who-agreed
- **Pre-registered Winter 2027 Tracker (SHA-256 locked before airing):** https://artemchik103.github.io/animetop/winter-2027/
- **MV3 Extension / Userscript (`v2.13.0`) & Open Parquet/CSV:** https://artemchik103.github.io/animetop/developers/

---

## 3. Habr (каркас статьи)

Используй структуру и цифры из [RELEASE_POST_V140.md](RELEASE_POST_V140.md), добавив секцию **«5. Кто и почему ссорит LLM: Horror vs Comedy и компромисс 2M vs 3M»** с таблицей `absa_arbitration_slice_audit.json` и графиком `04_dispute_odds_ratios.png`.
