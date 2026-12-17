# Additional analyses after the second review

These checks do not change the locked DC study in PROTOCOL.md. The DC test, Seoul rule outcomes and earlier weather validation were already known. Comparisons added here are exploratory. This is a local design note, not a public registration.

## January through June 2013 in Washington

Plan written before retrieving the 2013 trip file. Use the next six calendar months, without further tuning, to test the weather explanation on previously unused rental outcomes. The new source counts published trip starts and can differ from the UCI series. Use all 15 two-hour shifts on each date with 16 recorded service hours. Do not infer a zero from an absent hour. Count trips by local start, treating weekdays except Jan 1, Jan 21, Feb 18 and May 27 as workdays. Use the previous 28 calendar days of UCI history to bridge New Year.

Train on the same 516 pre-July 2012 dates. Use intervening days for rolling history only. Keep the original C settings (four leaves) in both boosted arms, fit once and update histories only. Match the prior evening weather source across years using routine DCA airport observations of temperature, humidity, wind and recorded precipitation at 21 local time. A trace counts as recorded precipitation. Use the last available earlier observation for gaps in continuous fields. Replace the UCI sky code with this recorded-precipitation indicator. Compare this adapted model with itself plus the same archived six-hour GFS probability as in development, at the prior 12 UTC run. Also score the original day-type and rolling-profile rules for context.

Report paired daily regret, 90% hits, window MAE and seven-date circular block intervals (5,000 draws, seed 1312). The comparison of interest is adapted C minus adapted C plus the forecast, in missed starts per day. After scoring, test whether the base model overpredicts more when either hour records precipitation. Compare mean forecast minus actual within the same start and day type, weighting by the distribution of flagged windows. Exclude a window from this diagnostic if either hour lacks precipitation data. Resample dates and recompute the contrast. The association is observational. Realized conditions never choose a shift.

## Additional analyses of earlier samples

Reproduce the two Seoul rules on the same dates, add a local refit of all 15 inputs with the DC C settings and evaluate against both. Report DC sensitivity to the number of selected inputs on the original development folds, the hit thresholds, the assumed cost and the probability of contact. Examine aggregated monthly Citi Bike calls and rides as indirect evidence only. No staffing costs or hour-level contact outcomes are observed in this study.
