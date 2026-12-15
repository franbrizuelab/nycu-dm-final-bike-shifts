# Archived data

Hadi Fanaee-T (2013). [Bike Sharing](https://doi.org/10.24432/C5W894).
UCI Machine Learning Repository, dataset 275. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
[Download the original ZIP](https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip).

We redistribute the original ZIP unchanged under its data license. Its SHA-256 is
`b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401`.
The pipeline uses hour.csv inside it. UCI provides 2011–12 Capital Bikeshare counts
for the Washington, DC area and associated weather and calendar fields. The accompanying
Readme.txt describes the variables. The weekday field uses 0 for Sunday.

We derive overlapping two-hour windows, lagged summaries, predictions and daily scores.
These derived data retain the same attribution and license. Missing hours remain unknown.
Refer to the dataset's associated article, H. Fanaee-T and J. Gama,
[Event labeling combining ensemble detectors and background knowledge](https://doi.org/10.1007/s13748-013-0040-3),
for context about the source.

## Seoul rentals

S. Easwaramoorthy (2020). [Seoul Bike Sharing Demand](https://doi.org/10.24432/C5F62R).
UCI Machine Learning Repository, dataset 560, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The [original ZIP](https://archive.ics.uci.edu/static/public/560/seoul+bike+sharing+demand.zip)
is provided unchanged as `seoul.zip`. SHA-256 is
`139e9908f0a3544bb222386855c9ce107e96467306bb8e4ce936aab59e7baac4`.
Derived two-hour windows, status filters and scores use the same license.
The 8,760 records run from December 2017 through November 2018. Of 365 calendar dates,
28 supply initial history, 13 had non-operational service hours, 244 fit the day-type rule
and 80 form the September–November comparison. Both rules share those dates.

## Washington precipitation forecasts

The National Weather Service GFS Model Output Statistics forecasts for KDCA were obtained
on December 15, 2026 via the [Iowa Environmental Mesonet archive](https://mesonet.agron.iastate.edu/mos/fe.phtml)
at Iowa State University. The [download query](https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?station=KDCA&model=GFS&sts=2011-01-01T00:00Z&ets=2013-01-01T00:00Z&format=csv)
returned 61,446 rows. Original CSV SHA-256 was
`28c0e0a0f47b5876731a5844b5a50209b9bf6092f962abd8385791c7d43e6fca`.

Only a development-period extract is included. To recreate `kdca_p06.csv` from the downloaded CSV, parse
`runtime` and `ftime` as UTC. Keep the 12 UTC cycles from January 28, 2011 through June 29, 2012
and forecast leads 24, 30, 36 and 42 hours. Select `runtime,ftime,p06` with P06 in [0,100].
Remove identical triples, sort by run then valid time and write the probability as a whole percentage.
The extract has 519 × 4 = 2,076 rows with one value per run and period end. The SHA-256 of the LF-terminated
file is `0e3518d5a38133b0835311b7d6ae9b68bef03bab6e73698f5323517d5ec80b1b`.

P06 is the probability of precipitation in the six hours **ending** at the given time.
For local start hour h, assign the forecast for the block containing [h,h+1), then do
the same for h+1 and average. Convert America/New_York to UTC with daylight saving rules.
The cycle time precedes the previous local evening's 22:00 decision by 14 or 15 hours.
[Ghirardelli and Glahn (2010)](https://doi.org/10.1175/2010WAF2222312.1)
describe a typical four-hour release lag. We assume normal dissemination because the archive
provides run times rather than the dispatcher's actual receipt times.
