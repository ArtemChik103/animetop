# Winter 2027 Launch Runbook (Jan 4 to Season Close)

Operational checklist for switching AnimeTop Honest CQI from frozen pre-airing baselines to live Winter 2027 tracking and out-of-time evaluation.

## Frozen SHA-256 Baselines (Do Not Edit)
Run `python scripts/verify_winter_2027_readiness.py` before and after each weekly refresh:
- `public/data/winter_2027_predictions_t0.json`: `6d80d74db9ae...` (base pre-airing `t0`, 37 titles)
- `public/data/winter_2027_predictions_v2_t0.json`: `f2c1a427366e...` (studio/staff-enhanced `v2_t0`, 40 titles)
- `public/data/spring_2027_predictions_t0.json`: `a37f0104c35e...` (Spring 2027 `t0`, 40 titles)
- `public/data/summer_2027_predictions_t0.json`: `5f0aa79919ad...` (Summer 2027 `t0`, 16 titles)
- `public/data/adaptation_2027_predictions_t0.json`: `8b7ebcced725...` (12 source-to-anime adaptation pairs)

## Milestone Timeline

### 1. Monday `2027-01-04`: Final Pre-Season Cron Check
- Confirm `.github/workflows/refresh-data.yml` finishes cleanly with `merge_reading_bangumi_scores.py`, `freeze_retro_2026_final.py`, and `build_year_2026_summary.py`.
- Confirm `winter_2027_live_snapshot.json` stays in dry-run mode (auto-switch date is `2027-01-08`).
- Confirm `adaptation_2027_eval_report.json` reports `hash_ok=True`.

### 2. Friday `2027-01-08`: Automatic Winter 2027 Switch
- `refresh-data.yml` switches from `--dry-run` to live mode. It runs `fetch_season_candidates.py --season WINTER --year 2027 --limit 120` and `fetch_winter_2027_live.py`.
- Check `/winter-2027/` (EN) and `/ru/winter-2027/` (RU):
  - The Live Pulse banner shows the live timestamp and rated count.
  - `/winter-2027.ics` exports 4 valid calendar events.
  - `/feed.xml` emits the Winter 2027 Live Pulse entry.

### 3. Friday `2027-01-15`: Season Start (`v2_t0` Lock)
- After `2027-01-15`, `refresh-data.yml` stops running `build_winter_2027_v2.py` and locks `v2_t0`.
- Run `verify_winter_2027_readiness.py` and confirm exit code `0` with identical SHA-256 prefixes.

### 4. Week 2, Mid-Season, and Finale Checkpoints
- `evaluate_winter_2027_predictions.py --checkpoint auto` logs paired RMSE, Spearman rho, and Kendall tau for `t0` versus `v2_t0`.
- `evaluate_adaptation_2027_predictions.py` tracks live error metrics as pairs cross rating thresholds (`1/12` aired as of `2026-12-31`).
- Confirm `/feed.xml` emits `Winter 2027 Checkpoint DONE:` items on milestone transitions.
- At season close, fill `docs/WINTER_2027_POSTMORTEM_TEMPLATE.md` with observed OOT metrics. Leave all frozen `*_t0.json` files untouched.

## Safety Rules
- Never overwrite any `*_t0.json` file or disable `verify_winter_2027_readiness.py`.
- Keep active caches as minified JSON, and keep `reading_mal_reviews.json.gz` and `reading_reviews_anilist.json.gz` gzip-compressed.
- If a host returns HTTP `403` or `429`, stop external scraping and keep cached entries intact.
