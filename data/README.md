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


## DC trips, January through June 2013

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

## NYC service calls in the earlier analysis

`citibike_2017.csv` is a 12-row transcription of monthly total trips from Ridership and total customer service calls from Customer Service Reporting in the [Citi Bike operating reports](https://citibikenyc.com/system-data/operating-reports). Each row links to its original PDF. We calculate calls per 1,000 by dividing the reported counts directly. These values may differ from the reports' rounded per-100 rates. January and March list identical call totals, which we retain as published. The data give indirect context only. Callers may be prospective riders and contacts may occur well after a start. The city, period and time resolution all differ from the DC replay.


## December 19 data sources

The six new hourly extracts are included for offline reproduction. To recreate them, keep these four original files in a **separate input folder**. The two halves of the DC study use different queries named `mos.csv`. Install `openpyxl==3.1.5` in addition to the project requirements only to rebuild the spreadsheet extract. Run `python src/prepare_extension.py INPUT_FOLDER --destination REBUILD_FOLDER` from the repository root. The script verifies the four SHA-256 values before reading the inputs.

| File | Source | SHA-256 at retrieval |
| --- | --- | --- |
| seoul_faults.xlsx | [Seoul Open Data Plaza OA-15644](https://data.seoul.go.kr/dataList/OA-15644/A/1/datasetView.do), workbook 7 | `80ef681bdecfa70bc0d28afb40171bc3e16e7c9ae52f90dab038538749e5bb74` |
| trip.zip | [Capital Bikeshare 2013](https://s3.amazonaws.com/capitalbikeshare-data/2013-capitalbikeshare-tripdata.zip), same archive as above | `722a0ac4900f66a4dc93a8460e6cf36b9d94431fd096302c61db178a331fbdd4` |
| obs.csv | [Iowa Environmental Mesonet DCA observations](https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=DCA&data=tmpf&data=relh&data=sknt&data=p01i&year1=2011&month1=1&day1=1&year2=2014&month2=1&day2=2&tz=Etc%2FUTC&format=onlycomma&latlon=no&elev=no&missing=M&trace=T&direct=no&report_type=3) | `04145fbdfc3446e0ec6432b467bf77fc8f6ecc14c958899e83572a03679036b4` |
| mos.csv | [Iowa Environmental Mesonet KDCA GFS forecasts](https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?station=KDCA&model=GFS&sts=2013-06-29T00:00Z&ets=2014-01-01T00:00Z&format=csv) | `08429fd39bd3e51c553f2d3f7082c1bbb384862ad2ad91cd0ce1e0ae7e294384` |

### Seoul fault registrations

Source and attribution to the **Seoul Metropolitan Government**, [서울시 공공자전거 고장신고 내역](https://data.seoul.go.kr/dataList/OA-15644/A/1/datasetView.do), Seoul Open Data Plaza, KOGL Type 1 (attribution). On December 19 we selected the historical file `서울시 공공자전거 고장신고 내역_2015_2020.10.xlsx` and aggregated its first sheet by local registration hour. The archive has 181,592 rows. The supplied `seoul_faults_hourly.csv` contains only counts and hourly timestamps. There are no bike identifiers in the extracts.

- Keep September 1 to November 30, 2018, inclusive. For each clock hour, `rows` counts all fault codes and `tickets` counts distinct pairs of bicycle and registration timestamp to the second. This treats simultaneous codes for one bicycle as one report. Faults logged later can form separate reports. The 91 × 24 grid includes zeroes when no record occurs in an hour. A reporting outage could therefore look like a quiet hour.
- Across all hours, 13,233 rows yield 12,079 distinct registrations. Keep the same 80 operating dates and 16 service hours as the existing Seoul comparison. That leaves 8,713 codes and 7,981 reports. Each of the 80 daily report peaks exceeds zero. No matched city records identify individual riders or link a particular rental to a particular fault.
- The reported ratios divide registrations by starts in the same hours. A registration can follow the incident or its associated rental. The ratios measure workload timing at system level. We have no handling times, queue lengths, labor cost data or other types of request.

### DC trips and weather, July through December 2013

We used only the last two quarters of the original trip archive for these outcomes. The new IEM queries were retrieved December 19. The prior section describes the weather units, daylight saving conversion and six-hour forecast windows. The first two quarters supply recent history for July. All models use the original 516 training dates through June 2012.

- `dc13_h2_hourly.csv` holds 1,310,725 service starts out of 1,422,412 recorded trips. Each of the 184 dates has 16 service hours, hence 2,760 candidate windows.
- `dc13_h2_evenings.csv` stores 21:00 observations from the booking evening. `dca_afternoon.csv` gives a precipitation flag at 14:00 on prior dates including the training period. Missing precipitation groups again give a zero flag. Only the booking day's value is used for a shift on the next day.
- `dc13_h2_forecasts.csv` gives 736 archived forecasts from the previous day's 12 UTC cycle. All 184 dates have four valid period ends each. `dc13_h2_postscore.csv` gives observed precipitation during service for subgroup summaries only. We count trace or positive amounts as wet and require 16 measured hours to classify a day as dry. Four dates in this half and one in the previous half lack enough data for either label. They remain in the overall analysis.

## July–December 2014 follow-up

This analysis uses public [Capital Bikeshare system data](https://capitalbikeshare.com/system-data) and [Iowa Environmental Mesonet routine observations](https://mesonet.agron.iastate.edu/request/download.phtml). The source files were retrieved December 21, 2026, after the [local follow-up plan](../FOLLOWUP_2014.md) was recorded. Only aggregate hourly counts and prior-evening station summaries are included. No trip identifiers are needed.

For an optional rebuild, save the following originals to a separate folder and run `python src/prepare_2014.py INPUT_FOLDER --destination REBUILD_FOLDER`. The program checks the original source hashes before reading the data. Later revisions to the upstream archives may differ. The paper and tests use the included aggregate files offline.

| Local name | Public source | SHA-256 as retrieved |
| --- | --- | --- |
| trips.zip | [2014 Capital Bikeshare trip data](https://s3.amazonaws.com/capitalbikeshare-data/2014-capitalbikeshare-tripdata.zip) | `7467d6b356ba527b4e1b1d77d4bb5581c026736c67910c7a6215124a140fbdd9` |
| dca14.csv | [Iowa Environmental Mesonet, routine DCA reports](https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=DCA&data=tmpf&data=relh&data=sknt&data=p01i&year1=2014&month1=6&day1=27&year2=2015&month2=1&day2=2&tz=Etc%2FUTC&format=onlycomma&latlon=no&elev=no&missing=M&trace=T&direct=no&report_type=3) | `5b852a4a07be91b6f24e2ec907e56972f12613505547918383ad718cca669a5c` |

- [Hourly starts](dc14_hourly.csv) use only the local start timestamp. They cover 06:00–21:59 on January 1 and June 3–December 31. June 3–30 provides 28 days of history. January 1 supplies the 364-day lag for December 31. The other annual references come from [the earlier archive](dc13_h2_hourly.csv). The 184 evaluation dates have all 2,944 required hours and 1,510,162 starts. A lack of recorded trips could indicate missing data or genuine zero activity. No date needed that distinction here.
- [Weather](dc14_evenings.csv) uses the last routine DCA report in the prior 21:00 local hour. Convert UTC timestamps to America/New_York before extracting those readings. Fields match the 2013 replay. Missing continuous measurements use earlier reports. Trace or positive precipitation is coded 1. The scheduled evening reports on August 8 and September 5 were absent. We carried forward the preceding available evening for the next day's forecast. Neither following evening enters the calculation.
- We used the [OPM ordinary holiday schedule for 2014](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/) to label July 4, September 1, October 13, November 11, November 27 and December 25. [Executive Order 13682](https://www.govinfo.gov/content/pkg/CFR-2015-title3-vol1/pdf/CFR-2015-title3-vol1-eo13682.pdf) was issued on December 5 and provided for a federal closure on December 26 with exceptions. The closure sensitivity changes just one decision of the day-type rule and leaves all standard forecasts intact.
- SHA-256 after normalizing line endings to LF is `762090f064effcf965b5aa965a27bda7754a8418a5f91763e7b48fe0e00a92be` for hourly counts and `c2013b5d314e4c7dd42df6e9c1a1c505da6287e125eed43bffa08deba47d8ec5` for evening observations.

## Recent DC data, December 2021 through November 2025

Retrieved December 22, 2026. SHA-256 values of every original are in [recent_dev_sources.csv](recent_dev_sources.csv).
Save the originals as listed there and run `python src/prepare_recent.py INPUT_FOLDER --period dev`.
Only aggregates are included here: no ride, bike or station records.

- `recent_dev_hourly.csv`: 20,618,662 trips by local start hour, with the number by casual riders and on electric bikes.
  Source: monthly files from [Capital Bikeshare system data](https://capitalbikeshare.com/system-data). Repeated ride ids within a file are counted once.
- `recent_dev_forecasts.csv`: National Blend of Models text forecasts (NBS) for KDCA from the
  [Iowa Environmental Mesonet MOS archive](https://mesonet.agron.iastate.edu/mos/fe.phtml). For each service date we keep the
  newest run at least four hours before 22:00 the night before, normally 19 UTC. The archive gives run times, not receipt times.
  Temperatures are °F, wind knots, sky and p06 percent, q06 hundredths of an inch over six hours.
- `recent_dev_weather.csv`: routine DCA observations from the same archive. Models use only the previous evening's 21:00 hour.
  Precipitation during service hours labels wet days for reporting only.

### Test year, December 2025 through November 2026

Retrieved December 22, 2026, after the protocol was committed. The three `recent_test_*` files have the same sources and fields as above:
6,314,263 trips, all 365 days complete, with no missing forecasts. SHA-256 values are in [recent_test_sources.csv](recent_test_sources.csv).
Rebuild with `python src/prepare_recent.py INPUT_FOLDER --period test`. The 2026 forecast archive uses 18 UTC runs instead of 19 UTC.
