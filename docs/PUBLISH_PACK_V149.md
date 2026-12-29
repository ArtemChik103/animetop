# AnimeTop Honest CQI v1.49.0 — Release Highlights

## English (Short Summary)
**AnimeTop v1.49.0** pushes Reading Edition blind 2-model ABSA coverage to **`877/1,024` (`85.6%`)** via strict Bangumi subject search backfill (**`+137/190`** unique `bgm_id`s, `0` HTTP 403/429, `+74` comment threads → **`113` Bangumi ZH ABSA** titles; `834` active 2M pairs, `ρ(Q,G) = 0.8609`, `MAE = 0.4355`, `323` source↔anime pairs) and answers a crucial methodological question with a **stratified `n = 40` within-title overlap audit** (`8` titles per category):
- Naive cross-set shift (`MAL/AL 8.215 vs BGM 7.102`): **`−1.113`**
- True **within-title shift** on the exact same 40 titles: **`−0.584` (`95% CI [−0.826, −0.332]`)** — `47.5%` of the naive gap was pure catalog composition (`manhua` share), `52.5%` is real ZH reviewer harshness.
- 5-fold out-of-fold MAE: **`0.802 (raw) → 0.646 (mean shift) → 0.626 (affine)`** (`APPLY_SHIFT_ALIGNMENT`).

Also shipped: Bangumi ZH & within-title audit card on `/lab/#bangumi-zh-audit`, `/api/v1/reading-bangumi-within-title.json`, subtle `ZH` chip on `/reading/`, lazy `reading_text.json` sidecar + compact `reading_lite.json` (`1,012.8 → 745.7 KB`), minified `data/reading_raw_cache.json` (`4.67 → 2.53 MB`), updated `DATASET_CARD.md` + `dist_dataset/` (`15` resources), weekly CI hooks in `refresh-data.yml`, and `AnimeDetailSections.astro` refactor.

## Русский (короткий пост)
В **AnimeTop v1.49.0** покрытие слепого 2-модельного ABSA в Reading Edition выросло до **`877/1 024` (`85.6%`)** (`miss_absa: 260 → 190 → 147`) за счёт строгого поискового добора Bangumi (`+137/190` уникальных `bgm_id`, `+74` новых тайтла с комментариями → **`113` Bangumi ZH ABSA**, `834` активных пар 2M, `ρ(Q,G) = 0.8609`, `MAE = 0.4355`, `323` пары «книга ↔ аниме»).

Главный научный результат — **внутритайтловый аудит на 40 общих тайтлах** (по 8 в каждой категории):
- Наивный межвыборочный сдвиг (`MAL/AL 8.215 vs BGM 7.102`): **`−1.113`**.
- Настоящий сдвиг **на одних и тех же тайтлах**: **`−0.584` (`95% CI [−0.826, −0.332]`)** — `47.5%` разрыва оказалось эффектом состава (`manhua`), а `52.5%` — реальной строгостью ZH-читателей.
- 5-fold OOF MAE: **`0.802 → 0.646 (mean_shift) → 0.626 (affine)`** (`APPLY_SHIFT_ALIGNMENT`).

Также: карточка Bangumi ZH в `/lab/#bangumi-zh-audit`, зеркало `/api/v1/reading-bangumi-within-title.json`, чип **`ZH`** в каталоге `/reading/`, вынесение `why_loved`/`why_loved_en` в ленивый `reading_text.json` (`reading_lite.json`: `1 012.8 → 745.7 KB`), минификация `data/reading_raw_cache.json` (`4.67 → 2.53 MB`), свежая `DATASET_CARD.md` + `dist_dataset/` (`15` ресурсов), хуки в `refresh-data.yml` и вынесение `AnimeDetailSections.astro`.
