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
and 80 form the September–November comparison. All rules and the local refit of C share those dates. The prior evening's 21:00 rain or snow indicator replaces the UCI sky code. The temperature, humidity and wind use local units. The comparison tests a portable feature design, with all coefficients estimated locally.

## Washington precipitation forecasts

The National Weather Service GFS Model Output Statistics forecasts for KDCA were obtained
on December 15, 2026 via the [Iowa Environmental Mesonet archive](https://mesonet.agron.iastate.edu/mos/fe.phtml)
at Iowa State University. The [download query](https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?station=KDCA&model=GFS&sts=2011-01-01T00:00Z&ets=2013-01-01T00:00Z&format=csv)
returned 61,446 rows. Original CSV SHA-256 was
`28c0e0a0f47b5876731a5844b5a50209b9bf6092f962abd8385791c7d43e6fca`.

The original forecast check uses a development-period extract. To recreate `kdca_p06.csv` from the downloaded CSV, parse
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


## New DC period, January through June 2013

All three archives below were accessed December 17, 2026. Save them with the given names in an input folder. Running `python src/prepare_replay.py INPUT_FOLDER --destination REBUILD_FOLDER` regenerates the four compact CSV inputs for comparison, including full DST conversion of UTC observations to America/New_York. The model and unit tests use the included aggregates offline. The upstream server can revise a weather archive after retrieval.

| File | Source | SHA-256 at retrieval |
| --- | --- | --- |
| trip.zip | [Capital Bikeshare 2013 trips](https://s3.amazonaws.com/capitalbikeshare-data/2013-capitalbikeshare-tripdata.zip) | `722a0ac4900f66a4dc93a8460e6cf36b9d94431fd096302c61db178a331fbdd4` |
| obs2.csv | [Iowa Environmental Mesonet, DCA routine reports](https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=DCA&data=tmpf&data=relh&data=sknt&data=p01i&year1=2011&month1=1&day1=1&year2=2013&month2=7&day2=2&tz=Etc%2FUTC&format=onlycomma&latlon=no&elev=no&missing=M&trace=T&direct=no&report_type=3) | `961ad78ec090f2c0b54e81b334c61b4ce17bae08cdf8481b6e2859adfd79aef1` |
| mos.csv | [Iowa Environmental Mesonet, KDCA GFS forecasts](https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?station=KDCA&model=GFS&sts=2012-06-30T00:00Z&ets=2013-07-01T00:00Z&format=csv) | `8f0da6aea339f5ac9180e45c21b726086f10140e6a5d0777ef5bf85a0ee96641` |

- [Capital Bikeshare system data](https://capitalbikeshare.com/system-data) provide trip records for the 2013 replay. We read only the local start timestamps for quarters 1 and 2. Of 1,133,129 trips, 1,052,970 began in the 2,896 service hours. `dc2013_hourly.csv` contains only counts by hour. No station, bike or trip records are included. Source filters may differ from the UCI counts. All 181 service menus are complete.
- `dca_evenings.csv` contains the latest routine DCA readings in the local 21:00 hour. Temperature is in degrees Fahrenheit, humidity in percent and wind in knots. Missing continuous variables carry the most recent earlier value. The fourth weather variable indicates a positive or trace report. Missing precipitation groups are coded as no report and can include unobserved events, especially in 2011. This is a limitation of the adapted model. The frozen main experiment uses the original UCI variables.
- `kdca_p06_2013.csv` contains 724 estimates from the prior 12 UTC cycles at 24, 30, 36 and 42 hours. We use the same hourly alignment as above. No forecasts from the intervening July–December 2012 period are needed to fit or score the extension.
- `dca_after_scoring.csv` contains the hourly precipitation record for diagnostics only. The [IEM documentation](https://mesonet.agron.iastate.edu/request/download.phtml) defines the accumulation since the previous hourly reset. Observations typically fall near minute 52. This is an approximation to precipitation during a rental hour. A trace or measurable precipitation in either hour defines exposure. Six windows lack complete measurements. Exclude them only from this diagnostic.

## NYC service calls

`citibike_2017.csv` is a 12-row transcription of monthly total trips from Ridership and total customer service calls from Customer Service Reporting in the [Citi Bike operating reports](https://citibikenyc.com/system-data/operating-reports). Each row links to its original PDF. We calculate calls per 1,000 by dividing the reported counts directly. These values may differ from the reports' rounded per-100 rates. January and March list identical call totals, which we retain as published. The data give indirect context only. Callers may be prospective riders and contacts may occur well after a start. The city, period and time resolution all differ from the DC replay.
