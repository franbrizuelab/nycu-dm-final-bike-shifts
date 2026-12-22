# How many agents does each of tomorrow's shifts need?

**Question.** At 22:00, how many support agents should a bike-share help desk book for each of tomorrow's 15 two-hour shifts?

**Answer.** On an unseen year (December 2025 to November 2026, 365 days, 6.3 million trips), boosted trees with the day-ahead weather
forecast cut the error from 401 to 247 rentals per shift, **38% below** a no-ML average of recent days (Profile).

**Is it significant?** Yes. The primary difference is 153 rentals per shift, 95% interval 122 to 186. We had asked for an interval above
zero and a cut of at least 15%. The model also beats a simple linear model with weather by 85 rentals (70 to 101), and wins in all four seasons.

| Method | Test MAE | Validation MAE | Within 20% | Within ±1 agent | Agents short | Agents idle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Day type | 771 | 799 | 21% | 21% | 2.75 | 1.10 |
| Last week | 475 | 437 | 57% | 52% | 1.19 | 1.17 |
| Profile | 400 | 356 | 62% | 54% | 1.01 | 0.99 |
| Original model (C) | 369 | 361 | 67% | 57% | 0.93 | 0.91 |
| C relative to Profile | 378 | 354 | 65% | 55% | 1.04 | 0.85 |
| Linear with weather | 333 | 290 | 66% | 58% | 0.87 | 0.79 |
| + rain forecast | 295 | 305 | 71% | 64% | 0.75 | 0.72 |
| + full weather forecast | 259 | 283 | 75% | 69% | 0.64 | 0.65 |
| + weather vs recent days | 256 | 239 | 75% | 69% | 0.59 | 0.69 |
| **+ recent demand (final)** | **247** | **230** | **76%** | **70%** | **0.62** | **0.63** |

Table values are means over seasons, so they can differ by 1 from the daily means used in intervals and text. An average shift had about 2,030 rentals, or 10 to 11 agents.

**What the features added on the test year**

- **Rain forecast:** 83 rentals per shift (61 to 106). The biggest single step.
- **Temperature, wind and sky forecasts:** another 36 (20 to 52).
- **Comparing the forecast with recent days:** 3 (−7 to 13). Validation had shown 44, so this step was **not confirmed**, although the final model relies heavily on these fields.
- **Recent demand and rider mix:** 8 (−3 to 20), not clear on its own.
- **Predicting relative to Profile:** −9 (−21 to 3). Our idea that this would fix growth was **not supported**.
- Shuffling all weather forecasts raises the final model's error by 167 (140 to 195). Shuffling the rental history raises it by 30 (24 to 36), but
  Profile still scales every forecast.

**Rosters.** If one agent short costs as much as three idle, booking from the model's 75% quantile costs 37% less than Profile with a learned safety
buffer (2.09 against 3.32 idle-agent units per shift). With ratios of 1 and 5 the saving is 39% and 37%.

**Where it struggles.** Wet days: MAE 314, against 212 on dry days (Profile 489 and 354). Days off 290, workdays 228. The three largest errors are all rain the forecast rated as uncertain:

| Shift | Actual | Predicted | Error | Likely cause |
| --- | ---: | ---: | ---: | --- |
| Mon Aug 10, 17:00 | 1,652 | 3,885 | +2,233 | Storm with 0.86 in of rain in the 17:00 hour; forecast chance 56% |
| Sun Jun 28, 13:00 | 813 | 2,998 | +2,185 | Rain from 06:00 to 16:00; forecast chance 25 to 30%, amount near zero |
| Sun Jun 28, 12:00 | 735 | 2,911 | +2,176 | Same day |

**Limitations**

- Rentals stand in for support requests, and 200 rentals per agent is assumed. We have no contact data for DC.
- One city and one test year. Shifts overlap, so agents cannot be added into a daily headcount.
- The question changed after the original 2012 test results were seen. The 2025–2026 year was used once, after the [protocol](STAFFING_PROTOCOL.md) was committed.
- The forecast archive gives run times, not receipt times. We assume a four-hour delay.
- Step-by-step comparisons are descriptive and not adjusted for multiple testing.

Figures: [pipeline](results/staffing/recent/test/pipeline.pdf), [error by method](results/staffing/recent/test/mae.pdf),
[example day](results/staffing/recent/test/example_day.pdf), [errors over time](results/staffing/recent/test/errors_over_time.pdf).
