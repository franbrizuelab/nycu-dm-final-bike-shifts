# Evidence for the revised paper

The anonymous paper has six pages of content followed by references. The initial decision rule, dates, test forecasts and daily actions remain fixed. Other comparisons on the same holdout are descriptive. The 2014 evaluation uses a separate period. Only the original comparison against the validation leader is primary. See [the initial follow-up](FOLLOWUP.md) and [the December 19 plan](EXTENSION_PLAN.md) for the timing of the later analyses. No fresh result was used to revise the original estimator.

## How to check each result

| Question | Where to read | Evidence |
| --- | --- | --- |
| Does a better forecast improve the chosen shift? | Abstract, Sections 1, 7.1 and 9 | [Daily decisions](results/daily.csv) and [paired gaps](results/paired_checks.csv). Changing 54 assignments covered 256 additional starts in total. A change costing the equivalent of five starts would cost 270. |
| How did we check model choices fairly? | Sections 5.2 and 7.2 | [Inner scores](results/nested_candidates.csv) and [outer estimates](results/nested_evaluation.csv) include the leaf limits, all single changes to C, all feature budgets for B, and the 11-field comparison. |
| Did busy rental hours capture actual requests? | Table 5 and Section 7.4 | [Hourly matches](results/fault_alignment.csv), [daily outcomes](results/fault_daily.csv), [counts](results/fault_levels.csv) and [paired differences](results/fault_gains.csv). Each schedule makes exactly the same choices as it did for rentals. |
| Does the result persist in later months? | Section 8.3 and supporting files | [July–December windows](results/dc13_h2_windows.csv), [shift decisions](results/dc13_h2_daily.csv), [levels](results/dc13_h2_summary.csv) and [paired gains](results/dc13_h2_gains.csv). |
| Could future information have entered the inputs? | Section 6.1 | [Cutoff audit](results/cutoff_checks.csv). At every eligible date, add 10,000 to each count and replace weather at and after that date. The label must move by 20,000 for all 15 windows and all 15 input fields on that and earlier dates must stay unchanged. |
| Why both 90% and 80%? | Sections 6.2 and 7.1 | [Hit minima by sample](results/hit_minima.csv) and [earlier sensitivity tests](results/hit_thresholds.csv). The first threshold defines success on one date. The second permits a miss on one date in five. Thirty backup minutes per miss and six minutes of average daily capacity are assumptions for the scenario. Even at 95% of the daily peak, the day-type rule and the full model still pass in DC. |
| Which method is the baseline? | Sections 6.1, 6.3 and 7 | [Design lock](results/design.json) and [fold scores](results/cv.csv). A is the raw model baseline. Day type is the pilot incumbent because it had the lowest mean validation regret among the rules and A. |
| Does the evidence support a coverage gain? | Table 2, Sections 7.1–7.2 | [All levels](results/test_levels.csv) and [primary contrast](results/paired_checks.csv) and [adjusted comparisons](results/secondary_intervals.csv). Table 2 uses day type minus each method. Table 4 uses each reference minus C. A positive regret difference means the second policy covered more starts. |
| How many input fields were used? | Figure 2, Sections 3.2 and 6.3, Table 6 | [Feature code](src/features.py) and [permutation means](results/importance.csv). A has seven calendar and four weather fields. C adds four history fields. B selects four of the 15 fields anew in each fit. Table 6 combines the [training correlations](results/train_spearman.csv) with test permutation effects. The two extra rows are group shuffles. |
| What happened in another city? | Section 7.4 | [Seoul choices](results/seoul_daily.csv) and [paired differences](results/seoul_differences.csv). The local schedule and rolling profile both use complete prior days. September–November 2018 is the evaluation period. |
| Does the profile need a model? | Sections 7.2 and 8.1 | The paired profile comparisons and the comparison with B distinguish the value of history from the effect of fitting more inputs. B recovered all four history fields in four outer folds and the final refit. |
| Which bad predictions led to a bad shift? | Table 7 and Section 8.2 | [Worst count errors](results/decision_cases.csv) have regrets of 0, 207 and 16. The worst choice lost 434 on August 25 and is a different event. |
| Did forecasting precipitation help? | Sections 8.2–8.3 | [Forecast times](results/forecast_join.csv), [inner tuning](results/weather_tuning.csv), [paired validation days](results/weather_daily.csv) and [effects](results/weather_effects.csv). That initial forecast extension uses only DC development data. The new 2013 replay is separate. |
| Would an operator actually benefit? | Sections 1, 7.4 and 9 | Seoul fault registrations test request timing for one service channel. [Competing hours](results/fault_rates.csv) give a difference of 1.45 reports per 1,000 rentals. Its adjusted interval includes zero. DC contact volumes, staffing costs and operating benefits remain unknown. |

## December 21 evidence

### Which comparisons can support a decision?

The only primary comparison uses the originally locked C and day-type choices on 182 DC dates. The [2014 check](FOLLOWUP_2014.md) uses a new time period and an adapted weather source. We wrote its plan locally before obtaining the trips. We make no claim of independent public registration. The Seoul fault audit fixed the choices before collecting service reports, but the local booster was fitted after seeing the Seoul rental results. Other differences on previously inspected dates cannot establish a new held-out result.

| Paper location | Evidence | Interpretation |
| --- | --- | --- |
| Sections 1 and 3 | [January 2017 Citi Bike operating report](https://d21xlh2maitm24.cloudfront.net/nyc/January-2017-Citi-Bike-Monthly-Report.pdf?mtime=20170220122122#page=3) and [May 2016 Washington-area wage estimates](https://www.bls.gov/oes/2016/may/oes_47900.htm) | The 7,046 calls occurred in New York. The Washington metropolitan mean for occupation 43-4051 was $19.40 per hour. Two hours would cost $38.80 excluding benefits. Neither is a measurement of Capital Bikeshare's hourly staffing needs or payroll. The backup minutes are scenario assumptions. |
| Section 5.2 | [Forecast fitting and scoring](src/experiment.py) | Conditional on information at 22:00, the expected regret for any fixed choice is the expected maximum observed count minus the choice's conditional mean. Maximizing the latter minimizes expected regret. Fitting errors, especially near the highest forecasts, can still change the argmax. |
| Section 7.1 | [Reconstruction](results/primary_test.csv) and [arithmetic](src/rain_diagnosis.py) | The original 5,000 circular seven-date draws give the same percentile interval. The added test centers bootstrap means at the observed gain under the zero-mean null. In 2,833 draws the absolute centered mean reached the observed absolute gain. With a plus-one correction, p = 2,834 / 5,001 = 0.5667. This is a two-sided approximation conditional on the trained policies. |
| Table 4 | [Paired differences](results/development_deltas.csv) | Row loss minus C loss. Positive values favor C. Day type minus C on 2012 test regret is +1.41 starts/day. A minus C is +27.55. There is no XGBoost result on the original 2012 test dates. |
| Section 7.2 and Figure 3 | [Joint inner grid](results/joint_inner.csv) and [outer scores](results/joint_outer.csv) | The original rate and tree count were fixed. The later 27-setting search crosses three leaf caps, three rates and three tree counts. Each setting is scored on three 28-day blocks inside each of five prefixes, giving 405 inner scores. Each 200-tree fit also yields the predictions at 50 and 100 rounds. The first 100 rounds at 0.06 reproduce the saved inner scores. The outer choices were (100, 0.03), (100, 0.03), (200, 0.03), (200, 0.12) and (200, 0.06). The sample SD of paired gains against day type is 9.32 starts/day around a mean of 0.89. |
| Table 5, Seoul | [Rental scores](results/seoul_extended.csv) and [report audit](results/seoul_tie_levels.csv) | The 80 days are in September–November 2018. The day-type schedule uses 18:00 on workdays and 17:00 on days off. The tie replay changes only 31 tied decisions. It leaves the count predictions and MAE intact. |
| Table 5, DC 2013 | [First half](results/dc13_extended.csv) and [second half](results/dc13_h2_daily.csv) | We combine dates for annual estimates. The last two columns use just the 184 dates in July–December. C plus rain has lower MAE but only 139 hits in the second half. |
| Table 5, DC 2014 | [Nine tuning scores](results/dc14_tuning.csv), [2,760 windows](results/dc14_windows.csv), [736 decisions](results/dc14_daily.csv) and [paired gain](results/dc14_gain.csv) | The adapted training period is identical to the 2013 replay. With 4, 8 and 16 leaves, XGBoost missed 43.27, 39.65 and 47.55 starts per inner-validation date. Eight leaves won. The earlier model C remains at four leaves. Training excludes every date from July 2012 onward. The seasonal control repeats counts 364 days earlier. Only the separate day-type minus XGBoost regret contrast has a planned marginal interval, using 5,000 paired seven-day blocks. The 2012 interval family remains unchanged. |
| Section 8.2 | [DC closure case](results/dc14_closure.csv) | On December 26, 2014 the observed best shift began at 14:00 with 671 starts. The announced federal closure motivated replaying the day-off hour of 13:00, which covered 640 starts against 309 at 17:00. All control rows in the 184-day evaluation use the ordinary calendar. No individual forecast in the original 2012 test was changed. |
| Section 8.3 and Table 5, validation | [Fitted calibrations](results/rain_fits.csv), [5,250 forecast rows](results/rain_windows.csv), [choices](results/rain_daily.csv) and [subgroup results](results/rain_levels.csv) | The earlier C plus rain arm adds the prior forecast directly. The adjusted arm changes the ranking using a learned wet-risk multiplier. Both use only information available at booking. Realized wet status is for fitting on earlier dates and for subsequent diagnostics. |

### How to interpret the rain result

Each prefix fits a logistic regression with unit inverse regularization and an intercept. Its predictor is log((P + 0.5) / (100.5 − P)) for forecast P in percent. The response records any UCI code of 3 or 4 in the two-hour shift. Let p be the fitted probability and let w, d and m denote training averages of actual counts divided by Profile on wet, dry and all windows. We multiply C by (p × w + (1 − p) × d) / m. Every estimate comes from the prefix. No test-weather label or future observation enters a decision. Day-level wet status uses any such code during the 16 service hours.

The pooled validation gap fell from 81.763 − 25.237 = 56.526 to 56.325 − 25.076 = 31.248 missed starts per day. Values are computed before display rounding. The reduction was 25.28 starts/day, about 44.7%. Fold reductions were 22.25, −1.48, 69.65, 46.03 and −4.48, with mean 26.39 and SD 31.64. Pooling gives wet and dry dates different fold weights. The adjusted rule hit 82/114 wet dates, below the 92 required for 80% reliability in that slice. Its two-hour Brier score was 0.06515 versus 0.06484 for the raw forecast probabilities. The observed coverage gain is not evidence that calibration improved probability accuracy. No model change follows from this descriptive exercise. The 35.0 gap reported for July–December 2012 uses different dates and remains unresolved after adjustment.

### Reproduction

[The new tests](tests/test_followup_2014.py) reconstruct the primary statistic, tuning winners, calibrated decisions, seasonal baseline, later weather joins, closure comparison and 2014 interval. They also change future weather and trip counts at a new cutoff and verify that earlier inputs do not move. The [aggregation instructions](data/README.md) include source checksums and weather gaps. All current paper tables rebuild with [exhibits.py](src/exhibits.py) from the saved CSV files.

## December 20 evidence

The [scope note](ANALYSIS_SCOPE.md) records the analysis choices. The single original comparison in Tables 2 and 4 uses the first row of [paired checks](results/paired_checks.csv). The coverage gain equals day-type regret minus C regret. Positive values favor C. The mean of 1.41 and the interval from −3.49 to 6.11 use the original 5,000 paired draws. No follow-up changes that estimate, estimator or decision rule.

### What changed in the secondary evidence

- [Validation code](src/additional_validation.py) reconstructs all nine original methods using the stored settings. Their means must match [cv.csv](results/cv.csv) in every fold. XGBoost uses 15 predictors, 100 histogram trees, squared error, loss-guided growth, 255 bins, rate 0.06, minimum child weight 20, L2 of 1 and seed 1312. With unit weights and squared loss the child weight corresponds to a row count. Each [inner search](results/xgb_tuning.csv) compares 4, 8 and 16 leaves by mean regret, breaking ties toward fewer leaves. The 45 fits yield outer caps 16, 16, 4, 16 and 16. No XGBoost model scores the last 182 dates.
- Table 4 takes each paired difference from the [350 dates per model](results/development_daily.csv). The [five fold means](results/development_scores.csv) and [per-fold differences](results/development_deltas.csv) include both MAE and regret. The reported SD uses four degrees of freedom. Shared training dates limit the interpretation of the earlier five-fold signed-rank statistic.
- Figure 3 takes every C option in [nested evaluation](results/nested_evaluation.csv), including unselected options. We vary one setting, retune the leaf cap within each prefix and display the mean and sample SD of five outer regrets. The results for the joint tuning strategy use just the rows where `chosen` is true. The curve describes sensitivity and does not license selecting the best outer score.
- The [Seoul stability check](results/seoul_stability.csv) uses four 35-day expanding validation blocks ending before September 2018. The first training prefix has 104 dates and the last has 209. Earlier mean gains differ in sign from the 80-day result. Seoul is an exploratory transfer check. In DC 2013 the adapted four-leaf estimator and weather features match across halves. We combine only those two periods. Substituting airport weather changes the 2012 model, so combining all 547 dates would conflate two estimators.
- [Worst choices](results/worst_choices.csv) sort C's saved decisions by descending regret. The forecast gap here compares C's choice with the observed best start. The [near-tie analysis](results/margin_days.csv) instead compares the top two forecasts. The two comparisons coincide on August 25. All three highest regrets were on wet days, but precipitation need not have caused the loss.
- [Forecast alerts](results/forecast_alert.csv) mark a shift when the mean of the two available six-hour precipitation probabilities is at least 50%. We use the same previous-day run as the forecast regression. We do not change the chosen hour. On 350 validation dates there were 14 false alarms among 32 alerts and 42 unflagged misses among 60 misses. On the later 184 dates only 6 of 29 misses were flagged. This is a diagnostic of a plausible alert threshold. It does not estimate the effect of assigning backup staff.
- The [Capital Bikeshare operations contract](https://vrapp.vendorregistry.com/Contract/View/DownloadContractFile?addDate=08%2F30%2F2021+14%3A34%3A18&contractFileId=2ef0def9-7bd0-47bb-a884-cc3417cc3b90&fileName=FullyExecutedAgreementNo.21-DES-RFP-217.pdf#page=34) sets operating constraints in Exhibit A, section T, items 3 and 7. It postdates the original counts and does not specify our hypothetical shift or wage. The [payroll comparison](results/wages.csv) gives the break-even total premium as 227,762 / 227,506 − 1. For premium r on changed shifts only, extra payroll as a fraction of the base is r × 54 / 182. The starts-per-dollar comparison assumes the same base pay for every two-hour shift. The separate switching-cost scenario deducts starts per change and never converts a start into money.

### Reading the intervals

[secondary.py](src/secondary.py) uses one family of 56 exploratory estimates. All rows appear in [the interval ledger](results/secondary_intervals.csv). The adjusted limits are `low` and `high`. The pointwise limits `raw_low` and `raw_high` are provided for comparison. Section 8.2 displays both for the wet-day gap. Use the adjusted limits when interpreting secondary results. Earlier pointwise estimates in archived files may differ.

| Ledger entries | Number | Interpretation |
| --- | ---: | --- |
| cv.* | 13 | Ten reference-minus-C validation contrasts, two C-minus-forecast contrasts and day type minus XGBoost regret |
| gain.* | 7 | DC 2012 day-type regret minus each other secondary method's regret |
| test.* | 9 | DC 2012 reference minus C, four regret and five MAE contrasts |
| wet.minus.dry, close.standardized | 2 | Mean regret gap by observed weather and by forecast lead at a common workday mix |
| perm.* | 17 | Each of the 15 fields and two groups, shuffled MAE minus original MAE |
| seoul.* | 5 | Day type minus C for starts covered, MAE, reports and reports per 1,000 starts in competing hours, plus the day-type hit rate for reports |
| dc13.* and dc13h2.* | 3 | Two yearlong regret contrasts and the second-half MAE difference |

Each draw resamples circular blocks of seven consecutive eligible dates, retaining every method and all hours on each selected date. For the 350 validation dates we sample independently within each 70-date block, keeping the number of observations per fold fixed. Conditional means recompute the numerator and denominator in each draw. For close calls, workday and day-off differences receive fixed weights of 123/182 and 59/182. Twenty of 100,000 draws lacked a needed subgroup, leaving 99,980 usable draws for that estimate. All other estimates use 100,000. The two percentile cutoffs are 0.025/56 and 1 − 0.025/56. Bonferroni adjustment targets nominal 95% coverage across this family. The method is approximate and conditional on the fitted models. It does not remove selection bias from exploratory questions.

For permutation intervals we reconstruct the original four-leaf C fit, verify every saved prediction and reproduce all 17 original permutation means and pointwise intervals before resampling. No new choice uses test outcomes. The [new checks](tests/test_additional_evidence.py) cover dates, fold aggregation, interval scope, worst dates, pay and alert counts.

---

## Notes on earlier revisions

The dated sections below preserve earlier diagnostics and pointwise intervals. Their figure and table numbers refer to those earlier papers. Use the current guide above for the December 21 paper.

## December 19 evening revision

[Decision checks](src/decision_checks.py) reads the saved predictions and hours. The new checks are retrospective. They do not fit models, update the primary test, select a new timing rule or establish external preregistration. [Tests](tests/test_decisions.py) independently reconstruct the key comparisons. The earlier weather, budget and transfer details remain below so that readers can inspect the analyses condensed in the paper.

### Who makes the decision

[Capital Bikeshare](https://capitalbikeshare.com/contact) identifies Lyft as supporting its current customer service. The organization is the intended user. Staffing hours, constant wages, the two-hour extra shift and backup time are hypothetical. In the UCI training period, 2,004,539 of 2,180,778 recorded starts occurred during 06:00–22:00. This descriptive check covers the observed training hours before excluding incomplete menus. It does not infer an actual operating schedule.

### Baselines, thresholds and scale

- [Validation results](results/cv.csv) put day type first on mean regret and profile first on mean absolute error. The paired test is C versus day type on regret. [The primary row](results/paired_checks.csv) uses day-type regret minus C regret, so a positive value means extra starts covered by C. The exact signed-rank test over five paired fold differences is descriptive given the common training dates. The primary interval uses one later 182-day holdout. Its observations cannot supply a second sequence of independent test folds.
- [Integer hit counts](results/hit_minima.csv) use the ceiling of the reliability target times the number of eligible dates. A daily hit always means capturing at least 90% of that day's best two-hour count for the outcome under review. Only the stricter DC reliability sensitivity uses 90% of dates instead of 80%. Earlier alternative daily coverage thresholds are supplementary.
- [Switching costs](results/decision_cost.csv) deduct a fixed number of rental starts for every date where the two policies choose different starts. The 54 changes relative to day type yield 256 starts, or 4.74 per change. At five starts per change the paired net difference is −14 total, or −0.077 starts/day (95% interval −4.98 to 4.63). These are scenarios. No wage-to-contact conversion was observed.
- [Precision](results/decision_scale.csv) uses the sample standard deviation of the 5,000 circular seven-day bootstrap means, 2.458 starts/day. Using the standard normal quantiles for a two-sided 5% test and 80% power gives (1.960 + 0.842) × 2.458 = 6.89 starts/day. This retrospective approximation assumes similar variability and dependence for a shifted mean. Exact power for the percentile procedure and equivalence remain unestablished. The primary interval uses the original paired observations.
- For B, the 4-field setting won three of five [nested selections](results/nested_evaluation.csv). With leaves tuned separately, the 2, 4 and 8 field options averaged 62.69, 44.59 and 46.47 missed starts/day. With inner choice over the three budgets, outer regret was 41.91 ± 7.28. The broader search for C produced 43.79 ± 5.80. These retrospective checks leave the shared training settings fixed for Table 2.

### Table 3 and Figure 3

[Daily leads](results/margin_days.csv) order C's 15 unrounded forecasts from largest to smallest, breaking ties early. The relative lead is 100 times the difference between the top two divided by the larger. On August 25 the 15:00 forecast was 1,022.970027 and noon was 1,021.221670. The gap rounds to 1.75. Regret is always measured against the best observed window, which need not be the forecast runner-up.

[The bands](results/margin_bands.csv) separate ties, positive leads up to 1%, leads over 1% through 5%, and leads above 5%. The 38 dates with leads no larger than 1% accounted for 2,680 of the 5,687 missed starts. [Sensitivity checks](results/margin_checks.csv) reproduce the 70.5 vs 20.9 comparison and the 60.7 vs 20.9 comparison excluding August 25. The unadjusted difference of 49.6 has a descriptive interval of 13.0 to 89.6. At a 2% definition the difference falls to 18.6 (−7.1 to 45.8). The cutoff is descriptive and never used for scheduling.

For the [adjusted comparison](results/margin_adjusted.csv), take the difference between close and other days within each work status. Average the differences with weights 123/182 and 59/182. Recompute within each block resample with the same fixed weights. Only seven workdays were close. Two draws lacked a required group, leaving 4,998 estimates for the percentile limits. The resulting 40.5 (−8.9 to 112.4) is uncertain.

### Table 4 and the Seoul diagnosis

[Daily choices](results/seoul_tie_days.csv) use the existing Seoul policies. The diagnostic replay changes only workdays on which C selected 17:00 and the day-type start at 18:00 tied for the maximum forecast. It uses no report information to break individual ties. The proposal was motivated by previously inspected data. It requires fresh evaluation before deployment.

- [The 31 tied workdays](results/seoul_tie_levels.csv) contribute 253, 456 and 332 registrations at 17:00, 18:00 and 19:00. The later choice increases coverage from 709 to 788 registrations across the same dates. All 80 dates together gain 0.99 reports/day (95% interval 0.53 to 1.48 using paired draws and rounding half upward). Report hits grow from 26 to 38. Rental hits remain at 63.
- [Loss sources](results/seoul_loss_sources.csv) attribute 1,170 missed starts to these ties. Four workdays where C chose 19:00 instead of 18:00 cost another 3,544, or 43% of the net deficit. On those days 18:00 had 9,912 starts and 20:00 had 6,368. The 19:00 hour is common to both options.
- [Paired differences](results/seoul_tie_deltas.csv) are first policy minus second in covered starts or reports, averaged over all 80 days. The remaining day-type advantage after changing ties is 87.9 starts (33.6 to 149.8) and 1.26 reports (0.14 to 2.60) per day. Neither the diagnostic replay nor the original policies qualify for the 64-day report target.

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

### Earlier transfer and post-score weather checks

[Transfer code](src/transfer.py) writes [Seoul windows](results/seoul_windows.csv), [daily choices](results/seoul_extended.csv) and [paired gains](results/seoul_gains.csv). Comparing the newly reconstructed rules against the previously saved Seoul decisions is mandatory in the script. C uses four leaves with no additional tuning. Gains use reference minus alternative for regret and MAE, and alternative minus reference for hits. Positive always favors the alternative. Since the rules had been inspected, this transfer is exploratory.

The January–June DC comparison uses [2013 window scores](results/dc13_windows.csv), [daily actions](results/dc13_extended.csv) and [paired gains](results/dc13_gains.csv). C here denotes the adapted 15-input model using a common airport weather source on the original 516 training days and on replay. The prior 28 days of UCI counts bridge New Year. Only completed history enters subsequent predictions. The code matches the 7,740 training forecast assignments against the original development join before scoring. Both boosted arms use four leaves. Neither the original DC test period nor the 2013 outcomes enter the fit. The local analysis plan was written before retrieving the trip file and is not an external registration.

The [post-score window file](results/dc13_postscore.csv) records forecast minus observed counts so overprediction is positive. Table 6 instead gives actual minus forecast for individual original test cases. The [weather comparison](results/dc13_bias.csv) takes the mean overprediction among recorded precipitation windows and subtracts the mean for dry windows standardized to the same start-hour and work-status distribution. It recomputes weights within each seven-day block bootstrap sample. Holidays, seasonality and other unmeasured influences can remain. Weather events from this file are never predictors. Evening weather and prior forecasts are separate inputs.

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
- [Subgroups](results/replay_slices.csv) include all methods. The file records regret for C minus day type. The earlier [transfer breakdown](paper/figures/strata.tex) reverses that sign and the confidence limits so a positive number denotes additional rental starts covered by C. Weather groups use observed conditions only for diagnostics. The [tie analysis](results/ties.csv) checks whether C assigned its maximum to the rule's hour but selected an earlier hour. On 31 Seoul workdays this explains the move from 18:00 to 17:00. These ties account for a net 1,170 of the 8,199 additional missed starts. Other dates explain most of the shortfall.
- [December 24 hourly data](results/dec24.csv) give 52 starts at 17:00–19:00 and 259 at 11:00–13:00. UCI marks the date as a workday. [Executive Order 13633](https://www.govinfo.gov/content/pkg/DCPD-201200966/pdf/DCPD-201200966.pdf) was issued on December 21 with exceptions to the federal closure. The weather and closure could both have influenced travel. We left the original calendar input and predictions unchanged.

[Extension tests](tests/test_extension.py) reconstruct the inner winners, feature order, prior forecast assignments, shift choices, report peaks, rate differences, intervals and subgroup checks. Run `python -m unittest discover -s tests -v` from the repository root.
