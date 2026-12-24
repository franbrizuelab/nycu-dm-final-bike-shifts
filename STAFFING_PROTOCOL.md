# Staffing protocol: develop on 2022–2025, test once on 2025–2026

Written December 22, 2026. It replaces the 2015 test plan of the same day (see git history), which was never run.
**Status: approved December 22, 2026, before the test data were downloaded.** When this plan was written, no trip counts, observations or service-period forecasts from December 2025 onward had been used.
We had listed the names and sizes of those trip files and opened one June 2026 forecast sample to check that the feed still exists.

## How the question changed

The original study asked which two-hour shift is busiest. Its July–December 2012 test results were seen first. They showed that a
workday/day-off rule already caught 97.5% of the best possible rentals, so we changed the question. A first staffing study on
pre-July-2012 dates ([results](results/staffing)) suggested that the day-ahead rain forecast matters. We then moved to recent
data because it is larger and current. The feature steps below were fixed before their scores were seen. The final step was chosen by validation.

## Question and decision

At 22:00, how many support agents does each of tomorrow's 15 two-hour shifts (starting 06:00 to 20:00) need?
Staff `ceil(rentals / 200)`. The 200 is an assumption. Rentals stand in for support demand, because no contact data are available.
Shifts overlap, so agent numbers cannot be added into a daily headcount.

## Validation

20.6 million trips, 1,430 eligible days. Eight seasons from December 2023 to November 2025 are forecast in turn, by models tuned and
fitted only on earlier days. Tuning uses the last three 56-day blocks before each season and minimises MAE over leaves {8, 16, 32},
rate {0.05, 0.1} and trees {100, 200, 400}. MAE is rentals per shift, mean ± SD over seasons. The average shift had about 2,060 rentals.

| Method | MAE | What it adds |
| --- | ---: | --- |
| Day type | 799 ± 302 | |
| Last week | 437 ± 93 | |
| Profile | 356 ± 63 | usual share × recent volume, no ML |
| Linear | 290 ± 32 | ridge on rentals / Profile with forecast weather |
| C | 361 ± 58 | the original 15 features |
| C-ratio | 354 ± 56 | predicts rentals / Profile |
| +rain | 305 ± 38 | rain probability |
| +forecast | 283 ± 55 | temperature, dew point, wind, gusts, sky, rain amount |
| +anomaly | 239 ± 29 | tomorrow's forecast minus the forecasts on the days behind Profile |
| **+recent** | **230 ± 29** | last days' surprise, casual and e-bike shares |

## Final procedure

**+recent**, the lowest validation MAE. Squared loss in rentals, weights Profile², as in `src/recent.py`. The test repeats the validation
procedure unchanged: at the start of each season, tune on the same inner blocks, refit on all earlier days, forecast the season.
Nothing else is adjusted.

## Primary comparison and threshold

**Primary: Profile MAE minus +recent MAE, paired by day.** Recommend the model over Profile only if

1. the lower end of the 95% interval is above zero, and
2. MAE falls by at least **15%** of Profile's.

Reason: validation gave 35%, and the weakest single season 22%. A bar of 15% allows for decay, and is below what Linear reached (18.5%), so a
boosted model that misses it is not worth its complexity. Key secondary comparison: if +recent does not also beat Linear with an interval above zero, recommend Linear.

## Test

- **Period:** December 1, 2025 to November 30, 2026, four seasons, scored once. All earlier days may serve as training data and history.
- **Exclusions:** dates missing any service hour or any forecast field are dropped for every method and listed. Stop and ask if that is more than 5% of dates.
- **Metrics:** MAE (primary), share of shifts within 20% of actual rentals, share within ±1 agent, mean agents short and idle.
- **Rosters (secondary):** cost per shift when one agent short costs 1, 3 or 5 times one idle. The model books the matching quantile.
  It is compared with Profile and with Profile plus a buffer learned from training data. The ratios are assumptions.
- **Bootstrap:** circular 7-day blocks, 5,000 draws, seed 1312, 95% percentile intervals. Comparisons other than the primary are descriptive.
- **Breakdowns:** season, workday/day off, wet/dry; permutation importance with intervals; the three largest errors with a likely cause.
- **Holidays:** federal holidays as observed plus DC Emancipation Day.

## Known risks

- The boosted models tend to under-forecast during growth (mean bias −23 rentals for the final one).
- Tuning often chose 400 trees or 32 leaves, the top of the grid. We leave the grid alone rather than tune further.
- The forecast archive gives run times, not receipt times. We assume a four-hour delay. Its run hours changed by 2026 (18 UTC instead of 19).

## Addendum, December 22, 2026: feature-set comparison added after the test

The test year had already been scored when this section was written. The comparison below was added for completeness. It cannot change the
final model, the primary comparison or the threshold, whatever it shows. The rules were committed before any of its scores were seen.

- **Set A, raw:** calendar and shift, last evening's weather, and the seven forecast fields for the shift (18 fields). No engineered history.
- **Set B, top-k:** the 18 of all 36 fields with the highest absolute Spearman correlation with the learning target, chosen again inside every
  training fit. k equals the size of A, so the number of fields does not explain a difference.
- **Set C, ours:** all 36 fields of the final model.
- Each set is fitted to two targets: rentals directly, and rentals relative to Profile. Set C relative to Profile is the final model.
  Set A on rentals directly is the strong baseline: boosting on raw inputs.
- Seasons, inner blocks, grid, seed and refitting are identical to the main study. Validation is the main evidence. Test-year scores are descriptive.
- Report MAE overall and on workdays, days off, wet and dry days, with the same block bootstrap.

## Second addendum, December 24, 2026: checks added after reviewer feedback

Written after the test year was scored and before any score below was seen. All of it is **exploratory**. None of it can change the final
model, the primary comparison, the threshold or the conclusion's recommendation, and every result is reported whatever it shows.

- **Other model families.** A random forest (300 trees) and a Poisson regression get all 36 fields, the same seasons and the same inner blocks.
  Forest: rentals / Profile weighted by Profile², least leaf size {5, 20} × share of fields per split {1/3, 1}. Poisson: rentals, with log Profile,
  scaled fields and one column per shift and day type, penalty {0.0001, 0.01, 1}.
- **Larger grid.** Validation seasons only: leaves {16, 32, 64}, rate {0.05, 0.1}, trees {200, 400, 800} for the final model.
- **Assumed numbers.** Agents off, share within one agent and roster cost with 100, 150, 200, 300 and 400 rentals per agent, and cost ratios 1, 2, 3, 5, 10.
- **Named tests.** Diebold–Mariano on daily MAE differences (Newey–West variance, 7 lags, two-sided, small-sample correction) next to the block bootstrap,
  with Holm's correction over the exploratory comparisons. Block lengths 7, 14 and 28 days for the primary comparison.
- **Slices.** Bootstrap intervals for set C against sets A and B on workdays, days off, dry and wet days.
- **Why Change helped on validation but not on the test.** (1) Forecast error per season against the airport's observations. (2) The gain of Change when
  the test seasons are fitted on only the last 365, 730 or 1,095 days, or on all days, with the settings already chosen.
- **One shift against all shifts on the same year.** From the saved test forecasts, pick the single busiest shift per day by each method and count the
  rentals it covers, against the best shift in hindsight. The fixed rule picks, for each day type, the shift with the highest mean in the training data.
