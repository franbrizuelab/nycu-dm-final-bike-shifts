# What changed after the first review

The anonymous paper has six pages of content followed by references. The initial decision rule, dates, test forecasts and daily actions remain fixed. All additional comparisons are exploratory. The criterion for reading the original paired interval is now explicit. Only the original comparison against the validation leader is primary.

## How to check each result

| Question | Where to read | Evidence |
| --- | --- | --- |
| Does a better forecast improve the chosen shift? | Abstract, Sections 1, 7.1 and 9 | [Daily decisions](results/daily.csv) and [paired gaps](results/paired_checks.csv). Changing 54 assignments covered 256 additional starts in total. A change costing the equivalent of five starts would cost 270. |
| How were the learning rate, rounds, leaf minimum and penalty checked? | Section 5.2 | [Fold scores](results/sensitivity_folds.csv). Change one setting at a time, keeping the original number of leaves in each fold. A larger leaf minimum is a candidate for a future trial. |
| Could future information have entered the inputs? | Section 6.1 | [Cutoff audit](results/cutoff_checks.csv). At every eligible date, add 10,000 to each count and replace weather at and after that date. The label must move by 20,000 for all 15 windows and all 15 input fields on that and earlier dates must stay unchanged. |
| Why both 90% and 80%? | Sections 6.2 and 7.1 | [Cutoff sensitivity](results/hit_thresholds.csv). The first defines success on one date. The second defines reliability across dates. Even at 95% of the daily peak, the day-type rule and the full model still pass in DC. |
| Which method is the baseline? | Sections 6.3 and 7 | [Design lock](results/design.json) and [fold scores](results/cv.csv). A is the raw model baseline. Day type is the pilot incumbent because it had the lowest mean validation regret among the rules and A. |
| Does the evidence support a coverage gain? | Table 2, Sections 7.1–7.2 | [All levels](results/test_levels.csv) and [paired comparisons](results/paired_checks.csv). Each contrast is first minus second. A positive regret difference means the second policy covered more starts. |
| How many input fields were used? | Figure 2, Sections 3.2 and 6.3, Table 4 | [Feature code](src/features.py) and [importance](results/importance.csv). A has seven calendar and four weather fields. C adds four history fields. B selects four of the 15 fields anew in each fit. The two extra rows in Table 4 are group shuffles. |
| What happened in another city? | Section 7.3 | [Seoul choices](results/seoul_daily.csv) and [paired differences](results/seoul_differences.csv). The local schedule and rolling profile both use complete prior days. September–November 2018 is the evaluation period. |
| Does the profile need a model? | Sections 7.2 and 8.1 | The paired profile comparisons and the comparison with B distinguish the value of history from the effect of fitting more inputs. B recovered all four history fields in four outer folds and the final refit. |
| Which bad predictions led to a bad shift? | Table 5 and Figure 3 | [Worst count errors](results/decision_cases.csv) have regrets of 0, 207 and 16. The worst choice lost 434 on August 25 and is a different event. |
| Did forecasting precipitation help? | Table 6 and Sections 8.2–8.3 | [Forecast times](results/forecast_join.csv), [inner tuning](results/weather_tuning.csv), [paired validation days](results/weather_daily.csv) and [effects](results/weather_effects.csv). The extension uses only DC development data. |
| Would an operator actually benefit? | Sections 1 and 9 | Test the proxy with timestamped contacts, abandoned calls, staffing premiums and a per-dollar comparison before making a scheduling change. No contact or wage data were observed. |

## Statistical details

The circular bootstrap uses 5,000 resamples of seven consecutive eligible dates, truncated to the sample length. Seed 1312 reproduces the published DC draw indices. A two-sided 95% interval for the paired mean difference that excludes zero indicates a difference at the nominal 5% level. Overlap of two separate intervals for levels is not the test. The five-fold Wilcoxon signed-rank calculation uses exact two-sided probabilities on sums of regret over equal-sized folds. Because training prefixes overlap, this is only a diagnostic. The small number of folds limits its power.

For DC test contrasts in `paired_checks.csv`, columns `cvmean` and `cvsd` refer to the five fold-level differences. The other three statistics summarize test-day differences. In `test_levels.csv` all columns describe levels. Hit rates in the data files are proportions. Table 2 converts them to percentages. The original `intervals.csv` uses a different convention, with C's own levels in row C and other methods minus C everywhere else.

For the weather check, the extra input is the average of the two hourly assignments of a six-hour probability. It is a forecast feature and cannot be interpreted as a two-hour precipitation probability. A separate inner search uses the original three leaf caps. The comparison uses all 350 forward validation dates, with actual weather used only after prediction. We resample the entire paired sequence before computing subgroup means. The observed 114 wet dates account for 114/350 × 13.09 = 4.26 of the estimated average gain of 4.66 starts. Confidence intervals condition on the fitted forecasts. Neither the analysis nor the inputs establish causality.

Seoul uses the same 15 windows, 28-day share and 14-day volume. We label Monday through Friday excluding local holidays as workdays. A date is usable only if all 16 service hours are operational. We withhold the last three months to keep the first nine months for estimating the local schedule. Only local day-type means and the rolling profile are compared. The Seoul comparison does not test transfer of fitted DC model weights.
