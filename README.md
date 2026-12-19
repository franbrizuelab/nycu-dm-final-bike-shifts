# Do better rental forecasts pick better shifts?

**NYCU Data Mining, Fall 2026, Team G13. December 19 evening revision.** At 22:00, a hypothetical bike-share help desk chooses one two-hour shift for tomorrow. We replay 15 choices per day using [Capital Bikeshare counts from UCI](data/README.md). Rental starts are a proxy for support demand. We lack hourly DC contacts, wage rates and unmet demand. We check that assumption against hourly bicycle fault reports from Seoul.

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

Day type had the lowest validation regret. Profile had the lowest validation count error. Only the gain of C over day type in starts per day is the primary comparison. We would keep a qualifying day-type schedule unless a reliable alternative has a positive lower confidence bound on net coverage after switching costs. Even with no switching costs, the interval crosses zero. At five starts per change, switching 54 shifts costs 270 against 256 additional starts. The close-call analysis and the Seoul tie replay below are retrospective diagnostics. Neither changes the original forecasts.

- [DC forecast gaps](results/margin_bands.csv) show that 38 days with leads of 1% or less account for 47% of missed starts. The adjusted comparison is uncertain after allowing for the overrepresentation of days off. No new decision threshold follows from this result.
- [Seoul shift ties](results/seoul_tie_levels.csv) show that changing only 31 tied workdays from 17:00 to 18:00 covers 79 more fault reports, raising report hits from 26 to 38. Even the local day-type schedule, with 48 hits, fails the required 64.
- [The precision calculation](results/decision_scale.csv) gives a retrospective minimum detectable gain of about 6.9 starts/day with 80% power under a two-sided 5% normal approximation. The original primary confidence interval is unchanged.

## Follow-up analyses

The original design, predictions and daily decisions are unchanged. The [first follow-up plan](FOLLOWUP.md) covers January–June 2013. The [December 19 plan](EXTENSION_PLAN.md) covers the subsequent half-year and the separate Seoul fault audit. Both are local plans. The earlier Seoul rental comparison was exploratory. We never fit or score a new model on the original DC test block. The [evidence guide](EVIDENCE.md) gives the method, scope and output for each check.

- The rolling profile tied full boosting at 166 hits. Its additional coverage relative to the day-type schedule was 4.38 starts/day, with a 95% interval of −0.63 to 10.16.
- On 350 development dates, adding a prior-day precipitation forecast lowered count MAE by 16.6. The gain of 4.7 covered starts/day had a 95% interval of −3.5 to 14.0.
- On 80 Seoul dates, the locally fitted full model reduced MAE by 256.1 versus the local day-type schedule but covered 102.5 fewer starts per day (95% interval 42.8 to 166.9 fewer). Only 63 of 80 dates reached the daily target, one short of the 80% gate.
- On 181 DC dates in January through June 2013, both adapted models reached the target on 148 days. Adding the six-hour forecast reduced MAE by 18.4 (8.0 to 29.0) but its daily coverage gain was 0.2 (−24.4 to 24.1).
- The [new weather and trip replay](results/dc13_h2_gains.csv) covers all 184 days of July–December 2013. Without refitting on later dates, the day-type schedule covered 16.84 more starts/day than adapted C (95% interval 5.95 to 31.57). Adding a precipitation forecast lowered MAE by 20.61, but hits fell from 155 to 139.
- The [Seoul fault audit](results/fault_levels.csv) aligns 7,981 registrations to 1,280 service hours. Day type covered 23.50 reports/day, profile 22.85 and C 21.25. The rates in competing hours differed by 1.45 reports per 1,000 starts (0.45 to 2.47). Registration times can differ from rental and incident times.
- In [nested validation](results/nested_evaluation.csv) each training prefix has its own tuning. Replacing four weather variables with four history variables at a fixed width of 11 saved 4.41 starts/day on average, with fold SD 10.58. The five folds share training data.
- The 57 wet test dates and the 114 wet validation dates are disjoint. C had five more hits than day type on wet test dates and the same number on dry dates. Neither validation model met the gate on wet dates.
- Holding total costs equal, a 0.93% relative reduction in contacts per start during the hours unique to C could offset the entire 256-start gain. Twelve months of [NYC reports](data/citibike_2017.csv) cannot measure that hourly difference for DC.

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
python src/exhibits.py
python -m unittest discover -s tests -v
```

The required inputs and saved outputs are included. See [data sources](data/README.md) for the original files and optional rebuild of the hourly DC and Seoul inputs. Running the full perturbation audit rebuilds the feature frame 698 times and may take a few minutes. Model fitting needs no network or GPU. To audit the published outputs without fitting, run just the unit tests and `python src/verify.py`. The original study committed the [frozen settings](results/design.json) and pipeline before one test run. The test command replays that design and checks hashes. It does not tune on test. Outputs are overwritten in place. Run in a fresh clone to preserve your own work.

- [Features](src/features.py) builds all windows on a complete calendar, using previous dates for weather and counts.
- [Validation](src/experiment.py) uses five whole-date forward folds, each with three inner folds. See [search records](results/search.csv) and [fold scores](results/cv.csv).
- [Audit](src/audit.py) computes block intervals and permutation effects. In [intervals.csv](results/intervals.csv) row C gives C's level. Other rows give that method minus C. Realized weather in [context.csv](results/context.csv) is diagnostic only.
- [Window predictions](results/predictions.csv), [top errors](results/errors.csv) and [importance](results/importance.csv) back the paper. [Exhibits](src/exhibits.py) regenerates the plots and score tables.

## Paper

Use Tectonic 0.17 or XeLaTeX with BibTeX in `paper/`. Compile `review.tex` with the included ACL style. The build uses Times New Roman when available, otherwise TeX Gyre Termes. A font change can alter pagination. The public source intentionally excludes identities and student IDs. The named copy stays outside this repository. Page 6 lists the eight members' responsibilities and the team's AI use statement.

To reproduce only the evening revision from the saved results, start at `python src/decision_checks.py` and continue through the tests in the command block. This recalculates the thresholds, precision, forecast gaps and Seoul replay without fitting. To include the earlier nested checks, start at `python src/nested_review.py`.

The two UCI datasets use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The hourly fault counts derive from the [Seoul Metropolitan Government fault register](https://data.seoul.go.kr/dataList/OA-15644/A/1/datasetView.do) under KOGL Type 1. See [attribution and checksums](data/README.md). The ACL style files come from the [ACL template](https://github.com/acl-org/acl-style-files).

