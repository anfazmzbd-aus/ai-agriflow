"""Executable proof of catalog-selected LangGraph nodes and intermediate state."""

from __future__ import annotations

import json

import pytest
from apps.agriflow import historical_demo
from apps.agriflow.historical import ValidatedWindow, load_observations
from apps.agriflow.historical_workflow import (
    CATALOG,
    HISTORICAL_WORKFLOW,
    build_historical_workflow,
    run_selected,
)
from langgraph.graph.state import CompiledStateGraph

from agentos.adapters import LangGraphAdapter
from agentos.base.exceptions import RegistrationError
from agentos.workflows import SequentialWorkflowExecutor, SimpleWorkflow, WorkflowContext


async def test_actual_graph_nodes_and_intermediate_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail on native fallback; observe each real graph update before final output."""

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("native runner must not execute historical workflow")

    monkeypatch.setattr(SimpleWorkflow, "run", forbidden)
    monkeypatch.setattr(SequentialWorkflowExecutor, "run", forbidden)
    graph = LangGraphAdapter(build_historical_workflow()).compile()
    assert isinstance(graph, CompiledStateGraph)
    updates = [
        item async for item in graph.astream({"context": WorkflowContext()}, stream_mode="updates")
    ]
    assert [list(item) for item in updates] == [["validate"], ["aggregate"]]
    intermediate = updates[0]["validate"]["context"]
    assert intermediate.state["validated"] == ValidatedWindow((0, 0, 1123, 0, 18, 0, 0), ())
    assert "report" not in intermediate.state
    assert updates[1]["aggregate"]["context"].state["report"]["total_mm"] == 114.1
    result = await run_selected(HISTORICAL_WORKFLOW)
    assert result["execution"] == "langgraph"
    assert result["status"] == "success"


async def test_incomplete_graph_and_bad_state() -> None:
    """Propagate incomplete data and distinguish execution contract errors."""
    adapter = LangGraphAdapter(build_historical_workflow())
    context = await adapter.run(WorkflowContext({"observations": load_observations()[:-1]}))
    assert context.state["report"]["total_mm"] is None
    with pytest.raises(TypeError, match="Observation tuple"):
        await adapter.run(WorkflowContext({"observations": "bad"}))
    with pytest.raises(TypeError, match="validation state"):
        await adapter.workflow.steps[1].handler(WorkflowContext({"validated": "bad"}))


async def test_catalog_selection() -> None:
    """Select stable IDs; preserve both native scenario briefings."""
    assert tuple(CATALOG.names()) == (
        "agriflow.dry_spell",
        "agriflow.dry_spell.alternate",
        HISTORICAL_WORKFLOW,
    )
    assert "5.0 mm" in (await run_selected("agriflow.dry_spell"))["briefing"]
    assert "42.0%" in (await run_selected("agriflow.dry_spell.alternate"))["briefing"]
    with pytest.raises(RegistrationError):
        await run_selected("unknown")


def test_historical_bridge(capsysbinary: pytest.CaptureFixture[bytes]) -> None:
    """Serialize the selected real graph with exact historical values."""
    historical_demo.main(["--workflow", HISTORICAL_WORKFLOW])
    output = capsysbinary.readouterr()
    assert output.err == b""
    assert output.out.endswith(b"\n")
    assert len(output.out) <= 16_384
    assert json.loads(output.out)["report"]["total_mm"] == 114.1


@pytest.mark.parametrize(
    "args", [[], ["--workflow", "unknown"], ["--workflow", HISTORICAL_WORKFLOW, "extra"]]
)
def test_invalid_bridge(args: list[str], capsysbinary: pytest.CaptureFixture[bytes]) -> None:
    """Reject arbitrary invocation before writing stdout."""
    with pytest.raises(SystemExit) as error:
        historical_demo.main(args)
    assert error.value.code == 1
    output = capsysbinary.readouterr()
    assert output.out == b""
    assert output.err == b"AgriFlow historical report unavailable.\n"


async def test_selected_incomplete_and_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Execute selected graph offline and preserve incomplete status."""
    import socket

    from apps.agriflow import historical_workflow

    def forbidden_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("offline workflow attempted network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden_network)
    rows = load_observations()
    monkeypatch.setattr(historical_workflow, "load_observations", lambda: rows[:-1])
    result = await run_selected(HISTORICAL_WORKFLOW)
    assert result["status"] == "incomplete"
    assert result["report"]["total_mm"] is None


@pytest.mark.parametrize("failure", [ValueError("private"), KeyboardInterrupt(), SystemExit(7)])
def test_bridge_execution_failure_and_controls(
    failure: BaseException,
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    """Keep execution errors off stdout and preserve process control exceptions."""

    async def fail(_: str) -> dict[str, object]:
        raise failure

    monkeypatch.setattr(historical_demo, "run_selected", fail)
    with pytest.raises(SystemExit if isinstance(failure, ValueError) else type(failure)):
        historical_demo.main(["--workflow", HISTORICAL_WORKFLOW])
    output = capsysbinary.readouterr()
    assert output.out == b""
    assert (output.err == b"AgriFlow historical report unavailable.\n") == isinstance(
        failure, ValueError
    )


def test_oversized_bridge_document(
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    """Serialize and check the complete document before any stdout write."""

    async def oversized(_: str) -> dict[str, object]:
        return {"value": "x" * 16_384}

    monkeypatch.setattr(historical_demo, "run_selected", oversized)
    with pytest.raises(SystemExit):
        historical_demo.main(["--workflow", HISTORICAL_WORKFLOW])
    assert capsysbinary.readouterr().out == b""
