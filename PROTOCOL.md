# Evaluation plan before the test run

At the end of the 21:00 hour, choose one of 15 two-hour shifts for tomorrow.
We assume a system-wide support service with equal cost per shift and a constant
chance of needing help per rental. The utility is the number of recorded starts
inside the selected shift. This is a staffing simulation, not a measured service effect.

- Forecast each count by squared-error regression and choose its maximum, breaking ties early.
- Minimize mean daily regret (best actual count minus the count at our choice).
  Report two-hour count MAE and the fraction of dates reaching at least 90% of the best count.
  For a pilot scenario tolerate a shortfall above 10% on at most one day in five.
  The 80% gate measures reliability. Use a simpler qualifying schedule unless the model
  shows a clear reduction in regret over the leading rule. These are hypothetical preferences.
- H1. Work status separates peak times. A schedule split by work status should reduce regret
  relative to a single fixed schedule.
- H2. Separating a matched day's window share (28-day mean) and volume (14-day mean)
  should lower count error compared with a raw model augmented only by last week's window.
  A smaller count error need not imply a better shift. Compare the share-times-volume rule as well.
- H3. Last week's count should add little to the matched profile because they share signal.
  Check the full method against the version dropping last week. Examine joint permutation
  to understand redundancy.
- Restrict development to complete daytime menus before 2012-07-01 after 28 calendar days
  of warm-up. Use 5 expanding evaluations of 70 whole dates, each with 3 inner evaluations
  of 28 dates. Repeat inner selection on training dates for refitting. See results/design.json
  for the locked protocol and source hashes. All features and rankings use past information.
  C is the focal model by design, even if a control wins.
- Score July through December 2012 once after freezing. Keep weights fixed.
  Update trailing history with completed observations only. Use paired circular blocks
  of 7 complete dates (14 for sensitivity), 5,000 resamples, 95% percentile intervals,
  and full versus the validation leader in regret as the primary contrast. Treat other
  comparisons as descriptive. Inspect work status and realized precipitation codes as diagnostic
  slices. Report the largest absolute count errors and high-regret decisions separately.

