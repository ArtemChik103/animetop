# AnimeTop Honest CQI v1.51.0 — End-of-Year 2026 & Automated Dataset Releases

## English (Short Summary)
**AnimeTop v1.51.0** closes out 2026 with **100% Filmarks coverage check**, automated **GitHub Release dataset bundles**, and a decisive **`n = 60` Kruskal–Wallis audit**:
- **100% Filmarks Check + Bangumi `2020s` Backfill:** checked all `104` remaining uncached Filmarks titles (`Valid = 2,226/3,941`, active `2,072`, `92` OVA/Special URL duplicates dropped) and matched `+7` new Bangumi `2020s` titles (`3,330` cached, `3,164` active). Net: **`obs=2: 457 → 451`**, **`obs=5: 861`**, **`high: 2,002`**.
- **Frozen `2026 Final Snapshot`:** `retro_2026_final_snapshot.json` (`SHA-256: a6e6f0eb2540…`, `/api/v1/retro-2026-final.json`) locks the `year_2026` Top-10 and seasonal retrospective winners (`100` titles, avg CQI `7.931` vs MAL `8.068`).
- **Expanded Bangumi ZH Within-Title Audit (`n = 60`, `12/format`, uniform `Qwen + Gemini`):** within-title shift **`−0.555` (`95% CI [−0.780, −0.331]`)**, `ρ_vs_mal = 0.5626`, `ρ_vs_bgm = 0.6680`, `OOF MAE: 0.850 → 0.723 (shift) → 0.686 (affine)`, **Kruskal–Wallis `H = 2.1171, p = 0.7142`** (`GLOBAL_SHIFT_CONSISTENT`, `0/10` pairwise bootstrap CIs exclude zero).
- **Automated Open Dataset Releases:** `.github/workflows/release-dataset.yml` attaches `animetop-dataset-vX.Y.Z.tar.gz`, `SHA256SUMS`, and `datapackage.json` (`16` resources, `5.69 MB`, CC-BY-4.0) to every `v*` GitHub Release.
- **Hygiene & Refactor:** minified 5 pretty-printed caches in `data/` (`−2.07 MB` lossless), extracted `src/animetop/core/validation_diagnostics.py`.

## Русский (короткий пост)
**AnimeTop v1.51.0** подводит итог 2026 года и автоматизирует публикацию открытого датасета:
- **100% проверка Filmarks + Bangumi `2020s`:** пройдены все `104` оставшихся тайтла Filmarks (`Valid = 2 226/3 941`, активных `2 072`, `92` дубля отсечено) и добавлено `+7` матчей Bangumi `2020s` (`3 330` в кэше, `3 164` активных). Итог: **`obs=2: 457 → 451`**, **`obs=5: 861`**, **`high: 2 002`**.
- **Замороженный `2026 Final Snapshot`:** `retro_2026_final_snapshot.json` (`SHA-256: a6e6f0eb2540…`, `/api/v1/retro-2026-final.json`) фиксирует итоги года (`100` тайтлов, средний CQI `7.931` vs MAL `8.068`).
- **Расширенный тест Bangumi ZH (`n = 60`, `12/формат`, `60/60` `Qwen + Gemini`):** сдвиг **`−0.555 [−0.780, −0.331]`**, `ρ_vs_mal = 0.5626`, `ρ_vs_bgm = 0.6680`, `OOF MAE: 0.850 → 0.723 → 0.686`, **Kruskal–Wallis `H = 2.1171, p = 0.7142`** (`GLOBAL_SHIFT_CONSISTENT`, `0/10` попарных CI значимы).
- **Авто-релиз датасета:** `.github/workflows/release-dataset.yml` прикрепляет `animetop-dataset-vX.Y.Z.tar.gz`, `SHA256SUMS` и `datapackage.json` (`16` ресурсов, `5.69 MB`) к каждому тегу `v*`.
- **Гигиена и рефакторинг:** минифицированы 5 кэшей в `data/` (`−2.07 MB` без потерь), вынесен `validation_diagnostics.py` из `validation.py`.
