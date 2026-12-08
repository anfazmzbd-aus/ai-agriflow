"""Immutable application inputs and deterministic fictional data providers."""

from __future__ import annotations

import math
from collections.abc import Awaitable, Callable
from dataclasses import dataclass


def _finite_number(value: object, message: str) -> None:
    """Reject booleans, nonnumeric values and nonfinite readings safely."""
    if not isinstance(value, (int, float)) or type(value) not in (int, float):
        raise ValueError(message)
    try:
        finite = math.isfinite(value)
    except OverflowError:
        raise ValueError(message) from None
    if not finite:
        raise ValueError(message)


@dataclass(frozen=True, slots=True)
class BriefingRequest:
    """Name one fictional demonstration site, never an observed location."""

    site_label: str

    def __post_init__(self) -> None:
        """Require a nonblank label occupying one display line."""
        if (
            type(self.site_label) is not str
            or not self.site_label.strip()
            or self.site_label.splitlines() != [self.site_label]
        ):
            raise ValueError("demo site label must be a nonblank single-line string")


@dataclass(frozen=True, slots=True)
class RainfallReading:
    """Synthetic rainfall in millimetres over an explicit number of days."""

    total_mm: float
    period_days: int

    def __post_init__(self) -> None:
        """Validate the numeric domain without rendering supplied values."""
        _finite_number(self.total_mm, "demo rainfall must be finite and nonnegative")
        if self.total_mm < 0:
            raise ValueError("demo rainfall must be finite and nonnegative")
        if type(self.period_days) is not int or self.period_days <= 0:
            raise ValueError("demo rainfall period must be a positive integer")


@dataclass(frozen=True, slots=True)
class SoilMoistureReading:
    """An illustrative percentage, without field calibration or classification."""

    percent: float

    def __post_init__(self) -> None:
        """Require a finite percentage between zero and one hundred."""
        _finite_number(self.percent, "demo soil moisture must be finite and within 0-100")
        if not 0 <= self.percent <= 100:
            raise ValueError("demo soil moisture must be finite and within 0-100")


type RainfallProvider = Callable[[BriefingRequest], Awaitable[RainfallReading]]
type SoilMoistureProvider = Callable[[BriefingRequest], Awaitable[SoilMoistureReading]]


async def demo_rainfall(request: BriefingRequest) -> RainfallReading:
    """Return fixed fictional data; perform no observation, clock or API lookup."""
    return RainfallReading(total_mm=5.0, period_days=7)


async def demo_soil_moisture(request: BriefingRequest) -> SoilMoistureReading:
    """Return a fixed illustrative percentage for the requested demo."""
    return SoilMoistureReading(percent=18.0)


async def alternate_rainfall(request: BriefingRequest) -> RainfallReading:
    """Return the alternate fictional rainfall without external lookups."""
    return RainfallReading(total_mm=12.5, period_days=3)


async def alternate_soil_moisture(request: BriefingRequest) -> SoilMoistureReading:
    """Return the alternate illustrative moisture percentage."""
    return SoilMoistureReading(percent=42.0)
