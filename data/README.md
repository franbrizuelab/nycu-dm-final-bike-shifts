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
