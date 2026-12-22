# Staffing protocol: one test on 2015

Written December 22, 2026, before any 2015 trip, weather or rain-forecast data was downloaded or opened.
**Status: awaiting approval.** Code: [src/staffing.py](src/staffing.py). Outputs: [results/staffing](results/staffing).

## The question changed after the 2012 test

The original study asked which two-hour shift is busiest. Its July–December 2012 test results were
seen first. They showed that a workday/day-off rule already caught 97.5% of the best possible rentals,
so we changed the question. We also knew the 2012 test MAE of each older method (Profile 125, C 133, B 135,
Last week 162, A 176, Day type 289), and the idea that trees cannot extrapolate growth came from those numbers.
Later replays of 2013 and 2014 in this repository had been seen too. The pre-July-2012 validation days were
also used by the earlier study. None of the 2012–2014 scores selected a model or setting here, but this
is a second question on a familiar dataset. Only 2015 is a new test.

## Question and decision

At 22:00, how many support agents does each of tomorrow's 15 two-hour shifts (starting 06:00 to 20:00) need?
The user is a help-desk manager who sets the roster the night before.

- Forecast the rentals in each shift, then staff `ceil(rentals / 200)`.
- 200 rentals per agent is an assumption, not a measured workload. We also report 100 and 300.
- Rentals stand in for support demand. No DC support contacts are available.
- Shifts overlap, so agent numbers describe each shift separately. They cannot be added into a daily headcount.

## Validation, dates before 2012-07-01

516 eligible days, 5 outer folds of 70 days, 3 inner folds of 28 days, the same for every method. Each
boosted model chose leaves {4, 8, 16}, learning rate {0.03, 0.06, 0.12} and trees {100, 200} by inner MAE.
MAE is in rentals per shift, mean ± SD over folds.

| Method | MAE, UCI weather | MAE, airport weather |
| --- | ---: | ---: |
| Fixed | 222.4 ± 82.1 | same |
| Day type | 189.0 ± 90.2 | same |
| Last week | 144.5 ± 19.4 | same |
| Profile | 112.7 ± 17.4 | same |
| A, 11 raw fields | 149.1 ± 51.3 | 151.6 ± 54.6 |
| B, top 4 by Spearman | 119.5 ± 27.1 | same |
| C, all 15 | 116.9 ± 27.5 | 120.4 ± 27.1 |
| C-ratio | 110.8 ± 20.1 | 113.2 ± 18.1 |
| **C-ratio+rain** | **96.7 ± 18.3** | **98.0 ± 16.3** |

The airport column repeats the whole validation with the weather source that the test must use.

## Final model

**C-ratio+rain**, the lowest validation MAE of all nine methods under both weather sources.

- Histogram gradient boosting predicts rentals / Profile. Multiply by Profile to get rentals.
- Sample weights are Profile², divided by their mean, so the squared loss stays in rental units.
  Profile is raised to at least 20 rentals in the target, weight and conversion (5 of 5,250 validation rows).
- Inputs: the 15 features of C plus the archived KDCA six-hour rain probability averaged over the shift's
  two hours. It comes from the 12 UTC run on the booking day, 14 or 15 hours before 22:00. We allow the
  typical four-hour release lag. The archive gives run times, not receipt times.
- Settings for the test: **4 leaves, learning rate 0.12, 200 trees**, chosen by inner MAE on all 516 days with airport weather.
  (With UCI weather the same step chose 16 leaves, 0.12 and 100 trees.) Minimum leaf size 20, L2 1, seed 1312.
- The other boosted models use their own `refit` rows in [airport/settings.csv](results/staffing/airport/settings.csv).

## Primary comparison and decision threshold

**Primary: Profile MAE minus C-ratio+rain MAE, paired by day.** All other comparisons are secondary and descriptive.

Recommend the model over Profile only if both hold on 2015:

1. the lower end of the 95% interval is above zero, and
2. the MAE reduction is at least **5% of Profile's 2015 MAE**.

Reason: validation reduced MAE by 14.7 rentals with airport weather (95% interval 10.0 to 19.8), or 13%. The smallest
single-fold reduction was 8%, so 5% leaves room for some decay. It is also about the half-width of the validation interval
(4.9 rentals, 4% of Profile's MAE), so a smaller gain would be hard to tell from noise. The threshold
is relative because 2015 volume should be higher. If either condition fails, recommend Profile, which needs no ML or rain feed.

## Test

- **Period:** January 1 to December 31, 2015. December 2014 counts supply history only.
- **Fit once** on the 516 original days before 2012-07-01, with airport weather in training and test. Update only
  the rolling history each night. Score every method once. No retuning.
- **Exclusions:** a date missing any of the 16 service hours (06:00–21:59) is dropped from scoring and from history. An hour with
  no recorded trip counts as missing. A date without all its rain forecasts is dropped for every method. List every excluded date.
  If rain forecasts are unavailable, or missing on more than 5% of dates, stop and ask.
- **Weather:** last routine DCA report in the 21:00 hour of the evening before, with earlier values carried forward.
- **Calendar:** season dates as in training. `yr` = 4. Holidays follow the training data, which includes DC Emancipation Day: Jan 1, Jan 19, Feb 16,
  Apr 16, May 25, Jul 3, Sep 7, Oct 12, Nov 11, Nov 26, Dec 25.
- **Metrics:** MAE (primary); % of shifts within 20% of actual rentals; % within ±1 agent; mean agents short; mean agents idle.
  Agent metrics at 200, with 100 and 300 as sensitivity.
- **Bootstrap:** circular blocks of 7 consecutive eligible days, 5,000 draws, seed 1312, 95% percentile interval.
- **Breakdowns:** workday/day off, and wet/dry by airport precipitation during service hours (trace or more is wet; dry needs all 16 hours measured).
  Permutation importance with bootstrap intervals for every feature. The three largest errors with a likely cause.

## Known risks

- The training data ends in mid-2012. By 2015 the system is larger, and stations and riders have changed.
  The ratio target adjusts the level, not a change in how weather or season shifts demand.
- Validation MAE varies a lot by fold (80 to 118 for the final model). Five folds are few.
- Trip-archive counts may be filtered differently from the UCI counts used for training.
