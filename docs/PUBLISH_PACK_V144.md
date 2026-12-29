# Publish Pack v1.44 — Ready-to-Paste Posts (Habr / Reddit `r/anime` / Telegram)

Attach the **6 verified 1200×675 PNG charts** from `docs/release_v140/`:
1. `01_mal_sort_bias.png` — `sort=suggested` vs `sort=newest` dumbbell (`−17.8%` / `−32.2%`)
2. `02_absa_3m_arbitration.png` — 3-Model Blind Arbitration (`Gemini 179 vs Qwen 132`)
3. `03_reading_vs_anime_z.png` — Cross-Corpus Scale Trap (`ρ: 0.170 → 0.329`, `n=299` pairs)
4. `04_dispute_odds_ratios.png` — Fisher Exact Forest Plot (`Horror OR=1.88 *`, `2020s OR=1.48 *`)
5. `05_oof_routing_tradeoff.png` — 5-Fold OOF Regime Routing Trade-Off (`+0.0994 rev_adj` vs `−0.0933 east_z`)
6. `06_decade_inflation.png` — Cross-Era Score Audit 1960–2026 (`MAL +1.53` vs `Bangumi 6.93` in 2020s)

---

## 1. Telegram (короткий пост)

Опубликовали **AnimeTop Honest CQI v1.44** — открытый аудит **3 835 аниме (1960–2026)** и **1 019 манг/ранобэ/манхв** без синтетических данных и с проверенным UI/UX на десктопе и телефоне.

Главные цифры (все воспроизводятся в репозитории):
- **Инфляция оценок 1960–2026:** на `MAL` средний балл вырос на **`+1.53`** (`6.44 → 7.97`), на `AniList` — на **`+1.99`** (`6.09 → 8.08`), тогда как `Bangumi` в 2020-х остался на **`6.93`**. Honest CQI автоматически поднимает классику (`Δ +0.50..+0.59`) и остужает хайп 2020-х (`Δ −0.105`).
- **Смещение витрины MAL (`sort=suggested` vs `sort=newest`):** **`−17.8% std`** на `892` аниме (*FLCL*: `5.70 → 7.85`) и **`−32.2%`** на `155` тайтлах Reading (*Berserk*: `6.15 → 8.45`, *Solo Leveling*: `4.35 → 6.15`).
- **Слепой 3M-арбитраж (`gpt-oss-120b`, `n=313`):** **Gemini `179` vs Qwen `132`**. Честная 5-fold OOF проверка роутинга `Pre-2010 → 2M / 2010+ → 3M`: **`+0.0994 [+0.028, +0.173], P=0.994`** на `rev_adj`, но **`−0.0933 [−0.150, −0.033]`** на `east_z` — поэтому в основном каталоге честно оставлен `2M mean`.
- **Производительность:** `/reading/` сжат на **`−94.2%`** (`6.91 MB → 400 KB`), `/lab/` — на **`−77.7%`** (`1.88 MB → 420 KB`), добавлен `llms.txt` и расширение **`v2.14.0`** с офлайн-поиском.

Живой сайт: https://artemchik103.github.io/animetop/
Квиз «Кто ближе?»: https://artemchik103.github.io/animetop/lab/#guess-who-agreed
Предсезонный трекер Winter/Spring 2027: https://artemchik103.github.io/animetop/winter-2027/

---

## 2. Reddit `r/anime` (Markdown)

**Title:** [OC] I audited 3,835 anime (1960–2026) & 1,019 manga/LN/manhwa: +1.53 MAL recency inflation vs Bangumi, review sort bias (−17.8% / −32.2%), 3-model blind LLM arbitration, and pre-registered 2027 forecasts

**AnimeTop Honest CQI v1.44** is an open, reproducible cross-platform audit across MyAnimeList, AniList, Bangumi, AniDB, Filmarks, Shikimori, and MangaDex (`9,028` unified candidates, `0` Unknown studios, `2,002` high-confidence anime, open CSV/Parquet + `llms.txt` + MV3 extension `v2.14.0`).

| Finding | Sample | Key Result |
| --- | ---: | --- |
| **Cross-era inflation (1960s → 2020s)** | 3,835 anime | MAL **`6.44 → 7.97 (+1.53)`**, AniList **`6.09 → 8.08 (+1.99)`**, Bangumi 2020s **`6.93`**; Honest CQI shifts 1960s–90s **`+0.50..+0.59`**, 2020s **`−0.105`** |
| **MAL `sort=suggested` bias** | 892 anime / 155 reading | Chronological `sort=newest` cuts dispersion vs MAL by **`−17.8%`** (anime) and **`−32.2%`** (manga/manhwa) |
| **3-Model blind arbitration (`gpt-oss-120b`)** | 313 (`\|Δ\|>1.5`) | Votes: **Gemini 179 vs Qwen 132**. 5-fold OOF routing helps prose (**`+0.0994`**) but hurts East scores (**`−0.0933`**) → kept balanced `2M mean` |
| **Cross-corpus LLM scale trap** | 299 pairs | Raw LLM penalizes anime vs source by **`−1.121`** (actual CQI Δ **`−0.174`**); z-alignment nearly doubles correlation (`ρ: 0.170 → 0.329`) |

- **Live Dashboard:** https://artemchik103.github.io/animetop/en/
- **Open Lab & Quiz:** https://artemchik103.github.io/animetop/en/lab/#guess-who-agreed
- **Winter & Spring 2027 Pre-Registered Tracker:** https://artemchik103.github.io/animetop/en/winter-2027/
- **API v1, CSV/Parquet & Extension `v2.14.0`:** https://artemchik103.github.io/animetop/en/developers/
