# Honest CQI v2.0 — Technical Specification RFC (v1.2)

- **Status:** Draft RFC (shadow-only; **`v1.x` remains frozen** until Winter 2027 checkpoints conclude).
- **Date:** 2027-01-02 (`v1.83.0`, updated from `v1.82.0`).
- **Evidence base:** `v1.75.0`–`v1.83.0` controlled audits (`public/data/rev_adj_v2_shadow_age_gate.json`, `public/data/platform_composition_audit.json`, `public/data/studio_olm_lofo_audit.json`, `public/data/adaptation_gap_controlled.json`, `public/data/obs_gain_natural_experiment.json`, `public/data/v2_shadow_catalog_diff.json`, `public/data/rev_adj_newest_vs_suggested.json`, `public/data/review_sort_mechanics_v182.json`, `public/data/reading_absa_ceiling_v182.json`, `public/data/rev_adj_provenance_audit.json`).

## 1. Motivation
Four empirical findings from the frozen `v1.x` catalog justify a clean `v2.0` revision rather than ad-hoc patches inside `v1.x`:

1. **Recent-review drift horizon (`rev_adj`):** `sort=newest` MAL review sampling significantly hurts held-out East consensus (`z_east`) in the **`3–5y (2022–2024)`** window (`Δρ = −0.0176 [−0.0328, −0.0036]*`, `n=280`), crossing positive only at **`6–10y (2017–2021)`** (`+0.0018`, `n=472`).
2. **Why switching to `sort=suggested` does NOT fix `0–5y` drift (`v1.81–v1.82` live-HTML mechanics audit):** Across **`115` strictly apples-to-apples live MAL HTML pairs** (`mal_reviews_newest_cache.json.gz` vs `mal_reviews_suggested_cache.json.gz`, `149` keys, zero Jikan mixing, strictly disjoint usernames), **`sort=suggested` runs harsher than `sort=newest` in ALL 5 age buckets** (`newest − suggested`: `0–2y +0.699★`, `3–5y +0.600★`, `6–10y +0.245★`, `11–15y +0.526★`, `16+y +0.459★`). Its `≤4★` share **nearly doubles** everywhere (`12.5–13.5% → 21.2–25.8%`), score std rises in every bucket (`1.96–2.17 → 2.24–2.45`), and `helpful_count` jumps 16×–60× (`3–6 → 86–195`) — controversial critiques draw upvotes. Crucially, this also caught a **scraper-era confound** in the mixed `v1.81` plot (`rev_adj_newest_vs_suggested.json`): `11–16+y` looked negative (`−0.084★`, `−0.383★`) because legacy Jikan-era reviews were warmer than live `sort=suggested`. Still, live `newest − MAL` drops steepest on `0–5y` blockbusters (`−0.923★` to `−0.972★` vs `−0.534★` to `−0.668★` on `6–16+y`), e.g. *Solo Leveling* (`8.12 / 5.50 / 3.85`) and *Frieren S2* (`8.83 / 7.95 / 5.65`). **Design implication:** `v2.0` must **age-gate `rev_adj` itself** for `age < 6` rather than replacing `sort=newest` with `sort=suggested`.
3. **Platform composition asymmetry:** Adding platform presence flags on top of era, format, sequel, and audience controls raises `adj R²` from **`0.4089 → 0.5058`** (`v1.81+` catalog). Presence of **`Bangumi`** shifts `CQI − MAL` by **`+0.3894`** (`p < 0.0001`), while **`Filmarks`** (`+0.0144`) and **`AniDB`** (`−0.0105`) stay near zero. Crucially, the **`era_2020s − pre2000`** shift does **not** attenuate, proving the historical taste reversal is real — whereas missing `Bangumi` (`n=484`, `49` true unmatched after `v1.81` final sweep) introduces avoidable level bias (`WEST_ONLY` mean `−0.0616` vs `BGM` mean `+0.4504`).
4. **Cross-corpus observation imbalance:** Across `330` matched anime–source pairs, the raw `Anime CQI − Source CQI` gap (`−0.2103`) deepens to **`−0.3644`** after equalizing observed platform counts (`obs_eq`). By contrast, Reading Edition shows neither a platform-composition distortion (`adj R²: 0.3172 → 0.3202`) nor a recency reversal in MAL review sorts (flat `~−0.28★` across `6–16+y`, `n=138` disjoint pairs).

## 2. Proposed `v2.0` Changes (Shadow Tested)

### 2.1 Age-Gated Review Adjustment (`rev_adj_v2`) & Source-Provenance Control Matrix (`v1.83.0`)
In frozen `v1.x`, review provenance shifts steeply across eras (`public/data/rev_adj_provenance_audit.json`, `2,988` non-empty keys in `rev_source_map.json`):
- `<2000`: **`82.4%`** legacy Jikan (`supp_only`), **`0`** `newest_only`, `7.3%` `none`.
- `2000–2014`: **`53.5%`** `supp_only`, `575` `both`, `8` `newest_only`, `7.3%` `none`.
- `2015–2021`: **`31.0%`** `supp_only`, `213` `both`, `3` `newest_only`, `38.1%` `none`.
- `2022–2026`: **`9.9%`** `supp_only`, `38` `both`, **`54`** `newest_only` (`+25` live in `v1.83`), **`73.0%`** `none`.

On `97` triple-cached anime, mean review scores separate cleanly: **`live sort=newest 7.294★` > `legacy Jikan 7.000★` > `live sort=suggested 6.775★`** (`Jikan − suggested = +0.225★`). In Reading Edition (`24` live apples-to-apples pairs), `16+y` mega-classics show the exact same contrarian `sort=suggested` amplification (`newest − suggested = +0.817★*`, `≤4★: 8.1% → 19.0%`). Therefore `v2.0` must persist an explicit `rev_source` tag alongside every `rev_adj` value and gate `rev_adj` by release age:

| Source class | `v2.0` rule |
| :--- | :--- |
| `supp_only` (legacy Jikan) | Retain `1.0×` for `age ≥ 6`; audit/re-fetch if `age < 6` |
| `both_new_supp` | Use `newest` with `0.5×` gate when `age < 6`, `1.0×` otherwise |
| `newest_only` (live HTML) | Apply `half_under_6` (`0.5×` for `age < 6`, `1.0×` for `age ≥ 6`) |
| `none` (unreviewed) | `rev_adj = 0.0`, widened uncertainty pill (`Rev: None`) |

Replace uniform `1.0× rev_adj` with an age-dependent gate based on `age = ref_year - release_year`:
- **Primary candidate — `half_under_6`:** `w(age) = 0.5` for `age < 6`, `1.0` otherwise.
  - Effect vs frozen `v1.x`: **`ρ = 0.99956`**, **Top-100 churn = `1`**, `3–5y Δρ = +0.0125`, `2020s Δρ = +0.0049`, overall `Δρ = −0.0002` (noise-level).
- **Alternative — `ramp_4_7`:** `w(age) = clip((age - 4) / 3, 0, 1)`.
  - Effect vs frozen `v1.x`: **`ρ = 0.99853`**, **Top-100 churn = `2`**, `3–5y Δρ = +0.0185`, `2020s Δρ = +0.0069`, overall `Δρ = −0.0006`.

### 2.2 Platform-Composition Transparency & Optional Offset
- Do **not** impute missing Bangumi/Filmarks/AniDB scores (zero-synthetics rule holds permanently).
- Surface explicit **`eastern_combo`** tags (`BGM+FM+ADB`, `BGM+FM`, `BGM`, `WEST_ONLY`, etc.) and uncertainty widening whenever `has_bangumi == false`.
- Keep the exploratory `0.5×` centered composition offset (`half_plus_plat`, `ρ = 0.98776`, `churn = 1`) **shadow-only** until out-of-time validation on `Winter 2027` (`2027-01-15 → 2027-02-15`) confirms it reduces cross-cohort error rather than masking genuine regional preference.

### 2.3 Cross-Corpus Adaptation Reporting (`obs_eq`)
Report both raw `Anime − Source` and `obs`-equalized gaps side-by-side in `Reading Edition` and adaptation audits so titles with fewer observed anime/manga platforms are never misread as weaker adaptations.

## 3. Non-Changes & Guarantees
- **Studio premiums stay unadjusted:** `OLM` (`+0.235`, `winsorized +0.232`, ex-*Pokémon* `+0.211*`) and `TMS` (`−0.136*`) reflect genuine West–East preference gaps, not single-franchise glitches; `v2.0` must **never** add studio fixed-effect corrections.
- **Frozen `v1.x` baselines remain untouched:** `winter_2027_predictions_t0.json`, `winter_2027_predictions_v2_t0.json`, `spring_2027_predictions_t0.json`, `summer_2027_predictions_t0.json`, `adaptation_2027_predictions_t0.json`, and `retro_2026_final_snapshot.json`.

## 4. Promotion Gate (Earliest: Post-`Winter 2027 T+30`)
1. Complete `Winter 2027` `T+7` (`2027-01-22`) and `T+30` (`2027-02-14`) live evaluations against frozen `t0` / `v2_t0` / `adaptation_t0`.
2. Re-run `rev_adj_v2_shadow_age_gate.json` and `platform_composition_audit.json` on the live `2027` cohort.
3. Promote `half_under_6` (or `ramp_4_7`) only if `Δρ(3–5y) > 0` holds out-of-time with `overall Δρ >= -0.001` and `Top-100 churn <= 5`.
4. Keep `v1.x` reproducible via legacy preset / CLI flag (`--formula v1`).
