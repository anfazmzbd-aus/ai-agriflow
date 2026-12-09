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


## Run it offline

Prepare dependencies once with the existing lockfiles (setup may need network):

```powershell
uv sync --locked --extra dev --python 3.13
cd agriflow-nextjs
npm ci
npm run build
npm run start -- --hostname 127.0.0.1 --port 3043
```

Open `/dashboard`, choose **Load historical report**. Expect COLOMBO,
CEM00043466, the seven rows above, coverage 7/7 and total 114.1 mm. No data is
downloaded at runtime. The separate fictional action still offers both Sprint 5
scenarios with their original values and empty-POST contracts.

From the project root, reproduce the same report without a browser:

```powershell
uv run python -m apps.agriflow.historical_demo --workflow agriflow.historical_rainfall
uv run python -m apps.agriflow.browser_demo
uv run python -m apps.agriflow.browser_demo --scenario alternate
```

The application explicitly selects a stable catalog ID; validation and integer
aggregation execute as real LangGraph nodes via the adapter. Native synthetic
workflows retain their original runtime. Catalog selection is not a planner;
no planner or durable LangGraph recovery is claimed by this demonstration.

`POST /api/reports/colombo` accepts an empty body with no query. It uses a fixed
application-owned Python invocation and shares one child admission per Node
process with the fictional endpoint. GET is 405; invalid input is 400 before
launch; busy is 409, execution/integrity error 502, timeout 504. Shared admission
is local to one process, not a distributed deployment limit.

Complete and incomplete observation reports use HTTP 200, schema_version 1,
workflow `agriflow.historical_rainfall`, execution `langgraph`, data_mode
`historical`. Incomplete reports have status `incomplete`, reasons, seven dated
slots and null total_mm/total_tenths_mm. They are data outcomes, not execution
errors. Only unique daily PRCP records with nonnegative integer values, blank
M/Q flags, source S and absent observation time are accepted by this frozen
example. Other stations/dates, duplicates, traces, missing values, flags,
MDPR/DAPR accumulations and unsupported metadata are rejected for aggregation.
No partial total is displayed. Invalid fixture bytes fail the checksum guard
and produce no report. Explicit retry clears stale output and can recover.

To reproduce extraction from a separately retained bulk CSV, use Python's
`csv.reader`, select ID CEM00043466, element PRCP and inclusive dates
20200101..20200107, preserve all eight fields and original order, omit the header,
join comma-separated rows with LF and a final LF, encode UTF-8. Check SHA-256
against the packaged manifest before use. No original API/.dly observation is
used to build this fixture. The download is not included in source archives.

Installed-package acceptance is run from an external fresh Python 3.13 wheel
environment using `tests/packaging/verify_installed_workflow.py` with `-I -X utf8`.
It checks installed resource hashes, real graph output, both synthetic outputs,
archive hygiene and source correspondence. The sdist dashboard is tested after
fresh extraction with its own locked Python and npm environments.
