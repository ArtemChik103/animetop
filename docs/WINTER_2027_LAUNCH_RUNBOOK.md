# Winter 2027 Launch Runbook (`2027-01-04` → `2027-01-15` → End of Season)

Operational checklist for transitioning AnimeTop Honest CQI from the frozen pre-airing baselines into live Winter 2027 tracking and out-of-time evaluation.

## Frozen SHA-256 Baselines (NEVER MODIFY)
Verify before and after every weekly refresh with `python scripts/verify_winter_2027_readiness.py`:
- `public/data/winter_2027_predictions_t0.json` — `6d80d74db9ae…` (base pre-airing `t0`, 37 titles)
- `public/data/winter_2027_predictions_v2_t0.json` — `f2c1a427366e…` (studio/staff-enhanced `v2_t0`, 40 titles)
- `public/data/spring_2027_predictions_t0.json` — `a37f0104c35e…` (Spring 2027 `t0`, 40 titles)
- `public/data/adaptation_2027_predictions_t0.json` — `8b7ebcced725…` (12 source→anime adaptation pairs)

## Milestone Timeline

### 1. Monday `2027-01-04` — Final Pre-Season Cron Check
- Confirm `.github/workflows/refresh-data.yml` PR executes cleanly with `merge_reading_bangumi_scores.py`, `freeze_retro_2026_final.py`, and `build_year_2026_summary.py`.
- Confirm `winter_2027_live_snapshot.json` stays in dry-run mode (auto-switch date is `2027-01-08`).
- Confirm `adaptation_2027_eval_report.json` reports `status=pending_airing`, `hash_ok=True`.

### 2. Friday `2027-01-08` — Automatic Winter 2027 Switch
- `refresh-data.yml` automatically switches from `--dry-run` to live:
  - Runs `fetch_season_candidates.py --season WINTER --year 2027 --limit 120`
  - Runs `fetch_winter_2027_live.py` (writes first live snapshot)
- Verify on `/winter-2027/` and `/en/winter-2027/`:
  - Live Pulse banner shows live timestamp & rated count
  - `/winter-2027.ics` exports 4 valid calendar events
  - `/feed.xml` emits the Winter 2027 Live Pulse entry

### 3. Friday `2027-01-15` — Official Season Start (`v2_t0` Lock)
- After `2027-01-15`, `refresh-data.yml` **stops rebuilding `build_winter_2027_v2.py`**, permanently locking `v2_t0`.
- Verify `verify_winter_2027_readiness.py` exits `0` with identical SHA-256 prefixes.

### 4. Week 2 / Mid-Season / Finale Checkpoints
- `evaluate_winter_2027_predictions.py --checkpoint auto` records paired RMSE, Spearman ρ, Kendall τ for `t0` vs `v2_t0`.
- `evaluate_adaptation_2027_predictions.py` transitions from `pending_airing` → live error metrics as pairs cross rating thresholds.
- Check `/feed.xml` emits `Winter 2027 Checkpoint DONE:` items upon milestone transitions.
- At season close, fill `docs/WINTER_2027_POSTMORTEM_TEMPLATE.md` with observed OOT metrics without editing any frozen `t0` JSON.

## Rollback / Safety Rules
- Never overwrite any `*_t0.json` file or disable `verify_winter_2027_readiness.py`.
- Keep all active caches minified JSON (and `reading_mal_reviews.json.gz`, `reading_reviews_anilist.json.gz` compressed).
- On HTTP `403/429`, stop external scrapers politely and preserve existing cached entries.
