# Do better rental forecasts pick better shifts?

**NYCU Data Mining, Fall 2026, Team G13. December 21 revision.** At 22:00, a hypothetical bike-share help desk chooses one extra two-hour shift for tomorrow. We replay 15 choices per day using [Capital Bikeshare counts from UCI](data/README.md). Rental starts are a proxy for support demand. We lack hourly DC contacts, wage rates and unmet demand. We check that assumption against hourly bicycle fault reports from Seoul.

[Anonymous ACL paper](paper/review.pdf) · [Design before test](PROTOCOL.md) · [Frozen code and settings](https://github.com/fuweiyu/nycu-dm-final-bike-shifts/tree/design-before-test) · [Daily decisions](results/daily.csv)

## Answer

For the **182 complete days from July to December 2012**, the full model beat a day-type schedule on count MAE. It did not establish a reliable advantage for choosing the shift. The two policies picked the same start on 122 of 123 workdays.

| Schedule | Missed starts/day | Days near peak | Count MAE/shift |
| --- | ---: | ---: | ---: |
| Last week's counts | 65.5 | 81.3% | 162.3 |
| Always 17:00 | 99.8 | 68.1% | 318.2 |
| 17:00 workdays, 13:00 otherwise | 32.7 | 88.5% | 289.1 |
| Matched profile alone | 28.3 | 91.2% | 124.9 |
| Boosting on raw inputs | 58.8 | 79.1% | 176.2 |
| Boosting on four top correlations | 28.0 | 91.8% | 135.2 |
| Full boosting model | 31.2 | 91.2% | 132.5 |

A day is near peak if the chosen window includes at least 90% of the starts in the best two-hour window. Missed starts are the difference from that best window. Full minus day-type **coverage** was +1.41 starts/day (paired seven-date block bootstrap, 95% CI −3.49 to +6.11). A simpler schedule clears the hypothetical 80% hit-rate target. In Seoul the local day-type schedule met the rental target on 70 of 80 dates, yet reached 90% of peak fault reports on only 48 dates. None of the three schedules met the 64-day support target. The DC schedule should serve as a pilot benchmark until local contact and cost data are available.

## What determines the decision?

Day type had the lowest validation regret. Profile had the lowest validation count error. Only the 2012 gain of C over day type in starts per day is primary. We would keep a qualifying day-type schedule unless a reliable alternative has a positive lower confidence bound on net coverage after switching costs. Even with no switching costs, the interval crosses zero. At five starts per change, switching 54 shifts costs 270 against 256 additional starts. The close-call analysis and the Seoul tie replay below are retrospective diagnostics. Neither changes the original forecasts.

- [DC forecast gaps](results/margin_bands.csv) show that 38 days with leads of 1% or less account for 47% of missed starts. The adjusted comparison is uncertain after allowing for the overrepresentation of days off. No new decision threshold follows from this result.
- [Seoul shift ties](results/seoul_tie_levels.csv) show that changing only 31 tied workdays from 17:00 to 18:00 covers 79 more fault reports, raising report hits from 26 to 38. Even the local day-type schedule, with 48 hits, fails the required 64.
- [The precision calculation](results/decision_scale.csv) gives a retrospective minimum detectable gain of about 6.9 starts/day with 80% power under a two-sided 5% normal approximation. The original primary confidence interval is unchanged.
- [Payroll scenarios](results/wages.csv) show why flat pay matters. C covers 0.113% more starts. A 1% premium on the 54 changed shifts increases total wages by 0.297%, putting day type ahead on starts per dollar. If three daily backup minutes replace six, the minimum rises to 164 hits. Day type has 161. Profile and C have 166 each. The simple profile is a candidate for a separate pilot under that constraint.

## Follow-up analyses

The [analysis scope](ANALYSIS_SCOPE.md) and [evidence guide](EVIDENCE.md) document the scope of each comparison. The original C versus day type comparison on 182 DC dates remains the sole primary test. The [centered block-bootstrap test](results/primary_test.csv) gives a two-sided p-value of 0.567 for the gap. Other analyses of those dates are descriptive. The [interval ledger](results/secondary_intervals.csv) retains all 56 earlier Bonferroni-adjusted estimates.

- **New seasonal comparison.** We wrote a [local plan](FOLLOWUP_2014.md) before retrieving the 2014 trip archive. On the 184 July–December dates, XGBoost covered [3.57 fewer starts per day](results/dc14_gain.csv) than day type. The separate interval for XGBoost's gain runs from −15.72 to +8.63. All four [schedules](results/dc14_daily.csv), including the 52-week seasonal forecast, cleared 148 hits. The [closure override](results/dc14_closure.csv) covered 640 versus 309 starts out of 671 on December 26. One example cannot establish a policy effect.
- **Development only.** The [joint tuning check](results/joint_outer.csv) chose the rate of 0.12 in one of five folds. A [rain adjustment](results/rain_levels.csv) reduced the validation wet–dry regret gap by 25.3 starts per day, with improvements in three of five folds. This was never scored on the original holdout.

- [Validation by day](results/development_daily.csv) compares XGBoost with the original methods on the same five forward folds. XGBoost missed 43.36 starts per day, C missed 43.65 and day type missed 39.41. The [paired differences](results/development_deltas.csv) show variation across folds. XGBoost was never run on the July–December 2012 test period.
- [Sensitivity to settings](paper/figures/sensitivity.pdf) uses the same inner leaf search for every option. Doubling the rate looks promising in retrospect. Allowing inner selection of one change and the leaf cap gave 43.8 missed starts/day. No settings were changed on test.
- [The three worst choices](results/worst_choices.csv) account for 1,252 of 3,151 missed starts on wet days. The estimated wet–dry gap of 35.0 has an adjusted interval of −10.5 to 96.4. A [forecast alert](results/forecast_alert.csv) caught 18 of 60 misses on 350 validation days.
- The [Seoul audit](results/seoul_tie_levels.csv) aligns 7,981 fault registrations to 1,280 service hours. Day type covered 2.25 more reports/day than C (adjusted interval 0.51 to 4.67). The competing-hour rate gap of 1.45 reports per 1,000 starts is uncertain after adjustment (−0.19 to 3.12). Registration times can differ from rental and incident times.
- The [first DC replay](FOLLOWUP.md) and [second DC replay](EXTENSION_PLAN.md) use airport weather on the same training dates. Combining both 2013 halves, the adapted model covered 16.57 fewer starts/day than day type (adjusted interval 3.44 to 34.46 fewer). The weather inputs differ from the original model, so these dates cannot extend the primary comparison.

## New study: how many agents does each shift need?

The shift-choice question left little room to improve, so we now forecast every shift. On an unseen year (December 2025 to November 2026)
the final model cut the error from 401 to 247 rentals per shift against a no-ML average, a gain of 153 (95% interval 122 to 186).
Day-ahead weather forecasts bring most of it. See the [one-page summary](STAFFING_SUMMARY.md) and the [protocol](STAFFING_PROTOCOL.md) committed before the test.

```sh
python src/staffing.py                         # pilot on pre-July-2012 dates
python src/staffing.py --weather airport
python src/recent.py --period dev              # validation, eight seasons
python src/recent_report.py --period dev
python src/recent.py --period test             # the one test year
python src/recent_report.py --period test
python src/recent_tables.py                    # paper tables
python src/recent_graphics.py                  # paper figures
python -m unittest tests/test_staffing.py tests/test_recent.py
```

The compact inputs are included. `src/prepare_recent.py` rebuilds them from the [public originals](data/README.md).

## Reproduce

Use CPython 3.12 in a new virtual environment. From the repository root run

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python src/features.py
python src/experiment.py develop
python src/experiment.py test
python src/verify.py
python src/paired_checks.py
python src/development_checks.py
python src/seoul.py
python src/check_cutoffs.py
python src/additional_checks.py
python src/transfer.py
python src/nested_review.py
python src/later_period.py
python src/faults.py
python src/subgroups.py
python src/decision_checks.py
python src/additional_validation.py
python src/secondary.py
python src/joint_budget.py
python src/rain_diagnosis.py
python src/check_2014.py
python src/exhibits.py
python -m unittest discover -s tests -v
```

The required inputs and saved outputs are included. See [data sources](data/README.md) for the original files and optional rebuild of the hourly DC and Seoul inputs. Running the full perturbation audit rebuilds the feature frame 698 times and may take a few minutes. Model fitting needs no network or GPU. To audit the published outputs without fitting, run just the unit tests and `python src/verify.py`. The original study committed the [frozen settings](results/design.json) and pipeline before one test run. The test command replays that design and checks hashes. It does not tune on test. Outputs are overwritten in place. Run in a fresh clone to preserve your own work.

- [Features](src/features.py) builds all windows on a complete calendar, using previous dates for weather and counts.
- [Validation](src/experiment.py) uses five whole-date forward folds, each with three inner folds. See [search records](results/search.csv) and [fold scores](results/cv.csv).
- [Audit](src/audit.py) computes block intervals and permutation effects. In [intervals.csv](results/intervals.csv) row C gives C's level. Other rows give that method minus C. Realized weather in [context.csv](results/context.csv) is diagnostic only.
- [Window predictions](results/predictions.csv), [top errors](results/errors.csv) and [permutation means](results/importance.csv) and [adjusted intervals](results/secondary_intervals.csv) back the paper. [Exhibits](src/exhibits.py) regenerates the plots and score tables.

## Paper

Use Tectonic 0.17 or XeLaTeX with BibTeX in `paper/`. Compile `review.tex` with the included ACL style. The build uses Times New Roman when available, otherwise TeX Gyre Termes. A font change can alter pagination. The public source intentionally excludes identities and student IDs. The named copy stays outside this repository. Page 6 lists the eight members' responsibilities and the team's AI use statement.

To reproduce the December 21 additions from the bundled results, start with `python src/joint_budget.py` in the command block and finish with the tests. The instructions to regenerate the compact 2014 inputs are in [data/README.md](data/README.md). For the earlier XGBoost validation and the original interval ledger, start at `python src/additional_validation.py`.

The two UCI datasets use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The hourly fault counts derive from the [Seoul Metropolitan Government fault register](https://data.seoul.go.kr/dataList/OA-15644/A/1/datasetView.do) under KOGL Type 1. See [attribution and checksums](data/README.md). The ACL style files come from the [ACL template](https://github.com/acl-org/acl-style-files).

