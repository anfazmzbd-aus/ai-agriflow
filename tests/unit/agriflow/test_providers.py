"""Fictional provider fixtures and safe immutable reading validation."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from typing import cast

import pytest
from apps.agriflow.providers import (
    BriefingRequest,
    RainfallReading,
    SoilMoistureReading,
    demo_rainfall,
    demo_soil_moisture,
)


class Hostile:
    """Detect unsafe formatting of invalid request data."""

    def __str__(self) -> str:
        """Reject diagnostic conversion."""
        raise AssertionError("must not render")

    def __repr__(self) -> str:
        """Reject diagnostic representation."""
        raise AssertionError("must not render")


@pytest.mark.parametrize(
    "bad",
    [
        "",
        " ",
        "\n",
        "plot\n",
        "plot\rnext",
        "plot\v",
        "plot\f",
        "plot\u0085",
        "plot\u2029",
        "a\u2028b",
        None,
        3,
        Hostile(),
    ],
)
def test_labels_reject_invalid_values_without_rendering(bad: object) -> None:
    """Accept only nonblank single-line strings."""
    with pytest.raises(ValueError, match="demo site label") as caught:
        BriefingRequest(cast("str", bad))
    assert str(caught.value) == "demo site label must be a nonblank single-line string"


@pytest.mark.parametrize("label", ["plot", "Fictional plot, Sri Lanka", "demo සිංහල"])
def test_single_line_labels(label: str) -> None:
    """Keep a valid label exactly as supplied."""
    assert BriefingRequest(label).site_label == label


@pytest.mark.parametrize(
    "bad",
    [
        True,
        False,
        None,
        "token=synthetic",
        [],
        Hostile(),
        float("nan"),
        float("inf"),
        -float("inf"),
        -1.0,
        10**400,
    ],
)
def test_rainfall_rejects_malformed_or_out_of_range_values(bad: object) -> None:
    """Never disclose malformed numeric payloads."""
    with pytest.raises(ValueError, match="demo rainfall must") as caught:
        RainfallReading(cast("float", bad), 7)
    assert str(caught.value) == "demo rainfall must be finite and nonnegative"


@pytest.mark.parametrize("bad", [True, False, 0, -1, 7.0, None, "7", Hostile()])
def test_period_requires_positive_integer(bad: object) -> None:
    """Reject boolean, zero, fractional and malformed periods."""
    with pytest.raises(ValueError, match="demo rainfall period") as caught:
        RainfallReading(5.0, cast("int", bad))
    assert str(caught.value) == "demo rainfall period must be a positive integer"


@pytest.mark.parametrize(
    "bad",
    [
        True,
        False,
        None,
        "token=synthetic",
        Hostile(),
        float("nan"),
        float("inf"),
        -float("inf"),
        -0.1,
        100.1,
        10**400,
    ],
)
def test_moisture_rejects_malformed_or_out_of_range_values(bad: object) -> None:
    """Require a finite inclusive percentage."""
    with pytest.raises(ValueError, match="demo soil moisture") as caught:
        SoilMoistureReading(cast("float", bad))
    assert str(caught.value) == "demo soil moisture must be finite and within 0-100"


@pytest.mark.parametrize("value", [0, 0.0, 5.0, 100.0])
def test_numeric_boundaries_and_frozen_slots(value: float) -> None:
    """Allow genuine zeros and endpoints without mutable extra attributes."""
    rainfall = RainfallReading(value, 1)
    moisture = SoilMoistureReading(value)
    request = BriefingRequest("plot")
    assert rainfall.total_mm == value
    assert moisture.percent == value
    assert not hasattr(rainfall, "__dict__")
    assert not hasattr(moisture, "__dict__")
    assert not hasattr(request, "__dict__")
    with pytest.raises(FrozenInstanceError):
        rainfall.total_mm = 99.0
    with pytest.raises(FrozenInstanceError):
        moisture.percent = 99.0
    with pytest.raises(FrozenInstanceError):
        request.site_label = "changed"


async def test_providers_are_deterministic_with_fresh_readings() -> None:
    """Each async call returns fixed fictional data, without mutable shared storage."""
    request = BriefingRequest("Fictional dry-zone plot, Sri Lanka")
    first, second = await demo_rainfall(request), await demo_rainfall(request)
    assert first == second == RainfallReading(5.0, 7)
    assert first is not second
    first_soil, second_soil = await demo_soil_moisture(request), await demo_soil_moisture(request)
    assert first_soil == second_soil == SoilMoistureReading(18.0)
    assert first_soil is not second_soil
