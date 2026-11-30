"""Application mapping, safe output boundaries and executable diagnostics."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import cast

import pytest
from apps.agriflow import dry_spell
from apps.agriflow.dry_spell import BRIEFING, RAINFALL, SOIL_MOISTURE, BriefingInput
from apps.agriflow.providers import (
    BriefingRequest,
    RainfallReading,
    SoilMoistureReading,
    demo_rainfall,
    demo_soil_moisture,
)

from agentos.base import AgentError, ToolError, WorkflowError
from agentos.core import ExecutionResult
from agentos.workflows import NodeId, WorkflowNodeContext

REQUEST = BriefingRequest("plot")


def test_valid_input_reads_both_direct_dependencies_by_identity() -> None:
    """Narrow both typed payloads without copying or inferring from node IDs."""
    rain, soil = RainfallReading(0.0, 7), SoilMoistureReading(0.0)
    context = WorkflowNodeContext(
        BRIEFING,
        REQUEST,
        {
            RAINFALL: ExecutionResult[object].success(rain),
            SOIL_MOISTURE: ExecutionResult[object].success(soil),
        },
    )
    result = dry_spell._briefing_input(context)
    assert result == BriefingInput(REQUEST, rain, soil)
    assert result.request is REQUEST
    assert result.rainfall is rain
    assert result.soil_moisture is soil
    assert dry_spell._tool_arguments(context) == {"request": REQUEST}


@pytest.mark.parametrize("missing", [RAINFALL, SOIL_MOISTURE])
def test_missing_dependencies_preserve_safe_context_error(missing: NodeId) -> None:
    """Reject missing/invisible prerequisites without a global fallback."""
    dependencies = {
        RAINFALL: ExecutionResult[object].success(RainfallReading(1.0, 7)),
        SOIL_MOISTURE: ExecutionResult[object].success(SoilMoistureReading(1.0)),
    }
    dependencies.pop(missing)
    with pytest.raises(WorkflowError, match="not available"):
        dry_spell._briefing_input(WorkflowNodeContext(BRIEFING, REQUEST, dependencies))


@pytest.mark.parametrize("node", [RAINFALL, SOIL_MOISTURE])
@pytest.mark.parametrize(
    "outcome",
    [
        ExecutionResult[object].failure("synthetic-sensitive"),
        ExecutionResult[object].partial(None),
        ExecutionResult[object].timeout("synthetic timeout"),
        ExecutionResult[object].retry(),
        ExecutionResult[object].cancelled(),
    ],
)
def test_non_success_prerequisites_are_rejected(
    node: NodeId, outcome: ExecutionResult[object]
) -> None:
    """Both direct prerequisites need explicit success, rather than truthiness."""
    dependencies = {
        RAINFALL: ExecutionResult[object].success(RainfallReading(1.0, 7)),
        SOIL_MOISTURE: ExecutionResult[object].success(SoilMoistureReading(1.0)),
    }
    dependencies[node] = outcome
    with pytest.raises(AgentError, match="two successful dependencies"):
        dry_spell._briefing_input(WorkflowNodeContext(BRIEFING, REQUEST, dependencies))


@pytest.mark.parametrize("node", [RAINFALL, SOIL_MOISTURE])
@pytest.mark.parametrize("bad", [None, "synthetic-sensitive", {"value": 1}])
def test_wrong_dependency_payloads_are_rejected(node: NodeId, bad: object) -> None:
    """Successful None is real data but not a valid reading for this application."""
    dependencies = {
        RAINFALL: ExecutionResult[object].success(RainfallReading(1.0, 7)),
        SOIL_MOISTURE: ExecutionResult[object].success(SoilMoistureReading(1.0)),
    }
    dependencies[node] = ExecutionResult[object].success(bad)
    with pytest.raises(AgentError, match="rainfall and soil moisture readings"):
        dry_spell._briefing_input(WorkflowNodeContext(BRIEFING, REQUEST, dependencies))


@pytest.mark.parametrize("bad", [None, "synthetic-sensitive", {}])
def test_tool_request_shape_validation(bad: object) -> None:
    """Tool closures require the application's request type."""
    with pytest.raises(ToolError, match="requires a BriefingRequest"):
        dry_spell._request({"request": bad})


def test_factory_rejects_noncallable_providers_safely() -> None:
    """Validate explicit injection without evaluating callbacks."""
    with pytest.raises(ToolError, match="demo providers must be callable"):
        dry_spell.build_workflow(
            rainfall_provider=cast("dry_spell.RainfallProvider", None),
            soil_moisture_provider=demo_soil_moisture,
        )
    with pytest.raises(ToolError, match="demo providers must be callable"):
        dry_spell.build_workflow(
            rainfall_provider=demo_rainfall,
            soil_moisture_provider=cast("dry_spell.SoilMoistureProvider", None),
        )


@pytest.mark.parametrize(
    "report",
    [
        ExecutionResult[Mapping[NodeId, ExecutionResult[object]]].partial({}),
        ExecutionResult[Mapping[NodeId, ExecutionResult[object]]].failure("synthetic-sensitive"),
        ExecutionResult[Mapping[NodeId, ExecutionResult[object]]].success(
            cast("Mapping[NodeId, ExecutionResult[object]]", None)
        ),
    ],
)
def test_report_requires_aggregate_success(
    report: ExecutionResult[Mapping[NodeId, ExecutionResult[object]]],
) -> None:
    """Never print a misleading complete briefing after an incomplete run."""
    with pytest.raises(WorkflowError, match="did not complete"):
        dry_spell._briefing_text(report)


@pytest.mark.parametrize(
    "results",
    [
        {},
        {BRIEFING: ExecutionResult[object].failure("synthetic-sensitive")},
        {BRIEFING: ExecutionResult[object].success(None)},
        {BRIEFING: ExecutionResult[object].success(3)},
    ],
)
def test_final_node_must_contain_successful_text(
    results: Mapping[NodeId, ExecutionResult[object]],
) -> None:
    """Validate final heterogeneous lookup before presentation."""
    with pytest.raises(WorkflowError, match="did not produce text"):
        dry_spell._briefing_text(ExecutionResult.success(results))


def test_safe_executable_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Print only a fixed message and nonzero exit, without rendering cause chains."""
    original = ValueError("token=synthetic-sensitive")
    error = WorkflowError("unsafe synthetic text")
    error.__cause__ = original

    async def fail() -> str:
        raise error

    monkeypatch.setattr(dry_spell, "run_demo", fail)
    with pytest.raises(SystemExit) as caught:
        dry_spell.main()
    assert caught.value.code == 1
    assert caught.value.__suppress_context__
    assert capsys.readouterr() == ("", "AgriFlow DEMO briefing unavailable.\n")


@pytest.mark.parametrize("control", [KeyboardInterrupt(), SystemExit(4), asyncio.CancelledError()])
def test_executable_does_not_swallow_controls(
    control: BaseException, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep process controls and cancellation outside ordinary-error conversion."""

    def stop(coroutine: object) -> str:
        if hasattr(coroutine, "close"):
            coroutine.close()
        raise control

    monkeypatch.setattr(asyncio, "run", stop)
    with pytest.raises(type(control)) as caught:
        dry_spell.main()
    assert caught.value is control
