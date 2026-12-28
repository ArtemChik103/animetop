# Winter 2027 Forecast Postmortem Template (→ Summer 2027)

Use this template after each checkpoint (`week2` ~ Jan 29, `week6` ~ Feb 26, `final` ~ Apr 2027) **without ever modifying** the frozen SHA-256 files (`data/winter_2027_predictions_t0.json`, `data/winter_2027_predictions_v2_t0.json`, `public/data/spring_2027_predictions_t0.json`).

## 1. Checkpoint Integrity
- Checkpoint ID: `week2 | week6 | final`
- Snapshot date (UTC): `YYYY-MM-DD`
- Frozen `t0` SHA-256 verified: `[ ]` (`6d80d74db9ae…`)
- Frozen `v2_t0` SHA-256 verified: `[ ]` (`f2c1a427366e…`)
- Sample matched (`n / 37` for `t0`, `n / 40` for `v2_t0`):

## 2. Headline Head-to-Head Metrics
| Metric | `t0` (Baseline) | `v2_t0` (EB) | Winner |
| --- | ---: | ---: | --- |
| Spearman ρ | | | |
| Kendall τ | | | |
| RMSE | | | |
| MAE | | | |
| Top-10 Hits | | | |
| Mean Bias (actual − pred) | | | |

## 3. Largest Prediction Errors (Top-5 Over- & Under-predictions)
| Title | Studio | `t0` | `v2_t0` | Actual CQI | Risk Tier | Root Cause Hypothesis |
| --- | --- | ---: | ---: | ---: | --- | --- |
| | | | | | | |

## 4. Calibration & Prior Adjustments for Summer 2027
- Did sequel pedigree over-predict weak productions (`sequel_watch`)? `[ ] Yes / [ ] No`
- Should `prior_mu0` (`7.96`) shift toward recent seasonal mean? `[ ] Yes / [ ] No`
- Did `Unknown`-studio titles regress toward `μ₀` cleanly or under-shoot?
- Actionable change for `build_season_forecast_v3.py` (pre-registered before Summer 2027 airing):
