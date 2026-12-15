# Do better rental forecasts pick better shifts?

**NYCU Data Mining, Fall 2026, Team G13. Revised December 15.** At 22:00, a hypothetical bike-share help desk chooses one two-hour shift for tomorrow. We replay 15 choices per day using [Capital Bikeshare counts from UCI](data/README.md). Rental starts are a proxy for support demand. We do not observe contacts or unmet demand.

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

The original design, predictions and daily decisions are unchanged. The additional checks use saved predictions, DC development dates, or an independent Seoul dataset. The forecast extension never scores a new model on the DC test dates. The [evidence guide](EVIDENCE.md) gives the method, scope and output for each check.

- The rolling profile tied full boosting at 166 hits. Its additional coverage relative to the day-type schedule was 4.38 starts/day, with a 95% interval of −0.63 to 10.16.
- On 350 development dates, adding a prior-day precipitation forecast lowered count MAE by 16.6. The gain of 4.7 covered starts/day had a 95% interval of −3.5 to 14.0.
- On 80 complete Seoul dates, the profile reduced count MAE by 245.9 relative to local day-type means. Its average regret increased by 10.3, with an interval spanning zero.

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
python src/exhibits.py
python -m unittest discover -s tests -v
```

The three data sources are included. Running the full perturbation audit rebuilds the feature frame 698 times and may take a few minutes. Model fitting needs no network or GPU. To audit the published outputs without fitting, run just the unit tests and `python src/verify.py`. The original study committed the [frozen settings](results/design.json) and pipeline before one test run. The test command replays that design and checks hashes. It does not tune on test. Outputs are overwritten in place. Run in a fresh clone to preserve your own work.

- [Features](src/features.py) builds all windows on a complete calendar, using previous dates for weather and counts.
- [Validation](src/experiment.py) uses five whole-date forward folds, each with three inner folds. See [search records](results/search.csv) and [fold scores](results/cv.csv).
- [Audit](src/audit.py) computes block intervals and permutation effects. In [intervals.csv](results/intervals.csv) row C gives C's level. Other rows give that method minus C. Realized weather in [context.csv](results/context.csv) is diagnostic only.
- [Window predictions](results/predictions.csv), [top errors](results/errors.csv) and [importance](results/importance.csv) back the paper. [Exhibits](src/exhibits.py) regenerates the plots and score tables.

## Paper

Use Tectonic 0.17 or XeLaTeX with BibTeX in `paper/`. Compile `review.tex` with the included ACL style. The build uses Times New Roman when available, otherwise TeX Gyre Termes. A font change can alter pagination. The public source intentionally excludes identities and student IDs. The named copy stays outside this repository. Page 6 lists the eight members' responsibilities and the team's AI use statement.

The two UCI datasets use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [attribution and checksums](data/README.md). The ACL style files come from the [ACL template](https://github.com/acl-org/acl-style-files).

