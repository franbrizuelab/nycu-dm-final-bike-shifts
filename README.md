# Do better rental forecasts pick better shifts?

**NYCU Data Mining, Fall 2026, Team G13. Revised December 17.** At 22:00, a hypothetical bike-share help desk chooses one two-hour shift for tomorrow. We replay 15 choices per day using [Capital Bikeshare counts from UCI](data/README.md). Rental starts are a proxy for support demand. We lack hourly DC contacts, wage rates and unmet demand. We check the proxy separately against aggregate call totals from New York.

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

A day is near peak if the chosen window includes at least 90% of the starts in the best two-hour window. Missed starts are the difference from that best window. Full minus day-type **coverage** was +1.41 starts/day (paired seven-date block bootstrap, 95% CI −3.49 to +6.11). A simpler schedule clears the hypothetical 80% hit-rate target. The pilot would need actual contacts and labor costs to validate this proxy.

## Follow-up analyses

The original design, predictions and daily decisions are unchanged. The [follow-up design](FOLLOWUP.md) separates the original test, analyses of previously seen dates and a new six-month period. We never fit or score a new model on the original DC test block. The [evidence guide](EVIDENCE.md) gives the method, scope and output for each check.

- The rolling profile tied full boosting at 166 hits. Its additional coverage relative to the day-type schedule was 4.38 starts/day, with a 95% interval of −0.63 to 10.16.
- On 350 development dates, adding a prior-day precipitation forecast lowered count MAE by 16.6. The gain of 4.7 covered starts/day had a 95% interval of −3.5 to 14.0.
- On 80 Seoul dates, the locally fitted full model reduced MAE by 256.1 versus the local day-type schedule but covered 102.5 fewer starts per day (95% interval 42.8 to 166.9 fewer). Only 63 of 80 dates reached the daily target, one short of the 80% gate.
- On 181 new DC dates in January through June 2013, both adapted models reached the target on 148 days. Adding the six-hour forecast reduced MAE by 18.4 (8.0 to 29.0) but its daily coverage gain was 0.2 (−24.4 to 24.1).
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
python src/exhibits.py
python -m unittest discover -s tests -v
```

The required inputs and saved outputs are included. See [data sources](data/README.md) for the original files and optional rebuild of the aggregated 2013 inputs. Running the full perturbation audit rebuilds the feature frame 698 times and may take a few minutes. Model fitting needs no network or GPU. To audit the published outputs without fitting, run just the unit tests and `python src/verify.py`. The original study committed the [frozen settings](results/design.json) and pipeline before one test run. The test command replays that design and checks hashes. It does not tune on test. Outputs are overwritten in place. Run in a fresh clone to preserve your own work.

- [Features](src/features.py) builds all windows on a complete calendar, using previous dates for weather and counts.
- [Validation](src/experiment.py) uses five whole-date forward folds, each with three inner folds. See [search records](results/search.csv) and [fold scores](results/cv.csv).
- [Audit](src/audit.py) computes block intervals and permutation effects. In [intervals.csv](results/intervals.csv) row C gives C's level. Other rows give that method minus C. Realized weather in [context.csv](results/context.csv) is diagnostic only.
- [Window predictions](results/predictions.csv), [top errors](results/errors.csv) and [importance](results/importance.csv) back the paper. [Exhibits](src/exhibits.py) regenerates the plots and score tables.

## Paper

Use Tectonic 0.17 or XeLaTeX with BibTeX in `paper/`. Compile `review.tex` with the included ACL style. The build uses Times New Roman when available, otherwise TeX Gyre Termes. A font change can alter pagination. The public source intentionally excludes identities and student IDs. The named copy stays outside this repository. Page 6 lists the eight members' responsibilities and the team's AI use statement.

For the second revision alone, run `python src/additional_checks.py`, `python src/transfer.py`, `python src/exhibits.py` and the tests against the saved inputs. The first command uses existing decisions for all July–December 2012 comparisons. The second writes separate Seoul and 2013 files and does not change the original Seoul or DC results.

The two UCI datasets use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [attribution and checksums](data/README.md). The ACL style files come from the [ACL template](https://github.com/acl-org/acl-style-files).

