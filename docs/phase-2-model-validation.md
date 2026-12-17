# Phase 2 valuation model validation

## Results on 2025–26

The held-out cohort contains 301 player seasons that met Phase 1 eligibility. M1 estimates expected PER from annual salary as a percentage of the cap. M2 estimates annual salary as a percentage of the cap from same-season performance and role measures.

| Model selected in 2024–25 | Holdout MAE | Holdout RMSE | Holdout R² | Median baseline MAE |
|---|---:|---:|---:|---:|
| M1 linear salary-to-PER | 2.73 PER | 3.54 PER | 0.302 | 3.33 PER |
| M2 ridge with log-transformed salary target | 3.94 cap percentage points | 5.51 cap percentage points | 0.568 | 5.78 cap percentage points |

M2's holdout MAE was **$6.09 million**, with an RMSE of **$8.51 million**. Its errors vary substantially by pay tier. For the 18 players earning at least 25% of the cap, M2 underpredicted salary by **10.39 cap percentage points on average** and had a **10.86-point MAE**. This high-pay bias limits its use as a salary benchmark for expensive contracts.

| Actual salary share | Holdout n | M1 MAE in PER | M2 MAE in cap points | M2 actual minus estimate in cap points | M2 interval coverage |
|---|---:|---:|---:|---:|---:|
| Under 5% | 156 | 2.69 | 2.06 | −1.69 | 100% |
| 5% to under 15% | 92 | 3.03 | 4.02 | +1.85 | 100% |
| 15% to under 25% | 35 | 2.37 | 8.51 | +7.49 | 88.6% |
| 25% or more | 18 | 2.35 | 10.86 | +10.39 | 61.1% |

## Split and baselines

- Fit every candidate and its preprocessing on 2021–22 through 2023–24 only (886 rows).
- Split the 292 eligible 2024–25 players deterministically into 146 for selection by lowest MAE and 146 for interval calibration.
- Freeze model selection, model weights, and interval widths before scoring 2025–26. Test metrics for the alternatives provide context and do not change the model selection.
- The split is by season. A player can appear in earlier years and in the holdout. Player IDs and names identify rows and never enter either model.

M1 compared a training median, linear regression, and quadratic regression. The selected linear equation is approximately `Expected PER = 12.282 + 0.2842 × salary_cap_pct`. The quadratic had a slightly lower holdout MAE (2.72 vs. 2.73), but the linear model won on the designated selection split.

M2 compared a training median, a PER-only linear regression, ridge on the untransformed target, and ridge on `log1p(salary_cap_pct)`. Its inputs are PER, true shooting, usage, BPM, DBPM, win shares, minutes and points per game, starts per game played, and availability. The selected ridge uses training medians and standard deviations for preprocessing. Inverse-transformed output is bounded below by zero. Coefficients describe associations conditional on the other inputs. Correlated performance measures make individual coefficients unsuitable as estimates of causal impact.

## Uncertainty and agreement

The intervals use the finite-sample 90% absolute-error cutoff from the held-out 2024–25 calibration rows. The radius is 6.25 PER for M1 and 12.54 cap percentage points for M2. M2 clips the lower end at zero. Empirical 2025–26 coverage is 92.0% for M1 and 96.3% for M2 overall. The 61.1% high-salary coverage shows why overall coverage does not describe every tier.

An observation is flagged positive when PER exceeds the M1 upper bound or actual salary falls below the M2 lower bound. The reverse receives a negative flag. The models classified 268 holdout observations within both intervals. Both flagged the same direction on two observations. The other 31 observations were outside only one model's interval. This broad overlap reflects wide uncertainty intervals.

Among 195 players present in both 2024–25 and 2025–26, M1 retained the same classification for 179 and M2 did so for 189. Most repeated classifications were within-interval in both years. The 2024–25 classifications are descriptive because that season was used for selection and calibration.

## Intended use and limits

These are retrospective, same-season benchmarks for eligible players. M2 uses performance recorded during the salary season, so these results do not validate salary forecasts at signing. Contracts, roster roles, salary restrictions, injury-related selection, and mixed source coverage all affect interpretation. PER measures only part of a player's production. Salary shares from different seasons use each season's announced cap. No 2026–27 data was present in this five-season build.

The evaluation covers M1 and M2 and the contract-value comparison. Formal analyses of roster design, postseason effects, hidden contributions, and franchise payroll efficiency are separate research deliverables. Phase 1 exploratory outputs remain available for those questions.

## Reproduce

From the repository root with the Phase 1 outputs available:

```powershell
python -m pip install -r requirements-phase2.txt
python phase2.py
python -m unittest discover -s tests -p test_phase2.py -v
```

Use `python phase1.py --fetch` first if the data is missing. The Phase 2 input is `data/output/phase1/player_seasons.csv`. The evaluated input SHA-256 was `98b7c6e831d329a4cdd1396e8a90e603933eb13f0755a16bc597b787c7546b10`. Live data mirrors can change, so preserve the Phase 1 input for exact comparisons.

The local output directory `data/output/phase2/` contains:

| File | Contents |
|---|---|
| `evaluation.json` | Split sizes, source hash, candidate metrics, selected coefficients, tier diagnostics and agreement |
| `predictions.csv` | Validation and holdout predictions, residuals, intervals and classifications |
| `models.joblib` | Fitted models, preprocessing, feature lists and interval radii |

PR checks use generated data to verify that changes to holdout targets cannot influence the fitted predictions, selection, or calibration. The real-data metrics above come from the local Phase 1 exports. Raw data, player-level outputs, and fitted models stay in the ignored data directory.
