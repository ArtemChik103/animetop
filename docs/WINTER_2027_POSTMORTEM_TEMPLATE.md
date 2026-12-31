# Winter 2027 Forecast Postmortem Template

Fill this template after each checkpoint (`week2` around Jan 29, `week6` around Feb 26, `final` in Apr 2027). Do not edit any frozen SHA-256 baseline (`winter_2027_predictions_t0.json`, `winter_2027_predictions_v2_t0.json`, `spring_2027_predictions_t0.json`, `summer_2027_predictions_t0.json`, `adaptation_2027_predictions_t0.json`).

## 1. Checkpoint Integrity
- Checkpoint ID: `week2 | week6 | final`
- Snapshot date (UTC): `YYYY-MM-DD`
- Frozen `t0` SHA-256 verified: `[ ]` (`6d80d74db9ae...`)
- Frozen `v2_t0` SHA-256 verified: `[ ]` (`f2c1a427366e...`)
- Adaptation `t0` SHA-256 verified: `[ ]` (`8b7ebcced725...`)
- Sample matched (`n / 37` for `t0`, `n / 40` for `v2_t0`, `n / 12` for adaptation pairs):

## 2. Headline Head-to-Head Metrics
| Metric | `t0` (Baseline) | `v2_t0` (EB) | Winner |
| --- | ---: | ---: | --- |
| Spearman rho | | | |
| Kendall tau | | | |
| RMSE | | | |
| MAE | | | |
| Top-10 Hits | | | |
| Mean Bias (actual minus pred) | | | |

## 3. Largest Prediction Errors (Top-5 Over- and Under-Predictions)
| Title | Studio | `t0` | `v2_t0` | Actual CQI | Risk Tier | Root Cause Hypothesis |
| --- | --- | ---: | ---: | ---: | --- | --- |
| | | | | | | |

## 4. Calibration Changes for Summer 2027
- Did sequel pedigree over-predict weak productions (`sequel_watch`)? `[ ] Yes / [ ] No`
- Should `prior_mu0` (`7.96`) shift toward the recent seasonal mean? `[ ] Yes / [ ] No`
- Actionable change for `build_season_forecast_v3.py` (pre-registered before Summer 2027 airs):
