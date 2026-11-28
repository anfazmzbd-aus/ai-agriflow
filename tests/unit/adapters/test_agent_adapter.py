"""Agent factory contracts, identity, lifecycle ownership, and transparent errors."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import cast

import pytest

from agentos.adapters import agent_node
from agentos.agents import Agent, AgentContext, AgentResult, BaseAgent, EchoAgent
from agentos.base import AgentError, AgentOSRuntimeError, LifecycleState, ToolError
from agentos.core import ExecutionResult, ExecutionStatus
from agentos.workflows import NodeId, WorkflowNodeContext

SENTINEL = "token=private-agent-sentinel"


def context() -> WorkflowNodeContext[None]:
    """Create an isolated node context without hidden graph lookups."""
    return WorkflowNodeContext(NodeId("private\nnode"), None, {})


class StructuralAgent:
    """A legacy Agent implemented without framework inheritance."""

    name = SENTINEL

    def __init__(self) -> None:
        """Retain one raw result to verify identity."""
        self.result = AgentResult(SENTINEL, metadata={"secret": SENTINEL})
        self.inputs: list[AgentContext] = []

    async def run(self, context: AgentContext) -> AgentResult:
        """Record a positional context and return the original result."""
        self.inputs.append(context)
        return self.result


async def test_echo_and_structural_agent_protocol() -> None:
    """Accept bound protocol operations with explicit synchronous mapping."""
    mapped = AgentContext(goal=SENTINEL)
    calls: list[WorkflowNodeContext[None]] = []

    def input_mapper(node: WorkflowNodeContext[None]) -> AgentContext:
        calls.append(node)
        return mapped

    agent: Agent = StructuralAgent()
    handler = agent_node(agent.run, input_mapper=input_mapper)
    node = context()
    result = await handler(node)
    assert result.status is ExecutionStatus.SUCCESS
    assert result.value is agent.result
    assert result.metadata == {}
    assert agent.inputs == [mapped]
    assert calls == [node]
    echo = await agent_node(EchoAgent().run, input_mapper=input_mapper)(node)
    assert isinstance(echo.value, AgentResult)
    assert echo.value.content == SENTINEL


class ContextAgent(BaseAgent[AgentContext, AgentResult]):
    """Specialized BaseAgent with a differing run parameter name."""

    async def _execute(self, agent_input: AgentContext) -> AgentResult:
        return AgentResult(agent_input.goal)


class IntegerAgent(BaseAgent[int, str]):
    """Generic lifecycle-aware agent."""

    async def _execute(self, agent_input: int) -> str:
        return str(agent_input)


async def test_base_agent_lifecycle_is_caller_owned() -> None:
    """Do not auto-start, auto-stop or replace BaseAgent admission errors."""
    agent = IntegerAgent("integer")
    handler = agent_node(agent.run, input_mapper=lambda node: 0)
    assert agent.lifecycle_state is LifecycleState.NEW
    with pytest.raises(AgentOSRuntimeError, match="cannot run agent"):
        await handler(context())
    assert agent.lifecycle_state is LifecycleState.NEW
    await agent.initialize()
    await agent.start()
    result = await handler(context())
    assert result.value == "0"
    assert agent.lifecycle_state is LifecycleState.STARTED
    await agent.stop()
    with pytest.raises(AgentOSRuntimeError, match="cannot run agent"):
        await handler(context())
    specialized = ContextAgent("specialized")
    await specialized.initialize()
    await specialized.start()
    output = await agent_node(
        specialized.run, input_mapper=lambda node: AgentContext(goal="specialized")
    )(context())
    assert output.value == AgentResult("specialized")
    await specialized.stop()


@pytest.mark.parametrize(
    "raw", [None, 0, "", [], {"secret": SENTINEL}, ExecutionResult[None].retry(SENTINEL)]
)
async def test_raw_output_identity_none_and_no_implicit_flattening(raw: object) -> None:
    """Keep all raw generic outputs as SUCCESS data without guessing status."""
    calls: list[object] = []

    async def run(value: object) -> object:
        calls.append(value)
        return raw

    handler = agent_node(run, input_mapper=lambda node: raw)
    result = await handler(context())
    assert result.status is ExecutionStatus.SUCCESS
    assert result.has_value
    assert result.value is raw
    assert calls == [raw]


@pytest.mark.parametrize(
    "mapped",
    [
        ExecutionResult[None].success(None),
        ExecutionResult[None].failure(SENTINEL),
        ExecutionResult[None].timeout(SENTINEL),
        ExecutionResult[None].partial(None, metadata={"secret": SENTINEL}),
        ExecutionResult[None].retry(SENTINEL),
        ExecutionResult[None].cancelled(SENTINEL),
    ],
)
async def test_explicit_mapping_preserves_every_status_and_identity(
    mapped: ExecutionResult[None],
) -> None:
    """Invoke operation and conversion exactly once and retain the mapped instance."""
    calls: list[str] = []

    async def run(value: None) -> AgentResult:
        calls.append("run")
        return raw

    raw = AgentResult(SENTINEL)

    def convert(value: AgentResult) -> ExecutionResult[None]:
        assert value is raw
        calls.append("convert")
        return mapped

    result = await agent_node(run, input_mapper=lambda node: None, result_mapper=convert)(context())
    assert result is mapped
    assert calls == ["run", "convert"]


@pytest.mark.parametrize("phase", ["input", "run", "result"])
@pytest.mark.parametrize(
    "error",
    [
        AgentError(SENTINEL),
        ToolError(SENTINEL),
        ValueError(SENTINEL),
        TimeoutError(SENTINEL),
        asyncio.CancelledError(SENTINEL),
        KeyboardInterrupt(SENTINEL),
        SystemExit(3),
    ],
)
async def test_errors_propagate_by_identity_without_retries(
    phase: str,
    error: BaseException,
) -> None:
    """Adapters do not replace component/mapper exceptions, controls, or tracebacks."""
    calls: list[str] = []

    def inputs(node: WorkflowNodeContext[None]) -> None:
        calls.append("input")
        if phase == "input":
            raise error

    async def run(value: None) -> None:
        calls.append("run")
        if phase == "run":
            raise error

    def convert(value: None) -> ExecutionResult[None]:
        calls.append("result")
        raise error

    handler = agent_node(run, input_mapper=inputs, result_mapper=convert)
    with pytest.raises(type(error)) as caught:
        await handler(context())
    assert caught.value is error
    assert caught.value.__cause__ is None
    assert caught.value.__traceback__ is not None
    assert calls == ["input", "run", "result"][: ["input", "run", "result"].index(phase) + 1]


class Hostile:
    """Detect accidental diagnostic conversion of untrusted objects."""

    def __repr__(self) -> str:
        """Never permit unsafe representations."""
        raise AssertionError(SENTINEL)

    def __str__(self) -> str:
        """Never permit unsafe conversion."""
        raise AssertionError(SENTINEL)


@pytest.mark.parametrize("bad", [None, SENTINEL, Hostile(), {"secret": SENTINEL}])
async def test_invalid_result_mapper_output_has_fixed_diagnostic(bad: object) -> None:
    """Runtime return-class validation must not render malformed results."""

    async def run(value: None) -> None:
        return None

    def converter(value: None) -> object:
        return bad

    handler = agent_node(
        run,
        input_mapper=lambda node: None,
        result_mapper=cast("Callable[[None], ExecutionResult[None]]", converter),
    )
    with pytest.raises(AgentError) as caught:
        await handler(context())
    assert str(caught.value) == "agent node result mapper must return an ExecutionResult"
    assert SENTINEL not in repr(handler)


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        (field, bad)
        for field in ("run", "input", "result")
        for bad in (None, 1, Hostile())
        if field != "result" or bad is not None
    ],
)
def test_factory_callback_validation_does_not_invoke_or_render(field: str, bad: object) -> None:
    """Reject malformed callbacks before any component invocation."""

    async def run(value: None) -> None:
        raise AssertionError("must not invoke")

    if field == "run":
        with pytest.raises(AgentError, match="callable operation"):
            agent_node(cast("Callable[[None], object]", bad), input_mapper=lambda node: None)
    elif field == "input":
        with pytest.raises(AgentError, match="callable input mapper"):
            agent_node(run, input_mapper=cast("Callable[[WorkflowNodeContext[None]], None]", bad))
    else:
        with pytest.raises(AgentError, match="callable result mapper"):
            agent_node(
                run,
                input_mapper=lambda node: None,
                result_mapper=cast("Callable[[None], ExecutionResult[None]]", bad),
            )


async def test_actual_task_cancellation_leaves_handler_reusable() -> None:
    """Delegate cancellation directly and await caller-owned cleanup."""
    entered, release = asyncio.Event(), asyncio.Event()
    cancellations: list[asyncio.CancelledError] = []
    cleanup: list[bool] = []
    blocked = True

    async def run(value: None) -> None:
        try:
            if blocked:
                entered.set()
                await release.wait()
        except asyncio.CancelledError as exc:
            cancellations.append(exc)
            raise
        finally:
            cleanup.append(True)

    handler = agent_node(run, input_mapper=lambda node: None)
    task = asyncio.create_task(handler(context()))
    await asyncio.wait_for(entered.wait(), timeout=2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError) as caught:
        await task
    assert caught.value is cancellations[0]
    assert cleanup == [True]
    blocked = False
    assert (await handler(context())).has_value
    assert cleanup == [True, True]


async def test_preexisting_error_cause_is_preserved() -> None:
    """Retain a component-owned cause chain without rendering its secret contents."""
    original = ValueError(SENTINEL)
    failure = AgentError("safe component summary")
    failure.__cause__ = original

    async def run(value: None) -> None:
        raise failure

    with pytest.raises(AgentError) as caught:
        await agent_node(run, input_mapper=lambda node: None)(context())
    assert caught.value is failure
    assert caught.value.__cause__ is original
