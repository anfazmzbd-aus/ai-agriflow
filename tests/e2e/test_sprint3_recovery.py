"""Cross-layer recovery through the real AgriFlow graph, tools, agent and Runtime."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from contextlib import suppress

import pytest
from apps.agriflow.dry_spell import (
    BRIEFING,
    RAINFALL,
    SOIL_MOISTURE,
    BriefingInput,
    DrySpellBriefingAgent,
    build_workflow,
)
from apps.agriflow.providers import BriefingRequest, RainfallReading, SoilMoistureReading

from agentos.base import AgentError, LifecycleState, WorkflowError
from agentos.core import ExecutionResult, ExecutionStatus
from agentos.runtime import Runtime
from agentos.workflows import NodeId


@pytest.fixture
def lifecycle(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Observe actual component hooks without replacing lifecycle wrappers."""
    trace: list[str] = []
    initialize = DrySpellBriefingAgent._initialize
    start = DrySpellBriefingAgent._start
    stop = DrySpellBriefingAgent._stop

    async def observed_initialize(agent: DrySpellBriefingAgent) -> None:
        trace.append("initialize")
        await initialize(agent)

    async def observed_start(agent: DrySpellBriefingAgent) -> None:
        trace.append("start")
        await start(agent)

    async def observed_stop(agent: DrySpellBriefingAgent) -> None:
        trace.append("stop")
        await stop(agent)

    monkeypatch.setattr(DrySpellBriefingAgent, "_initialize", observed_initialize)
    monkeypatch.setattr(DrySpellBriefingAgent, "_start", observed_start)
    monkeypatch.setattr(DrySpellBriefingAgent, "_stop", observed_stop)
    return trace


async def _ready(runtime: Runtime) -> None:
    await runtime.initialize_async()
    await runtime.start_async()
    assert runtime.state is LifecycleState.STARTED
    assert runtime.component_manager.names() == ("demo-briefing",)


def _assert_stopped(runtime: Runtime) -> None:
    assert runtime.state is LifecycleState.STOPPED
    assert runtime.component_manager.get("demo-briefing").lifecycle_state is LifecycleState.STOPPED


def _success(
    report: ExecutionResult[Mapping[NodeId, ExecutionResult[object]]],
    request: BriefingRequest,
) -> Mapping[NodeId, ExecutionResult[object]]:
    assert report.status is ExecutionStatus.SUCCESS
    assert report.value is not None
    assert tuple(report.value) == (RAINFALL, SOIL_MOISTURE, BRIEFING)
    assert all(result.status is ExecutionStatus.SUCCESS for result in report.value.values())
    assert report.value[RAINFALL].value == RainfallReading(12.0, 3)
    assert report.value[SOIL_MOISTURE].value == SoilMoistureReading(42.0)
    assert report.value[BRIEFING].value == (
        "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
        f"Site: {request.site_label}\n"
        "Rainfall (fictional, last 3 days): 12.0 mm\n"
        "Soil moisture (fictional): 42.0%\n"
        "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
        "This is a reference demonstration, not a forecast or farming recommendation."
    )
    return report.value


def _observe_briefing(
    monkeypatch: pytest.MonkeyPatch,
    calls: list[tuple[NodeId, BriefingRequest]],
) -> None:
    execute = DrySpellBriefingAgent._execute

    async def observed(agent: DrySpellBriefingAgent, data: BriefingInput) -> str:
        calls.append((BRIEFING, data.request))
        return await execute(agent, data)

    monkeypatch.setattr(DrySpellBriefingAgent, "_execute", observed)


@pytest.mark.parametrize("failed", [RAINFALL, SOIL_MOISTURE])
@pytest.mark.parametrize("error_type", [ValueError, TimeoutError])
async def test_provider_failure_then_explicit_rerun(
    failed: NodeId,
    error_type: type[Exception],
    lifecycle: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Recover the same composition without retries or restarting managed components."""
    first = BriefingRequest("First fictional plot")
    second = BriefingRequest("Recovered fictional plot")
    original = error_type("synthetic private cause")
    calls: list[tuple[NodeId, BriefingRequest]] = []

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        calls.append((RAINFALL, request))
        if request is first and failed == RAINFALL:
            raise original
        return RainfallReading(12.0, 3)

    async def soil(request: BriefingRequest) -> SoilMoistureReading:
        calls.append((SOIL_MOISTURE, request))
        if request is first:
            raise original
        return SoilMoistureReading(42.0)

    _observe_briefing(monkeypatch, calls)
    runtime, executor = build_workflow(rainfall_provider=rainfall, soil_moisture_provider=soil)
    await _ready(runtime)
    try:
        with pytest.raises(WorkflowError) as caught:
            await runtime.run_workflow(executor, first)
        assert caught.value.__cause__ is original
        assert "synthetic private cause" not in str(caught.value)
        retained = executor.results
        prefix = (RAINFALL,) if failed == RAINFALL else (RAINFALL, SOIL_MOISTURE)
        assert tuple(retained) == prefix
        assert BRIEFING not in retained
        expected = ExecutionStatus.TIMEOUT if error_type is TimeoutError else ExecutionStatus.FAILED
        assert retained[failed].status is expected
        if failed == SOIL_MOISTURE:
            assert retained[RAINFALL].status is ExecutionStatus.SUCCESS
        assert calls == [(node, first) for node in prefix]
        assert all(request is first for _, request in calls)
        assert runtime.state is LifecycleState.STARTED
        assert lifecycle == ["initialize", "start"]
        old = tuple(retained.items())

        recovered = _success(await runtime.run_workflow(executor, second), second)
        assert calls == [(node, first) for node in prefix] + [
            (RAINFALL, second),
            (SOIL_MOISTURE, second),
            (BRIEFING, second),
        ]
        assert all(request is second for _, request in calls[len(prefix) :])
        assert tuple(retained.items()) == old
        assert all(retained[node] is outcome for node, outcome in old)
        assert all(recovered[node] is not outcome for node, outcome in old)
        assert recovered is not retained
        assert runtime.state is LifecycleState.STARTED
        assert (
            runtime.component_manager.get("demo-briefing").lifecycle_state is LifecycleState.STARTED
        )
        assert lifecycle == ["initialize", "start"]
    finally:
        await runtime.stop_async()
    assert lifecycle == ["initialize", "start", "stop"]
    _assert_stopped(runtime)
    assert runtime.component_manager.get("demo-briefing").lifecycle_state is LifecycleState.STOPPED


async def test_second_provider_cancellation_then_explicit_rerun(
    lifecycle: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Retain the completed prefix and recover after actual caller cancellation."""
    first, second = BriefingRequest("Cancelled fictional plot"), BriefingRequest("Recovered plot")
    entered, release = asyncio.Event(), asyncio.Event()
    calls: list[tuple[NodeId, BriefingRequest]] = []
    cancellations: list[asyncio.CancelledError] = []
    cleaned: list[BriefingRequest] = []

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        calls.append((RAINFALL, request))
        return RainfallReading(12.0, 3)

    async def soil(request: BriefingRequest) -> SoilMoistureReading:
        calls.append((SOIL_MOISTURE, request))
        try:
            if request is first:
                entered.set()
                await release.wait()
            return SoilMoistureReading(42.0)
        except asyncio.CancelledError as exc:
            cancellations.append(exc)
            raise
        finally:
            cleaned.append(request)

    _observe_briefing(monkeypatch, calls)
    runtime, executor = build_workflow(rainfall_provider=rainfall, soil_moisture_provider=soil)
    await _ready(runtime)
    task = asyncio.create_task(runtime.run_workflow(executor, first))
    try:
        await asyncio.wait_for(entered.wait(), timeout=2)
        assert executor.results[RAINFALL].status is ExecutionStatus.SUCCESS
        task.cancel()
        with pytest.raises(asyncio.CancelledError) as caught:
            await task
        assert caught.value is cancellations[0]
        assert task.cancelled()
        assert cleaned == [first]
        retained = executor.results
        assert tuple(retained) == (RAINFALL, SOIL_MOISTURE)
        assert retained[RAINFALL].status is ExecutionStatus.SUCCESS
        assert retained[SOIL_MOISTURE].status is ExecutionStatus.CANCELLED
        assert BRIEFING not in retained
        assert calls == [(RAINFALL, first), (SOIL_MOISTURE, first)]
        assert runtime.state is LifecycleState.STARTED
        assert lifecycle == ["initialize", "start"]
        old = tuple(retained.items())

        recovered = _success(await runtime.run_workflow(executor, second), second)
        assert calls == [
            (RAINFALL, first),
            (SOIL_MOISTURE, first),
            (RAINFALL, second),
            (SOIL_MOISTURE, second),
            (BRIEFING, second),
        ]
        assert cleaned == [first, second]
        assert tuple(retained.items()) == old
        assert all(retained[node] is outcome for node, outcome in old)
        assert all(recovered[node] is not outcome for node, outcome in old)
        assert runtime.state is LifecycleState.STARTED
        assert (
            runtime.component_manager.get("demo-briefing").lifecycle_state is LifecycleState.STARTED
        )
        assert lifecycle == ["initialize", "start"]
    finally:
        if not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await runtime.stop_async()
    assert lifecycle == ["initialize", "start", "stop"]
    _assert_stopped(runtime)


async def test_briefing_agent_failure_then_explicit_rerun(
    lifecycle: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep the real agent/adapter wrappers and the complete nested cause chain."""
    first, second = BriefingRequest("First fictional plot"), BriefingRequest("Recovered plot")
    original = ValueError("synthetic private briefing cause")
    calls: list[tuple[NodeId, BriefingRequest]] = []
    execute = DrySpellBriefingAgent._execute

    async def fail_once(agent: DrySpellBriefingAgent, data: BriefingInput) -> str:
        calls.append((BRIEFING, data.request))
        if data.request is first:
            raise original
        return await execute(agent, data)

    monkeypatch.setattr(DrySpellBriefingAgent, "_execute", fail_once)

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        calls.append((RAINFALL, request))
        return RainfallReading(12.0, 3)

    async def soil(request: BriefingRequest) -> SoilMoistureReading:
        calls.append((SOIL_MOISTURE, request))
        return SoilMoistureReading(42.0)

    runtime, executor = build_workflow(rainfall_provider=rainfall, soil_moisture_provider=soil)
    await _ready(runtime)
    try:
        with pytest.raises(WorkflowError) as caught:
            await runtime.run_workflow(executor, first)
        agent_error = caught.value.__cause__
        assert isinstance(agent_error, AgentError)
        assert agent_error.__cause__ is original
        assert str(caught.value) == "workflow node execution failed"
        assert str(agent_error) == "agent execution failed"
        retained = executor.results
        assert tuple(retained) == (RAINFALL, SOIL_MOISTURE, BRIEFING)
        assert retained[RAINFALL].status is ExecutionStatus.SUCCESS
        assert retained[SOIL_MOISTURE].status is ExecutionStatus.SUCCESS
        assert retained[BRIEFING].status is ExecutionStatus.FAILED
        assert calls == [(RAINFALL, first), (SOIL_MOISTURE, first), (BRIEFING, first)]
        assert runtime.state is LifecycleState.STARTED
        assert lifecycle == ["initialize", "start"]
        old = tuple(retained.items())

        recovered = _success(await runtime.run_workflow(executor, second), second)
        assert calls == [
            (RAINFALL, first),
            (SOIL_MOISTURE, first),
            (BRIEFING, first),
            (RAINFALL, second),
            (SOIL_MOISTURE, second),
            (BRIEFING, second),
        ]
        assert tuple(retained.items()) == old
        assert all(retained[node] is outcome for node, outcome in old)
        assert all(recovered[node] is not outcome for node, outcome in old)
        assert runtime.state is LifecycleState.STARTED
        assert (
            runtime.component_manager.get("demo-briefing").lifecycle_state is LifecycleState.STARTED
        )
        assert lifecycle == ["initialize", "start"]
    finally:
        await runtime.stop_async()
    assert lifecycle == ["initialize", "start", "stop"]
    _assert_stopped(runtime)
