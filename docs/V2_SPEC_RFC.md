# Honest CQI v2.0 — Technical Specification RFC

- **Status:** Draft RFC (shadow-only; **`v1.x` remains frozen** until Winter 2027 checkpoints conclude).
- **Date:** 2027-01-02 (`v1.78.0`).
- **Evidence base:** `v1.75.0`–`v1.78.0` controlled audits (`public/data/rev_adj_v2_shadow_age_gate.json`, `public/data/platform_composition_audit.json`, `public/data/studio_olm_lofo_audit.json`, `public/data/adaptation_gap_controlled.json`, `public/data/obs_gain_natural_experiment.json`, `public/data/v2_shadow_catalog_diff.json`).

## 1. Motivation
Three empirical findings from the frozen `v1.x` catalog justify a clean `v2.0` revision rather than ad-hoc patches inside `v1.x`:

1. **Recent-review drift horizon (`rev_adj`):** `sort=newest` MAL review sampling significantly hurts held-out East consensus (`z_east`) in the **`3–5y (2022–2024)`** window (`Δρ = −0.0176 [−0.0328, −0.0036]*`, `n=280`), crossing positive only at **`6–10y (2017–2021)`** (`+0.0018`, `n=472`).
2. **Platform composition asymmetry:** Adding platform presence flags on top of era, format, sequel, and audience controls raises `adj R²` from **`0.4067 → 0.5027`**. Presence of **`Bangumi`** shifts `CQI − MAL` by **`+0.3835`** (`p < 0.0001`), while **`Filmarks`** (`+0.0132`) and **`AniDB`** (`−0.0074`) stay near zero. Crucially, the **`era_2020s − pre2000`** shift itself does **not** attenuate (`−0.3826 → −0.3840`, `Δ = −0.0014`), proving the historical taste reversal is real — whereas missing `Bangumi` (`n=496`) introduces avoidable level bias (`WEST_ONLY` mean `−0.0616` vs `BGM` mean `+0.4504`).
3. **Cross-corpus observation imbalance:** Across `330` matched anime–source pairs, the raw `Anime CQI − Source CQI` gap (`−0.2103`) deepens to **`−0.3644`** after equalizing observed platform counts (`obs_eq`).

## 2. Proposed `v2.0` Changes (Shadow Tested)

### 2.1 Age-Gated Review Adjustment (`rev_adj_v2`)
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
