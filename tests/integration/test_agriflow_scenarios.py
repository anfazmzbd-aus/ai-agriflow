"""Lock down scenario selection through both real providers and the JSON bridge."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import cast

import pytest
from apps.agriflow import browser_demo, dry_spell
from apps.agriflow.providers import (
    BriefingRequest,
    RainfallProvider,
    RainfallReading,
    SoilMoistureProvider,
    SoilMoistureReading,
)

from agentos.core import ExecutionStatus
from agentos.runtime import Runtime
from agentos.workflows import SequentialWorkflowExecutor

DEFAULT = (
    "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
    "Site: Fictional dry-zone plot, Sri Lanka\n"
    "Rainfall (fictional, last 7 days): 5.0 mm\n"
    "Soil moisture (fictional): 18.0%\n"
    "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
    "This is a reference demonstration, not a forecast or farming recommendation."
)
ALTERNATE = (
    "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
    "Site: Fictional alternate plot, Sri Lanka\n"
    "Rainfall (fictional, last 3 days): 12.5 mm\n"
    "Soil moisture (fictional): 42.0%\n"
    "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
    "This is a reference demonstration, not a forecast or farming recommendation."
)


@pytest.mark.parametrize(
    ("scenario", "rain", "days", "soil", "expected"),
    [("default", 5.0, 7, 18.0, DEFAULT), ("alternate", 12.5, 3, 42.0, ALTERNATE)],
)
async def test_selected_providers_reach_real_join(
    scenario: str,
    rain: float,
    days: int,
    soil: float,
    expected: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Observe actual selected provider payloads inside the real managed DAG."""
    original = dry_spell.build_workflow
    calls: list[tuple[str, BriefingRequest]] = []
    compositions: list[SequentialWorkflowExecutor[BriefingRequest]] = []

    def build(
        *,
        rainfall_provider: RainfallProvider,
        soil_moisture_provider: SoilMoistureProvider,
    ) -> tuple[Runtime, SequentialWorkflowExecutor[BriefingRequest]]:
        async def rainfall(request: BriefingRequest) -> RainfallReading:
            calls.append(("rain", request))
            return await rainfall_provider(request)

        async def moisture(request: BriefingRequest) -> SoilMoistureReading:
            calls.append(("soil", request))
            return await soil_moisture_provider(request)

        runtime, executor = original(rainfall_provider=rainfall, soil_moisture_provider=moisture)
        compositions.append(executor)
        return runtime, executor

    monkeypatch.setattr(dry_spell, "build_workflow", build)
    assert await dry_spell.run_demo(scenario=scenario) == expected
    results = compositions[0].results
    assert tuple(results) == (dry_spell.RAINFALL, dry_spell.SOIL_MOISTURE, dry_spell.BRIEFING)
    assert all(result.status is ExecutionStatus.SUCCESS for result in results.values())
    assert results[dry_spell.RAINFALL].value == RainfallReading(rain, days)
    assert results[dry_spell.SOIL_MOISTURE].value == SoilMoistureReading(soil)
    assert results[dry_spell.BRIEFING].value == expected
    assert [name for name, _ in calls] == ["rain", "soil"]
    assert calls[0][1] is calls[1][1]


@pytest.mark.parametrize(
    ("args", "expected"),
    [([], DEFAULT), (["--scenario", "default"], DEFAULT), (["--scenario", "alternate"], ALTERNATE)],
)
def test_exact_bridge_bytes(args: list[str], expected: str) -> None:
    """Assert the complete compact JSON bytes including the final LF."""
    result = subprocess.run(  # noqa: S603 - fixed test fixtures, shell disabled
        [sys.executable, "-m", "apps.agriflow.browser_demo", *args],
        capture_output=True,
        timeout=30,
        check=False,
        env=dict(os.environ, PYTHONIOENCODING="ascii"),
    )
    document = {
        "schema_version": 1,
        "status": "success",
        "workflow": "agriflow.dry_spell",
        "execution": "python",
        "data_mode": "synthetic",
        "briefing": expected,
    }
    assert result.returncode == 0
    assert result.stderr == b""
    assert result.stdout == (
        json.dumps(document, ensure_ascii=False, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    assert len(result.stdout) <= 16_384


@pytest.mark.parametrize(
    "args",
    [
        ["--scenario"],
        ["--scenario", ""],
        ["--scenario", "unknown"],
        ["--scenario", "alternate", "extra"],
        ["--scenario=alternate"],
        ["--help"],
    ],
)
def test_invalid_cli(args: list[str]) -> None:
    """Invalid command lines expose no input or traceback."""
    result = subprocess.run(  # noqa: S603 - fixed test fixtures, shell disabled
        [sys.executable, "-m", "apps.agriflow.browser_demo", *args],
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == b""
    assert result.stderr == ("AgriFlow DEMO briefing unavailable." + os.linesep).encode("ascii")


@pytest.mark.parametrize("scenario", ["", "unknown", "DEFAULT", None, 1])
async def test_invalid_programmatic_selection(
    scenario: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reject before constructing a Runtime or invoking any provider."""

    def forbidden(**kwargs: object) -> None:
        pytest.fail("invalid scenario constructed a workflow")

    monkeypatch.setattr(dry_spell, "build_workflow", forbidden)
    with pytest.raises(ValueError, match="unknown fictional demo scenario"):
        await dry_spell.run_demo(scenario=cast("str", scenario))


def test_alternate_ordinary_failure(
    monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    """The alternate delegation retains the safe ordinary-failure boundary."""

    async def fail(*, scenario: str) -> str:
        assert scenario == "alternate"
        raise ValueError("private fixture detail")

    monkeypatch.setattr(browser_demo, "run_demo", fail)
    with pytest.raises(SystemExit) as caught:
        browser_demo.main(["--scenario", "alternate"])
    assert caught.value.code == 1
    captured = capsysbinary.readouterr()
    assert captured.out == b""
    assert captured.err == b"AgriFlow DEMO briefing unavailable.\n"
