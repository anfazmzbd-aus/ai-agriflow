"""Offline source integrity and historical quality contracts."""

from __future__ import annotations

from dataclasses import replace
from importlib.resources import files

import pytest
from apps.agriflow.historical import (
    FixtureIntegrityError,
    aggregate,
    load_observations,
    validate_observations,
)


def test_packaged_answer() -> None:
    """Verify exact dated source values and integer total."""
    rows = load_observations()
    assert [r.amount for r in rows] == [0, 0, 1123, 0, 18, 0, 0]
    assert all(
        (r.measurement, r.quality, r.source, r.observation_time) == ("", "", "S", "") for r in rows
    )
    result = aggregate(validate_observations(rows))
    assert result["total_tenths_mm"] == 1141
    assert result["total_mm"] == 114.1
    assert result["coverage"] == 7
    assert result["days"] == [
        {"date": f"2020-01-{n:02}", "tenths_mm": v, "mm": v / 10}
        for n, v in enumerate([0, 0, 1123, 0, 18, 0, 0], 1)
    ]
    assert result["soil_moisture"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"station": "WRONG"},
        {"measurement": "T"},
        {"measurement": "A"},
        {"measurement": "D"},
        {"quality": "X"},
        {"amount": -9999},
        {"element": "MDPR"},
        {"element": "DAPR"},
        {"source": "X"},
        {"record_date": "2020-02-01"},
        {"observation_time": "0800"},
    ],
)
def test_unusable_record_has_no_total(change: dict[str, object]) -> None:
    """Reject unusable observations without producing a partial total."""
    rows = load_observations()
    # Explicit mutations exercise the validator independently of resource checks.
    altered = replace(rows[2], **change)  # type: ignore[arg-type]
    result = aggregate(validate_observations((*rows[:2], altered, *rows[3:])))
    assert result["total_mm"] is None
    assert result["total_tenths_mm"] is None
    assert result["issues"]


def test_missing_duplicate_and_empty() -> None:
    """Keep incomplete windows visibly incomplete."""
    rows = load_observations()
    for incomplete in (rows[:-1], (*rows, rows[0]), ()):
        result = aggregate(validate_observations(incomplete))
        assert result["total_mm"] is None
        assert result["coverage"] < 7


def test_corruption_is_error_not_incomplete(monkeypatch: pytest.MonkeyPatch) -> None:
    """Distinguish damaged resources from incomplete observations."""
    resource_type = type(files("apps.agriflow").joinpath("data/colombo.csv"))
    monkeypatch.setattr(resource_type, "read_bytes", lambda _: b"corrupted")
    with pytest.raises(FixtureIntegrityError, match="checksum"):
        load_observations()
