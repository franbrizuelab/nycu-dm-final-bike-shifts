# Evidence for the revised paper

The anonymous paper has six pages of content followed by references. The initial decision rule, dates, test forecasts and daily actions remain fixed. All additional comparisons are exploratory. Only the original comparison against the validation leader is primary. See [the initial follow-up](FOLLOWUP.md) and [the December 19 plan](EXTENSION_PLAN.md) for the timing of the later analyses. No fresh result was used to revise the original estimator.

## How to check each result

| Question | Where to read | Evidence |
| --- | --- | --- |
| Does a better forecast improve the chosen shift? | Abstract, Sections 1, 7.1 and 9 | [Daily decisions](results/daily.csv) and [paired gaps](results/paired_checks.csv). Changing 54 assignments covered 256 additional starts in total. A change costing the equivalent of five starts would cost 270. |
| How did we check model choices fairly? | Sections 5.2 and 7.2 | [Inner scores](results/nested_candidates.csv) and [outer estimates](results/nested_evaluation.csv) include the leaf limits, all single changes to C, all feature budgets for B, and the 11-field comparison. |
| Did busy rental hours capture actual requests? | Abstract, Table 3 and Section 7.4 | [Hourly matches](results/fault_alignment.csv), [daily outcomes](results/fault_daily.csv), [counts](results/fault_levels.csv) and [paired differences](results/fault_gains.csv). Each schedule makes exactly the same choices as it did for rentals. |
| Does the result persist in later months? | Table 3 and Section 8.3 | [July–December windows](results/dc13_h2_windows.csv), [shift decisions](results/dc13_h2_daily.csv), [levels](results/dc13_h2_summary.csv) and [paired gains](results/dc13_h2_gains.csv). |
| Could future information have entered the inputs? | Section 6.1 | [Cutoff audit](results/cutoff_checks.csv). At every eligible date, add 10,000 to each count and replace weather at and after that date. The label must move by 20,000 for all 15 windows and all 15 input fields on that and earlier dates must stay unchanged. |
| Why both 90% and 80%? | Sections 6.2 and 7.1 | [Cutoff sensitivity](results/hit_thresholds.csv). The first defines success on one date. The second permits a miss on one date in five. Thirty backup minutes per miss and six minutes of average daily capacity are assumptions for the scenario. Even at 95% of the daily peak, the day-type rule and the full model still pass in DC. |
| Which method is the baseline? | Sections 6.3 and 7 | [Design lock](results/design.json) and [fold scores](results/cv.csv). A is the raw model baseline. Day type is the pilot incumbent because it had the lowest mean validation regret among the rules and A. |
| Does the evidence support a coverage gain? | Table 2, Sections 7.1–7.2 | [All levels](results/test_levels.csv) and [paired comparisons](results/paired_checks.csv). Each contrast is first minus second. A positive regret difference means the second policy covered more starts. |
| How many input fields were used? | Figure 2, Sections 3.2 and 6.3, Table 4 | [Feature code](src/features.py) and [importance](results/importance.csv). A has seven calendar and four weather fields. C adds four history fields. B selects four of the 15 fields anew in each fit. Table 4 combines the [training correlations](results/train_spearman.csv) with test permutation effects. The two extra rows are group shuffles. |
| What happened in another city? | Section 7.3 | [Seoul choices](results/seoul_daily.csv) and [paired differences](results/seoul_differences.csv). The local schedule and rolling profile both use complete prior days. September–November 2018 is the evaluation period. |
| Does the profile need a model? | Sections 7.2 and 8.1 | The paired profile comparisons and the comparison with B distinguish the value of history from the effect of fitting more inputs. B recovered all four history fields in four outer folds and the final refit. |
| Which bad predictions led to a bad shift? | Table 5 and Figure 3 | [Worst count errors](results/decision_cases.csv) have regrets of 0, 207 and 16. The worst choice lost 434 on August 25 and is a different event. |
| Did forecasting precipitation help? | Table 6 and Sections 8.2–8.3 | [Forecast times](results/forecast_join.csv), [inner tuning](results/weather_tuning.csv), [paired validation days](results/weather_daily.csv) and [effects](results/weather_effects.csv). That initial forecast extension uses only DC development data. The new 2013 replay is separate. |
| Would an operator actually benefit? | Sections 1, 7.4 and 9 | Seoul fault registrations test request timing for one service channel. [Competing hours](results/fault_rates.csv) show a [difference in reports per 1,000 rentals](results/fault_rate_gap.csv). DC contact volumes, staffing costs and operating benefits remain unknown. |

## Statistical details

The circular bootstrap uses 5,000 resamples of seven consecutive eligible dates, truncated to the sample length. Seed 1312 reproduces the published DC draw indices. A two-sided 95% interval for the paired mean difference that excludes zero indicates a difference at the nominal 5% level. Overlap of two separate intervals for levels is not the test. The five-fold Wilcoxon signed-rank calculation uses exact two-sided probabilities on sums of regret over equal-sized folds. Because training prefixes overlap, this is only a diagnostic. The small number of folds limits its power.

For DC test contrasts in `paired_checks.csv`, columns `cvmean` and `cvsd` refer to the five fold-level differences. The other three statistics summarize test-day differences. In `test_levels.csv` all columns describe levels. Table 2 shows validation hit rates as percentages and test hits as counts. The original `intervals.csv` uses a different convention, with C's own levels in row C and other methods minus C everywhere else.

For the weather check, the extra input is the average of the two hourly assignments of a six-hour probability. It is a forecast feature and cannot be interpreted as a two-hour precipitation probability. A separate inner search uses the original three leaf caps. The comparison uses all 350 forward validation dates, with actual weather used only after prediction. We resample the entire paired sequence before computing subgroup means. The observed 114 wet dates account for 114/350 × 13.09 = 4.26 of the estimated average gain of 4.66 starts. Confidence intervals condition on the fitted forecasts. Neither the analysis nor the inputs establish causality.

Seoul uses the same 15 windows, 28-day share and 14-day volume. We label Monday through Friday excluding local holidays as workdays. A date is usable only if all 16 service hours are operational. We withhold the last three months to keep the first nine months for estimating the local schedule. The original Seoul comparison used only local day-type means and the rolling profile. The extension adds a local refit with the original DC C settings. No fitted DC model weights cross cities.


## Earlier checks retained from December 17

### Original 2012 test, no new model scores

- [Paired gains](results/gains_vs_day.csv) compare each method with day type using the same 5,000 date resamples. The final column of Table 2 measures day-type regret minus row regret. Its first four rows are rules. Only C against day type is the locked primary test. The other intervals do not account for multiple comparisons. Some of the other methods were planned comparisons, while the expanded table of all gains was added later.
- The single test period has no test-fold standard deviation. The [six calendar-month gains](results/monthly_gain.csv) have sample SD 6.74. These values are descriptive, separate from the five validation folds. At 90% peak coverage and 90% reliability, only C qualifies **of the two policies in Section 7.1**. Other methods, including the profile, can also qualify.
- [Budget check](results/feature_budget.csv) varies the count of top-ranked inputs using only development dates. We kept B's chosen leaf limit in each fold and reranked on that training prefix. These are sensitivity checks conditional on tuning at four features. A fourth-fold outlier accounts for much of the two-feature loss.
- [Weather by date](results/context.csv) and [paired validation days](results/weather_daily.csv) have disjoint date keys. Codes 3 or 4 in any hour 06–21 define a wet date in both. The missing prior-evening weather rows affect August 28, 2011 and October 30, 2012. Both dates lack complete rental menus. The feature builder would carry forward the previous evening but neither affected row entered the fitted or scored sample.
- [Starts by unique and shared hours](results/competing_hours.csv) sum to 27,562 unique to C, 27,306 unique to day type and 200,200 shared. With the same expected contacts in shared hours, the break-even contact-rate ratio is 27,306 / 27,562. With uniform rates the break-even total cost ratio is 227,762 / 227,506. Both are point-estimate scenarios. They do not estimate wages or rates. The [New York data](data/citibike_2017.csv) yield a monthly Spearman coefficient of 0.774. Omitting any one month gives 0.724 to 0.907. This describes a different system's aggregate variation.

### Table 3 and post-score weather check

[Transfer code](src/transfer.py) writes [Seoul windows](results/seoul_windows.csv), [daily choices](results/seoul_extended.csv) and [paired gains](results/seoul_gains.csv). Comparing the newly reconstructed rules against the previously saved Seoul decisions is mandatory in the script. C uses four leaves with no additional tuning. Gains use reference minus alternative for regret and MAE, and alternative minus reference for hits. Positive always favors the alternative. Since the rules had been inspected, this transfer is exploratory.

The January–June DC comparison uses [2013 window scores](results/dc13_windows.csv), [daily actions](results/dc13_extended.csv) and [paired gains](results/dc13_gains.csv). C here denotes the adapted 15-input model using a common airport weather source on the original 516 training days and on replay. The prior 28 days of UCI counts bridge New Year. Only completed history enters subsequent predictions. The code matches the 7,740 training forecast assignments against the original development join before scoring. Both boosted arms use four leaves. Neither the original DC test period nor the 2013 outcomes enter the fit. The local analysis plan was written before retrieving the trip file and is not an external registration.

The [post-score window file](results/dc13_postscore.csv) records forecast minus observed counts so overprediction is positive. Table 5 instead gives actual minus forecast for individual original test cases. The [weather comparison](results/dc13_bias.csv) takes the mean overprediction among recorded precipitation windows and subtracts the mean for dry windows standardized to the same start-hour and work-status distribution. It recomputes weights within each seven-day block bootstrap sample. Holidays, seasonality and other unmeasured influences can remain. Weather events from this file are never predictors. Evening weather and prior forecasts are separate inputs.

The [additional tests](tests/test_followup.py) reconstruct actions, paired intervals, prior-evening readings, forecast alignment across daylight saving time, measured-hour labels, the weather contrast and proxy bounds from the saved files.


## December 19 checks

The plan in [EXTENSION_PLAN.md](EXTENSION_PLAN.md) preceded inspection of the second-half trip outcomes and acquisition of the Seoul fault workbook. Its original SHA-256 with LF endings is `494a5c54df1066c2c59c78b714eabc812d3d1f7ed76a3f77980905011e361bef`. This local file documents the intended analysis. Its hash alone does not establish an external timestamp. The Seoul rental rule results had already been seen before C was added. Their exploratory status remains unchanged.

### Fair comparison and timing

[The nested search](src/nested_review.py) fits 14 settings × 3 leaf caps × 3 inner folds × 5 training prefixes. It records all 630 scores. The 70 outer estimates use the cap selected inside each prefix for each setting. Filter `chosen` to get exactly four family winners per fold. First minimize inner regret, then prefer fewer leaves, then prefer the listed order with the default first. All ranking of B's inputs takes place within the current fit. Each validation interval uses the same 70 dates as the corresponding primary fold. The [earlier sensitivity](results/sensitivity_folds.csv) and [earlier feature-budget check](results/feature_budget.csv) reuse the original caps and are retained for comparison. Section 7.2 uses the new nested estimates.

| Training choice | Mean outer regret in missed starts per day | Fold SD |
| --- | ---: | ---: |
| A with seven calendar and four weather inputs | 46.06 | 7.65 |
| H11 with seven calendar and four history inputs | 41.65 | 5.33 |
| B with inner selection of 2, 4 or 8 inputs | 41.91 | 7.28 |
| C with inner selection of default or one change | 43.79 | 5.80 |

The paired mean difference between A and H11 is 4.41 with fold SD 10.58. This controls input count while changing which fields are available. Fold variability and overlapping fits limit the conclusion. These comparisons never select a new model for the primary test.

### Reports in staffed hours

[The Seoul audit](src/faults.py) uses only the previously saved choices, the UCI rental hours and the [derived counts](data/seoul_faults_hourly.csv). Daily report peaks are computed from the same 15 two-hour windows as rental peaks. The rank correlation is 0.814 across the 1,280 service hours. Removing the mean by local hour and work status from each series gives a descriptive residual rank correlation of 0.712. Hours on the same date can be dependent.

Day type and C shared 105 hours. They each covered 55 hours the other missed. Day type covered 645 reports during 93,201 starts in those hours, compared with 465 during 85,002 starts for C. In each paired block draw we recompute both ratios from the summed reports and starts. The gap, day type minus C, is 1.45 per 1,000 starts (95% interval 0.45 to 2.47). In `fault_gains.csv` the sign instead gives covered reports per day for the alternative minus day type. C covered 2.25 fewer (1.08 to 3.58 fewer). Counting every source row changes hit counts to 45, 34 and 26 for day type, profile and C. The threshold is 64. A report may be registered after the relevant rental and other service channels are missing.

### Transfer and error diagnosis

- [The later DC replay](src/later_period.py) verifies every earlier predictor against the saved method before scoring July–December. It evaluates the two rules, C, C plus the forecast, and that forecast model with a prior 14:00 precipitation indicator. The last two models give identical picks. The latest 184 dates remain separate from the earlier 181. The 80% minimum is 148 in the second half, compared with 145 in the first half.
- [Subgroups](results/replay_slices.csv) include all methods. The file records regret for C minus day type. The lower panel of Table 3 reverses that sign and the confidence limits so a positive number denotes additional rental starts covered by C. Weather groups use observed conditions only for diagnostics. The [tie analysis](results/ties.csv) checks whether C assigned its maximum to the rule's hour but selected an earlier hour. On 31 Seoul workdays this explains the move from 18:00 to 17:00. These ties account for a net 1,170 of the 8,199 additional missed starts. Other dates explain most of the shortfall.
- [December 24 hourly data](results/dec24.csv) give 52 starts at 17:00–19:00 and 259 at 11:00–13:00. UCI marks the date as a workday. [Executive Order 13633](https://www.govinfo.gov/content/pkg/DCPD-201200966/pdf/DCPD-201200966.pdf) was issued on December 21 with exceptions to the federal closure. The weather and closure could both have influenced travel. We left the original calendar input and predictions unchanged.

[Extension tests](tests/test_extension.py) reconstruct the inner winners, feature order, prior forecast assignments, shift choices, report peaks, rate differences, intervals and subgroup checks. Run `python -m unittest discover -s tests -v` from the repository root.
