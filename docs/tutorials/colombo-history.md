# Reproduce the Colombo historical report

This is a historical NOAA record example, not a forecast or farming advice.
The separately retrieved NODD copy is the sole observation source. Bulk files,
original discovery records and retrieval receipts remain outside Git.

## Frozen answer

Station CEM00043466, COLOMBO, 6.9000 N / 79.8670 E, elevation 7 m.
NOAA record dates 2020-01-01 through 2020-01-07 inclusive:

| Date | Tenths of mm | mm |
| --- | ---: | ---: |
| 2020-01-01 | 0 | 0.0 |
| 2020-01-02 | 0 | 0.0 |
| 2020-01-03 | 1123 | 112.3 |
| 2020-01-04 | 0 | 0.0 |
| 2020-01-05 | 18 | 1.8 |
| 2020-01-06 | 0 | 0.0 |
| 2020-01-07 | 0 | 0.0 |

Add integers first: 1123 + 18 = 1141 tenths; divide once by 10 = **114.1 mm**.
Coverage is 7/7. Measurement and quality flags are blank; source flag is S.
Observation time was not supplied. Dates are NOAA record dates; they do not
establish a Sri Lankan midnight-to-midnight interval. S denotes GSOD derived
from hourly synoptic GTS reports; precipitation can differ substantially from
true daily observations. Blank quality flags do not guarantee accuracy.
Soil moisture is unavailable.

## Source and reuse basis

The packaged `apps/agriflow/data/colombo-source.json` records the exact retrieval
URL, UTC retrieval time, source/fixture SHA-256 and reproducible extraction.
Use [NOAA's NODD catalog](https://www.noaa.gov/nodd/datasets) and the
[NOAA-managed GHCN registry](https://registry.opendata.aws/noaa-ghcn/).
That distribution publishes CC0-1.0; the owner explicitly selected it for this
public repository, downloadable packages and intended commercial reuse.
[CC0](https://creativecommons.org/publicdomain/zero/1.0/) permits reuse in any
medium for rights the affirmer holds, with no warranty of other rights.
Credit NOAA/NCEI and the dataset citation in the manifest; do not imply NOAA
endorsement. This extracted subset is a transformation, not the original file.

The [older CDO notice](https://www.ncei.noaa.gov/pub/data/cdo/documentation/GHCND_documentation.pdf)
contains non-US commercial/re-export restrictions. No explicit reconciliation
or station-origin rights confirmation was found. This discrepancy remains
unresolved; the selected basis is the separately acquired NODD CC0 copy.
The original 114.1 mm .dly/API discovery evidence remains external and unchanged.

Daily format/flag definitions: [NCEI GHCN-Daily readme](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt).
Do not spread MDPR/DAPR multi-day accumulations across dates or silently convert
trace precipitation to an exact zero. This example requires blank M/Q flags.
