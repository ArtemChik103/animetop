# AnimeTop Honest CQI v1.53.0 (Ext v2.18.0) — Peak Coverage & +271 Bangumi Impact Science

## English (Short Summary)
**AnimeTop v1.53.0** reaches **`0` unknown studios**, cuts Anime `low`-confidence titles under `200`, drives Reading `2M ABSA` to **`98.6%`**, and quantifies the exact impact of `+271` real Bangumi ratings:
- **Anime Bangumi `2010s (+19) + 2000s (+24) = +43`:** cached `3,342 → 3,385`, active **`3,174 → 3,217`**, **`obs=2: 445 → 418 (−27)`**, **`high: 2,004`**, **`low: 204 → 190`**.
- **True `0` Unknown Studios:** patched 5 verified studios at the candidate source (`MAPPA`, `Toei Animation`, `Laftel`, `Shin-Ei Animation, Titan Industries`, `Studio LAN`) → `0` `"Unknown"` / `"Unknown Studio"` across both `catalog_index.json` and `year_2026.json`.
- **Reading MangaDex `+28` & `1M → 2M ABSA` `31/32`:** `with_mangadex: 590 → 618 / 1,024`, **`absa_active_models == 1: 32 → 1`**, **`2M: 834 → 865 / 877 (98.6%)`**, `axes: 2,564 → 2,627`, cross-corpus `ρ(z): 0.3168 → 0.3312`.
- **Reading Bangumi `+271` Impact Audit (`/api/v1/reading-bangumi-impact.json`):** `high: 620 → 759 (+22.4%)`, `low: 83 → 42 (−49.4%)`, global `ρ = 0.9793`, `manhwa (n=74): BGM−ref = −1.289, rank gain = −62.5`. `rev_adj` ablation (`n=400`) remains `KEEP_DIAGNOSTIC_ONLY`.
- **Extension `v2.18.0`, CI, Refactor & 2026 Articles:** chip updated to **`ZH +0.555` (`n=60 KW p=0.714`)**, balanced `5×2` popup with `2026 Summary`/`2026 JSON`, `refresh-data.yml` synced, `animeDetailData.ts` extracted (`−79` lines from `AnimeDetailPage.astro`), ready-to-publish RU+EN long-form article in `docs/PUBLISH_ARTICLE_2026_RU_EN.md`.

## Русский (короткий пост)
**AnimeTop v1.53.0** достигает **`0` неизвестных студий**, опускает `low`-доверие ниже `200`, доводит `2M ABSA` Reading до **`98.6%`** и измеряет эффект `+271` оценки Bangumi:
- **Anime Bangumi `2010s (+19) + 2000s (+24) = +43`:** в кэше `3 342 → 3 385`, активных **`3 174 → 3 217`**, **`obs=2: 445 → 418 (−27)`**, **`high: 2 004`**, **`low: 204 → 190`**.
- **Честные `0` `Unknown Studio`:** исправлены 5 студий прямо в исходных `data/candidates/` (`MAPPA`, `Toei Animation`, `Laftel`, `Shin-Ei Animation, Titan Industries`, `Studio LAN`).
- **Reading MangaDex `+28` и `1M → 2M ABSA` `31/32`:** `with_mangadex: 590 → 618 / 1 024`, **`absa_active_models == 1: 32 → 1`**, **`2M: 834 → 865 / 877 (98.6%)`**, `ρ(z): 0.3168 → 0.3312`.
- **Аудит `+271` Bangumi (`/api/v1/reading-bangumi-impact.json`):** `high: 620 → 759 (+22.4%)`, `low: 83 → 42 (−49.4%)`, `ρ = 0.9793`, `manhwa: −62.5` позиции; `rev_adj` ablation (`n=400`) — `KEEP_DIAGNOSTIC_ONLY`.
- **Ext `v2.18.0`, CI, рефакторинг и статьи:** чип **`ZH +0.555`**, popup `5×2`, синхронизирован `refresh-data.yml`, вынесен `animeDetailData.ts` (`−79` строк), готов RU+EN лонгрид `docs/PUBLISH_ARTICLE_2026_RU_EN.md`.
