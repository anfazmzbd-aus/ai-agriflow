"""Deterministic application DAG execution, provider failures and lifecycle cleanup."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import cast

import pytest
from apps.agriflow import dry_spell
from apps.agriflow.dry_spell import BRIEFING, RAINFALL, SOIL_MOISTURE
from apps.agriflow.providers import (
    BriefingRequest,
    RainfallProvider,
    RainfallReading,
    SoilMoistureProvider,
    SoilMoistureReading,
    demo_rainfall,
    demo_soil_moisture,
)

from agentos.base import LifecycleState, ToolError, WorkflowError
from agentos.core import ExecutionStatus
from agentos.runtime import Runtime
from agentos.workflows import SequentialWorkflowExecutor

EXPECTED = (
    "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
    "Site: Fictional dry-zone plot, Sri Lanka\n"
    "Rainfall (fictional, last 7 days): 5.0 mm\n"
    "Soil moisture (fictional): 18.0%\n"
    "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
    "This is a reference demonstration, not a forecast or farming recommendation."
)


def use_composition(
    monkeypatch: pytest.MonkeyPatch,
    runtime: Runtime,
    executor: SequentialWorkflowExecutor[BriefingRequest],
) -> None:
    """Supply an observable real composition to the managed demo runner."""

    def build(
        *, rainfall_provider: RainfallProvider, soil_moisture_provider: SoilMoistureProvider
    ) -> tuple[Runtime, SequentialWorkflowExecutor[BriefingRequest]]:
        return runtime, executor

    monkeypatch.setattr(dry_spell, "build_workflow", build)


async def test_exact_demo_output() -> None:
    """Run the full managed pipeline using default fixed providers."""
    assert await dry_spell.run_demo() == EXPECTED


@pytest.mark.parametrize(("rain", "soil"), [(0.0, 0.0), (12.5, 100.0)])
async def test_injection_order_forwarding_identity_and_repeated_runs(
    rain: float, soil: float
) -> None:
    """Exercise alternate values without shared results or guessed dependency types."""
    calls: list[tuple[str, BriefingRequest]] = []
    rainfall, moisture = RainfallReading(rain, 3), SoilMoistureReading(soil)

    async def get_rain(request: BriefingRequest) -> RainfallReading:
        calls.append(("rainfall", request))
        return rainfall

    async def get_soil(request: BriefingRequest) -> SoilMoistureReading:
        calls.append(("soil", request))
        return moisture

    runtime, executor = dry_spell.build_workflow(
        rainfall_provider=get_rain, soil_moisture_provider=get_soil
    )
    assert runtime.state is LifecycleState.NEW
    assert runtime.component_manager.names() == ("demo-briefing",)
    agent = runtime.component_manager.get("demo-briefing")
    assert agent.lifecycle_state is LifecycleState.NEW
    assert executor.results == {}
    request = BriefingRequest("Alternate fictional plot")
    await runtime.initialize_async()
    await runtime.start_async()
    try:
        first = await runtime.run_workflow(executor, request)
        retained = executor.results
        assert first.status is ExecutionStatus.SUCCESS
        assert tuple(retained) == (RAINFALL, SOIL_MOISTURE, BRIEFING)
        assert retained[RAINFALL].value is rainfall
        assert retained[SOIL_MOISTURE].value is moisture
        assert retained[RAINFALL].metadata["source"] == "fictional-demo"
        text = dry_spell._briefing_text(first)
        assert f"last 3 days): {rain:.1f} mm" in text
        assert f"(fictional): {soil:.1f}%" in text
        assert "Alternate fictional plot" in text
        assert calls == [("rainfall", request), ("soil", request)]
        assert all(seen is request for _, seen in calls)
        second = await runtime.run_workflow(executor, request)
        assert second.status is ExecutionStatus.SUCCESS
        assert retained is not executor.results
        assert retained[BRIEFING] is not executor.results[BRIEFING]
        assert dry_spell._briefing_text(first) == text
        assert [name for name, _ in calls] == ["rainfall", "soil", "rainfall", "soil"]
    finally:
        await runtime.stop_async()
    assert agent.lifecycle_state is LifecycleState.STOPPED


@pytest.mark.parametrize("failed", ["rainfall", "soil"])
@pytest.mark.parametrize(
    "error", [ValueError("token=synthetic-sensitive"), TimeoutError("token=synthetic-sensitive")]
)
async def test_provider_failure_retains_results_and_original_cause(
    failed: str, error: Exception
) -> None:
    """Global fail-fast skips remaining roots or briefing, without substitute readings."""
    calls: list[str] = []

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        calls.append("rainfall")
        if failed == "rainfall":
            raise error
        return RainfallReading(5.0, 7)

    async def moisture(request: BriefingRequest) -> SoilMoistureReading:
        calls.append("soil")
        raise error

    runtime, executor = dry_spell.build_workflow(
        rainfall_provider=rainfall, soil_moisture_provider=moisture
    )
    await runtime.initialize_async()
    await runtime.start_async()
    try:
        with pytest.raises(WorkflowError) as caught:
            await runtime.run_workflow(executor, BriefingRequest("plot"))
        assert caught.value.__cause__ is error
        assert "synthetic-sensitive" not in str(caught.value)
        retained = executor.results
        expected_node = RAINFALL if failed == "rainfall" else SOIL_MOISTURE
        expected_status = (
            ExecutionStatus.TIMEOUT if isinstance(error, TimeoutError) else ExecutionStatus.FAILED
        )
        assert retained[expected_node].status is expected_status
        assert BRIEFING not in retained
        assert calls == (["rainfall"] if failed == "rainfall" else ["rainfall", "soil"])
        assert tuple(retained) == (
            (RAINFALL,) if failed == "rainfall" else (RAINFALL, SOIL_MOISTURE)
        )
        assert "synthetic-sensitive" not in (retained[expected_node].error or "")
        assert runtime.state is LifecycleState.STARTED
    finally:
        await runtime.stop_async()


@pytest.mark.parametrize("failed", ["rainfall", "soil"])
@pytest.mark.parametrize("bad", [None, "token=synthetic-sensitive", {"value": 5}])
async def test_malformed_provider_returns_use_fixed_safe_diagnostics(
    failed: str, bad: object
) -> None:
    """Do not wrap arbitrary provider output as a successful observation."""

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        return cast("RainfallReading", bad) if failed == "rainfall" else RainfallReading(5.0, 7)

    async def soil(request: BriefingRequest) -> SoilMoistureReading:
        return cast("SoilMoistureReading", bad)

    runtime, executor = dry_spell.build_workflow(
        rainfall_provider=rainfall, soil_moisture_provider=soil
    )
    await runtime.initialize_async()
    await runtime.start_async()
    try:
        with pytest.raises(WorkflowError) as caught:
            await runtime.run_workflow(executor, BriefingRequest("plot"))
        cause = caught.value.__cause__
        assert isinstance(cause, ToolError)
        expected = (
            "demo rainfall provider must return a RainfallReading"
            if failed == "rainfall"
            else "demo soil provider must return a SoilMoistureReading"
        )
        assert str(cause) == expected
        assert BRIEFING not in executor.results
    finally:
        await runtime.stop_async()


async def test_dotenv_and_environment_do_not_control_demo(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Explicit settings and disabled dotenv keep composition local and repeatable."""
    directory = tmp_path
    (directory / ".env").write_text("AGENTOS_LOG_LEVEL=INVALID\nAGENTOS_ENVIRONMENT=wrong")
    monkeypatch.chdir(directory)
    monkeypatch.setenv("AGENTOS_ENVIRONMENT", "wrong")
    monkeypatch.setenv("AGENTOS_LOG_LEVEL", "INVALID")
    runtime, _ = dry_spell.build_workflow(
        rainfall_provider=demo_rainfall, soil_moisture_provider=demo_soil_moisture
    )
    assert runtime.settings.environment == "demo"
    assert runtime.settings.log_level == "WARNING"
    assert await dry_spell.run_demo() == EXPECTED


@pytest.mark.parametrize("cleanup_fails", [False, True])
async def test_primary_failure_survives_ordinary_cleanup_error(
    cleanup_fails: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Preserve the executor's WorkflowError and its original provider cause."""
    error = ValueError("token=synthetic-sensitive")

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        raise error

    runtime, executor = dry_spell.build_workflow(
        rainfall_provider=rainfall, soil_moisture_provider=demo_soil_moisture
    )
    use_composition(monkeypatch, runtime, executor)
    original_stop = Runtime.stop_async

    async def stop(instance: Runtime) -> None:
        await original_stop(instance)
        if cleanup_fails:
            raise ValueError("token=cleanup-sensitive")

    monkeypatch.setattr(Runtime, "stop_async", stop)
    with pytest.raises(WorkflowError) as caught:
        await dry_spell.run_demo()
    assert caught.value.__cause__ is error
    assert runtime.state is LifecycleState.STOPPED
    assert getattr(caught.value, "__notes__", []) == (
        ["AgriFlow demo cleanup also failed."] if cleanup_fails else []
    )
    assert "cleanup-sensitive" not in repr(getattr(caught.value, "__notes__", []))


async def test_cleanup_failure_after_success_remains_visible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A standalone cleanup error is a genuine failure, not a successful briefing."""
    original_stop = Runtime.stop_async
    error = ValueError("token=cleanup-sensitive")

    async def stop(instance: Runtime) -> None:
        await original_stop(instance)
        raise error

    monkeypatch.setattr(Runtime, "stop_async", stop)
    with pytest.raises(ValueError, match="cleanup-sensitive") as caught:
        await dry_spell.run_demo()
    assert caught.value is error


@pytest.mark.parametrize("cleanup_fails", [False, True])
async def test_actual_cancellation_settles_before_shutdown(
    cleanup_fails: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep cancellation identity and provider cleanup even if ordinary shutdown fails."""
    entered, release = asyncio.Event(), asyncio.Event()
    cancelled: list[asyncio.CancelledError] = []
    cleaned: list[bool] = []

    async def rainfall(request: BriefingRequest) -> RainfallReading:
        try:
            entered.set()
            await release.wait()
            return RainfallReading(5.0, 7)
        except asyncio.CancelledError as exc:
            cancelled.append(exc)
            raise
        finally:
            cleaned.append(True)

    runtime, executor = dry_spell.build_workflow(
        rainfall_provider=rainfall, soil_moisture_provider=demo_soil_moisture
    )
    use_composition(monkeypatch, runtime, executor)
    original_stop = Runtime.stop_async

    async def stop(instance: Runtime) -> None:
        assert cleaned == [True]
        await original_stop(instance)
        if cleanup_fails:
            raise ValueError("token=cleanup-sensitive")

    monkeypatch.setattr(Runtime, "stop_async", stop)
    task = asyncio.create_task(dry_spell.run_demo())
    await asyncio.wait_for(entered.wait(), timeout=2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError) as caught:
        await task
    assert caught.value is cancelled[0]
    assert executor.results[RAINFALL].status is ExecutionStatus.CANCELLED
    assert SOIL_MOISTURE not in executor.results
    assert runtime.state is LifecycleState.STOPPED
    assert task.cancelled()
    assert getattr(caught.value, "__notes__", []) == (
        ["AgriFlow demo cleanup also failed."] if cleanup_fails else []
    )


async def test_startup_rollback_stays_with_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    """Manager rollback handles a failing start before runner shutdown is attempted."""
    trace: list[str] = []
    original = ValueError("synthetic startup failure")

    async def start(agent: dry_spell.DrySpellBriefingAgent) -> None:
        trace.append("start")
        raise original

    async def stop(agent: dry_spell.DrySpellBriefingAgent) -> None:
        trace.append("stop")

    monkeypatch.setattr(dry_spell.DrySpellBriefingAgent, "_start", start)
    monkeypatch.setattr(dry_spell.DrySpellBriefingAgent, "_stop", stop)
    with pytest.raises(ValueError, match="synthetic startup failure") as caught:
        await dry_spell.run_demo()
    assert caught.value is original
    assert trace == ["start", "stop"]
