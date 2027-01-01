# Winter 2027 Auto-Switch & Checkpoint Runbook

Current status (2027-01-02): **T−6 days** to auto-switch (`2027-01-08`), **T−13 days** to season start (`2027-01-15`).

## Frozen Baselines (NEVER MODIFY)
- `public/data/winter_2027_predictions_t0.json`
- `public/data/winter_2027_predictions_v2_t0.json`
- `public/data/spring_2027_predictions_t0.json`
- `public/data/summer_2027_predictions_t0.json`
- `public/data/adaptation_2027_predictions_t0.json`
- `public/data/retro_2026_final_snapshot.json`

## Pre-Flight Check (Any Day Before 2027-01-08)
```bash
python scripts/verify_winter_2027_readiness.py
python scripts/fetch_winter_2027_live.py --dry-run
python scripts/evaluate_adaptation_2027_predictions.py --dry-run
```

## Milestone 1: Auto-Switch (`2027-01-08`, via `.github/workflows/refresh-data.yml`)
1. Automated Monday cron / dispatch runs `fetch_season_candidates.py --season WINTER --year 2027 --limit 120` and `fetch_winter_2027_live.py`.
2. Rebuilds all collections plus `build_controlled_audits.py`, `build_v176_audits.py`, and `build_v177_audits.py`.
3. Confirm `winter_t0` / `winter_v2_t0` / `spring_t0` / `summer_t0` SHA-256 prefixes remain identical in `public/data/cron_health_digest.json`.

## Milestone 2: Season Start (`2027-01-15`) & Live Checkpoints (`T+7`, `T+30`)
```bash
python scripts/evaluate_winter_2027_predictions.py --checkpoint auto
python scripts/evaluate_adaptation_2027_predictions.py
python scripts/build_monday_cron_digest.py
```
Verify paired metrics (`Kendall τ`, `RMSE`, `v3_shadow` vs frozen `t0`) render cleanly on `/winter-2027/#adaptation-2027-t0`.
