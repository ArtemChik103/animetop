# AnimeTop Honest CQI v1.50.0 — Milestone Release

## English (Short Summary)
**AnimeTop v1.50.0** closes the `v1.49` Bangumi ZH heterogeneity gap and delivers a full pre-2027 reproducibility package:
- **113/113 Uniform `Qwen + Gemini` Bangumi ZH ABSA:** upgraded all `24/24` `gpt-oss-120b` fallback entries to real `gemini-3.5-flash-lite` (`0` leftover fallback providers). Bangumi ZH inter-model agreement jumped **`ρ(Q,G): 0.8267 → 0.8768 (+0.0501)`**, `MAE: 0.585 → 0.553`, naive shift `−1.113 → −1.015` (`42.5%` catalog composition bias vs `57.5%` true `−0.584 [−0.826, −0.332]` within-title shift).
- **Reading Edition Overall:** `877/1,024` ABSA (`834` active 2M pairs, **`ρ = 0.8622`**, **`MAE = 0.4335`**, `2,564` axes, **`324` source↔anime pairs**, **`721` MAL reactions** after `+21` new direct MAL reviews).
- **Non-Destructive `aspects_aligned (+0.584)` Layer:** exposed separately in `reading_catalog.json` and `reading_absa_gap_report.json` while keeping raw blind scores primary — empirically justified because across all `n = 877` titles, `ρ` vs `ref_score` is **`0.3841` raw vs `0.3394` shifted**!
- **Chart `09_bangumi_within_title_shift.png`**, **Notebook `v1.50`**, **Extension/Userscript `v2.17.0` (`ZH +0.584` pill, `SCHEMA_VERSION = 18`)**, **`+3` new 2026 Filmarks scores** (`2,220` valid cached, `2,066` active), **`catalog_lite.json` `3,346.8 → 3,233.6 KB` (`−113.2 KB` lossless)**, **`enricher_media.py` refactor**, **Winter 2027 dry-run OK** (`40` tracked, `12` adaptation pairs), and **`docs/ZENODO_HF_CHECKLIST.md`** (`dist_dataset/`: `15` resources, `5.68 MB`).

## Русский (короткий пост)
Юбилейный релиз **AnimeTop v1.50.0** закрывает неоднородность провайдеров в Bangumi ZH и готовит проект к старту **Winter 2027**:
- **113/113 однородных `Qwen + Gemini` в Bangumi ZH:** переоценены все `24/24` резервных слота (`gpt-oss-120b → gemini-3.5-flash-lite`, `0` остатка). Согласие выросло: **`ρ(Q,G): 0.8267 → 0.8768 (+0.0501)`**, `MAE: 0.585 → 0.553`, наивный сдвиг `−1.113 → −1.015` (`42.5%` — состав `manhua`, `57.5%` — реальный сдвиг `−0.584`).
- **Reading Edition:** `877/1 024` ABSA (`834` активных пар 2M, **`ρ = 0.8622`**, **`MAE = 0.4335`**, `2 564` осей, `324` пары `source ↔ anime`, `721` MAL-реакции после `+21` нового отзыва).
- **Неразрушающий слой `aspects_aligned (+0.584)`:** вынесен отдельно, сырые оценки остались основными — на всём пуле `n = 877` `ρ` к `ref_score` составляет **`0.3841` raw против `0.3394` после сдвига**.
- **Также:** график `09_bangumi_within_title_shift.png`, ноутбук `reproduce_honest_cqi.ipynb` под `v1.50`, расширение/юзерскрипт **`v2.17.0`** (`ZH +0.584`, `SCHEMA_VERSION = 18`), `+3` свежие 2026 Filmarks-оценки (`2 220` валидных в кэше, `2 066` активных), `catalog_lite.json` **`3 346.8 → 3 233.6 KB` (`−113.2 KB` lossless)**, рефакторинг `enricher_media.py`, сухой прогон Winter 2027 (`40` tracked, `12` адаптаций) и `docs/ZENODO_HF_CHECKLIST.md` (`dist_dataset/`: `15` ресурсов, `5.68 MB`).
