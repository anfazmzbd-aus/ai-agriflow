"""Offline historical observations: strict validation, integer aggregation."""

from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass
from datetime import date, timedelta
from importlib.resources import files

STATION = "CEM00043466"
DATES = tuple((date(2020, 1, 1) + timedelta(days=n)).isoformat() for n in range(7))
FIXTURE_SHA256 = "0c25d7996e4315ac2ebb506b15151a91bdf9c9c0744fa6d13f893850aebe689e"
CITATION = (
    "Menne et al. (2012), GHCN-Daily Version 3; CEM00043466, 2020-01-01 through "
    "2020-01-07. Accessed 2026-12-09. https://doi.org/10.7289/V5D21VHZ"
)
CAVEATS = (
    "Historical NOAA record dates; not a forecast or farming recommendation.",
    "Source S: GSOD derived from hourly synoptic GTS reports; precipitation may "
    "differ substantially from true daily observations.",
    "Observation time was not supplied; local midnight-to-midnight dates are not established.",
    "Blank quality flags do not guarantee accuracy. Soil moisture is unavailable.",
)


class FixtureIntegrityError(ValueError):
    """Packaged bytes do not match the separately verified NODD subset."""


@dataclass(frozen=True, slots=True)
class Observation:
    """One unmodified NODD CSV record; amount is integer tenths of mm."""

    station: str
    record_date: str
    element: str
    amount: int
    measurement: str = ""
    quality: str = ""
    source: str = "S"
    observation_time: str = ""


@dataclass(frozen=True, slots=True)
class ValidatedWindow:
    """Seven dated slots; invalid observations never contribute a total."""

    amounts: tuple[int | None, ...]
    issues: tuple[str, ...]


def load_observations() -> tuple[Observation, ...]:
    """Read and verify installed package resources without network access."""
    raw = files("apps.agriflow").joinpath("data/colombo.csv").read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise FixtureIntegrityError("Colombo fixture checksum mismatch")
    return tuple(
        Observation(r[0], date.fromisoformat(r[1]).isoformat(), r[2], int(r[3]), *r[4:])
        for r in csv.reader(io.StringIO(raw.decode("utf-8")))
    )


def validate_observations(rows: tuple[Observation, ...]) -> ValidatedWindow:
    """Accept only unique daily PRCP, blank M/Q and approved source S.

    Missing/trace/flagged/accumulated and unexpected records make the window
    incomplete. Never substitute zero or distribute multi-day precipitation.
    """
    issues: list[str] = []
    amounts: list[int | None] = []
    if any(r.station != STATION or r.record_date not in DATES for r in rows):
        issues.append("unexpected station or date")
    if any(r.element != "PRCP" for r in rows):
        issues.append("non-daily or accumulated element")
    for day in DATES:
        matches = [r for r in rows if r.station == STATION and r.record_date == day]
        if len(matches) != 1:
            issues.append(f"{day}: missing or duplicate observation")
            amounts.append(None)
            continue
        row = matches[0]
        if (
            row.element != "PRCP"
            or row.amount < 0
            or row.measurement
            or row.quality
            or row.source != "S"
            or row.observation_time
        ):
            issues.append(f"{day}: unsupported value, flag, accumulation or observation time")
            amounts.append(None)
        else:
            amounts.append(row.amount)
    return ValidatedWindow(tuple(amounts), tuple(issues))


def aggregate(window: ValidatedWindow) -> dict[str, object]:
    """Sum integer tenths only for a complete validated window."""
    coverage = sum(value is not None for value in window.amounts)
    complete = coverage == 7 and not window.issues
    total = sum(value for value in window.amounts if value is not None) if complete else None
    return {
        "station": STATION,
        "station_name": "COLOMBO",
        "units": "mm",
        "start_date": DATES[0],
        "end_date": DATES[-1],
        "coverage": coverage,
        "expected_days": 7,
        "total_tenths_mm": total,
        "total_mm": total / 10 if total is not None else None,
        "days": [
            {"date": day, "tenths_mm": value, "mm": value / 10 if value is not None else None}
            for day, value in zip(DATES, window.amounts, strict=True)
        ],
        "issues": list(window.issues),
        "citation": CITATION,
        "caveats": list(CAVEATS),
        "measurement_flag": "",
        "quality_flag": "",
        "source_flag": "S",
        "observation_time": None,
        "soil_moisture": None,
        "source_url": "https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/CEM00043466.csv",
        "terms_url": "https://registry.opendata.aws/noaa-ghcn/",
        "license": "CC0-1.0",
    }
