"""Deterministic Agent/Tool DAG composition and existing Runtime integration."""

from __future__ import annotations

import asyncio
import operator

import pytest
from examples.agent_tool_workflow import COUNT, ECHO, FORMAT, build_workflow, count_arguments, main

from agentos.adapters import agent_node, tool_node
from agentos.agents import AgentContext, AgentResult, BaseAgent, EchoAgent
from agentos.base import AgentError, AgentOSRuntimeError, LifecycleState, ToolError, WorkflowError
from agentos.core import ExecutionResult, ExecutionStatus
from agentos.core.config import AgentOSSettings
from agentos.runtime import Runtime
from agentos.tools import ToolResult
from agentos.workflows import (
    NodeId,
    SequentialWorkflowExecutor,
    WorkflowGraph,
    WorkflowNodeBinding,
    WorkflowNodeContext,
    WorkflowNodeSpec,
)

SENTINEL = "token=private-integration-sentinel"


@pytest.mark.parametrize(
    "declarations",
    [
        (("a", ()),),
        (("c", ("b",)), ("b", ("a",)), ("a", ())),
        (("d", ("b", "c")), ("b", ("a",)), ("c", ("a",)), ("a", ())),
        (("a", ()), ("b", ()), ("c", ())),
    ],
)
async def test_topologies_mapping_identity_and_repeated_runs(
    declarations: tuple[tuple[str, tuple[str, ...]], ...],
) -> None:
    """Share one component across nodes; compose multiple narrowed direct dependencies."""
    graph = WorkflowGraph(
        tuple(
            WorkflowNodeSpec(NodeId(n), tuple(NodeId(d) for d in deps)) for n, deps in declarations
        )
    )
    calls: list[NodeId] = []
    outcomes: list[ExecutionResult[int]] = []

    def inputs(context: WorkflowNodeContext[int]) -> tuple[NodeId, int]:
        assert tuple(context.dependency_results) == graph.nodes[context.node_id].depends_on
        total = context.input_data
        for key in context.dependency_results:
            result = context.dependency_result(key)
            value = result.value
            if (
                result.status is not ExecutionStatus.SUCCESS
                or not result.has_value
                or not isinstance(value, int)
            ):
                raise AgentError("integer dependency required")
            total += value
        return context.node_id, total

    async def run(value: tuple[NodeId, int]) -> int:
        calls.append(value[0])
        return value[1]

    def convert(value: int) -> ExecutionResult[int]:
        result = ExecutionResult[int].success(value)
        outcomes.append(result)
        return result

    handler = agent_node(run, input_mapper=inputs, result_mapper=convert)
    executor = SequentialWorkflowExecutor(
        graph, [WorkflowNodeBinding[int](n, handler) for n in reversed(tuple(graph.nodes))]
    )
    report = await executor.run(0)
    assert report.status is ExecutionStatus.SUCCESS
    assert report.value is not None
    assert tuple(calls) == graph.topological_order()
    assert all(report.value[n] is r for n, r in zip(calls, outcomes, strict=True))
    old = executor.results
    with pytest.raises(TypeError):
        operator.setitem(old, calls[0], outcomes[0])
    assert all(r.value == 0 for r in old.values())
    calls.clear()
    outcomes.clear()
    assert (await executor.run(1)).status is ExecutionStatus.SUCCESS
    assert all(r.value == 0 for r in old.values())
    assert tuple(calls) == graph.topological_order()


@pytest.mark.parametrize(
    "stop",
    [
        ExecutionResult[None].failure(SENTINEL),
        ExecutionResult[None].timeout(SENTINEL),
        ExecutionResult[None].retry(SENTINEL),
        ExecutionResult[None].cancelled(SENTINEL),
        ExecutionResult[None].partial(None, metadata={"secret": SENTINEL}),
    ],
)
async def test_explicit_tool_outcomes_global_fail_fast_without_retry(
    stop: ExecutionResult[None],
) -> None:
    """Stop dependent and independent nodes, retaining the exact stopping result."""
    calls: list[bool] = []

    async def invoke(arguments: object) -> ToolResult:
        calls.append(True)
        return ToolResult(None)

    handler = tool_node(invoke, input_mapper=lambda context: {}, result_mapper=lambda raw: stop)
    a, b, c = NodeId("a"), NodeId("b"), NodeId("c")
    executor = SequentialWorkflowExecutor(
        WorkflowGraph((WorkflowNodeSpec(a), WorkflowNodeSpec(b, (a,)), WorkflowNodeSpec(c))),
        [WorkflowNodeBinding[None](n, handler) for n in (a, b, c)],
    )
    report = await executor.run(None)
    assert report.status is ExecutionStatus.PARTIAL
    assert report.value is not None
    assert tuple(report.value) == (a,)
    assert report.value[a] is stop
    assert calls == [True]
    assert SENTINEL not in (report.error or "")


@pytest.mark.parametrize("value", [None, 0, ""])
async def test_successful_empty_values_flow_through_direct_dependencies(value: object) -> None:
    """Use has_value rather than truthiness to distinguish legitimate empty outputs."""
    a, b = NodeId("a"), NodeId("b")

    async def identity(data: object) -> object:
        return data

    def mapped(context: WorkflowNodeContext[object]) -> object:
        result = context.dependency_result(a)
        assert result.has_value
        assert result.status is ExecutionStatus.SUCCESS
        return result.value

    executor = SequentialWorkflowExecutor(
        WorkflowGraph((WorkflowNodeSpec(a), WorkflowNodeSpec(b, (a,)))),
        [
            WorkflowNodeBinding[object](
                a, agent_node(identity, input_mapper=lambda context: context.input_data)
            ),
            WorkflowNodeBinding[object](b, agent_node(identity, input_mapper=mapped)),
        ],
    )
    report = await executor.run(value)
    assert report.value is not None
    assert report.value[b].value is value
    assert report.value[b].has_value


@pytest.mark.parametrize("visible", [False, True])
async def test_missing_or_invisible_dependency_does_not_invoke_tool(visible: bool) -> None:
    """No global result lookup or component invocation is invented by an adapter."""
    calls: list[bool] = []

    async def invoke(arguments: object) -> ToolResult:
        calls.append(True)
        return ToolResult(None)

    dependencies = (
        {NodeId("unrelated"): ExecutionResult[object].success(AgentResult(SENTINEL))}
        if visible
        else {}
    )
    context = WorkflowNodeContext(COUNT, SENTINEL, dependencies)
    with pytest.raises(WorkflowError, match="not available"):
        await tool_node(invoke, input_mapper=count_arguments)(context)
    assert calls == []


async def test_wrong_dependency_payload_fails_before_tool_with_preserved_cause() -> None:
    """Map explicit runtime type validation through executor's existing error channel."""
    calls: list[bool] = []

    async def raw(value: str) -> str:
        return value

    async def invoke(arguments: object) -> ToolResult:
        calls.append(True)
        return ToolResult(None)

    executor = SequentialWorkflowExecutor(
        WorkflowGraph((WorkflowNodeSpec(ECHO), WorkflowNodeSpec(COUNT, (ECHO,)))),
        [
            WorkflowNodeBinding[str](
                ECHO, agent_node(raw, input_mapper=lambda context: context.input_data)
            ),
            WorkflowNodeBinding[str](COUNT, tool_node(invoke, input_mapper=count_arguments)),
        ],
    )
    with pytest.raises(WorkflowError) as caught:
        await executor.run(SENTINEL)
    assert isinstance(caught.value.__cause__, ToolError)
    assert str(caught.value.__cause__) == "count requires an AgentResult dependency"
    assert SENTINEL not in str(caught.value)
    assert tuple(executor.results) == (ECHO, COUNT)
    assert executor.results[COUNT].status is ExecutionStatus.FAILED
    assert calls == []


async def test_framework_example_managed_lifecycle_and_heterogeneous_results(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercise the public example without any agricultural/reference-API dependency."""
    runtime, executor = build_workflow()
    await runtime.initialize_async()
    await runtime.start_async()
    try:
        report = await runtime.run_workflow(executor, "AgentOS")
        assert report.value is not None
        assert isinstance(report.value[ECHO].value, AgentResult)
        assert report.value[COUNT].value == 7
        assert report.value[FORMAT].value == "characters: 7"
        assert runtime.state is LifecycleState.STARTED
    finally:
        await runtime.stop_async()
    await main()
    assert capsys.readouterr().out == "characters: 7\n"


class GateAgent(BaseAgent[int, str]):
    """Lifecycle-owned component with caller-controlled execution barriers."""

    def __init__(self) -> None:
        """Initialize reusable barriers and visible cleanup observations."""
        super().__init__("gate")
        self.entered, self.release = asyncio.Event(), asyncio.Event()
        self.blocked = True
        self.stops: list[bool] = []
        self.cleaned: list[bool] = []

    async def _execute(self, agent_input: int) -> str:
        try:
            if self.blocked:
                self.entered.set()
                await self.release.wait()
            return str(agent_input)
        finally:
            self.cleaned.append(True)

    async def _stop(self) -> None:
        self.stops.append(True)


async def test_runtime_shutdown_guard_cancellation_and_recovery() -> None:
    """Keep the existing Runtime/manager ownership with adapter-mediated agent execution."""
    runtime = Runtime.from_settings(AgentOSSettings(log_level="WARNING"))
    agent = GateAgent()
    runtime.register_component(agent)
    await runtime.initialize_async()
    await runtime.start_async()
    a = NodeId("a")
    executor = SequentialWorkflowExecutor(
        WorkflowGraph((WorkflowNodeSpec(a),)),
        [
            WorkflowNodeBinding[int](
                a, agent_node(agent.run, input_mapper=lambda context: context.input_data)
            )
        ],
    )
    task = asyncio.create_task(runtime.run_workflow(executor, 1))
    await asyncio.wait_for(agent.entered.wait(), timeout=2)
    telemetry = runtime.telemetry.list()
    with pytest.raises(AgentOSRuntimeError, match="cannot stop"):
        await runtime.stop_async()
    assert agent.stops == []
    assert agent.lifecycle_state is LifecycleState.STARTED
    assert runtime.telemetry.list() == telemetry
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    retained = executor.results
    assert retained[a].status is ExecutionStatus.CANCELLED
    assert agent.cleaned == [True]
    agent.blocked = False
    assert (await runtime.run_workflow(executor, 2)).status is ExecutionStatus.SUCCESS
    assert retained[a].status is ExecutionStatus.CANCELLED
    await runtime.stop_async()
    assert agent.stops == [True]


async def test_shared_tool_can_run_concurrently_across_independent_runtimes() -> None:
    """Adapters add neither component serialization nor shared per-run result stores."""
    entered, release = asyncio.Event(), asyncio.Event()
    calls = 0

    async def invoke(arguments: object) -> ToolResult:
        nonlocal calls
        calls += 1
        if calls == 2:
            entered.set()
        await release.wait()
        return ToolResult(None)

    handler = tool_node(invoke, input_mapper=lambda context: {})
    graph = WorkflowGraph((WorkflowNodeSpec(NodeId("a")),))
    executors = [
        SequentialWorkflowExecutor(graph, [WorkflowNodeBinding[None](NodeId("a"), handler)])
        for _ in range(2)
    ]
    runtimes = [Runtime.from_settings(), Runtime.from_settings()]
    for runtime in runtimes:
        await runtime.initialize_async()
        await runtime.start_async()
    tasks = [
        asyncio.create_task(runtime.run_workflow(executor, None))
        for runtime, executor in zip(runtimes, executors, strict=True)
    ]
    try:
        await asyncio.wait_for(entered.wait(), timeout=2)
        assert calls == 2
    finally:
        release.set()
        results = await asyncio.gather(*tasks)
        for runtime in runtimes:
            await runtime.stop_async()
    assert all(r.status is ExecutionStatus.SUCCESS for r in results)
    assert executors[0].results[NodeId("a")] is not executors[1].results[NodeId("a")]


async def test_direct_execution_does_not_gain_runtime_shutdown_protection() -> None:
    """Document the existing direct-executor bypass without changing BaseAgent semantics."""
    runtime, agent = Runtime.from_settings(), GateAgent()
    runtime.register_component(agent)
    await runtime.initialize_async()
    await runtime.start_async()
    executor = SequentialWorkflowExecutor(
        WorkflowGraph((WorkflowNodeSpec(NodeId("a")),)),
        [
            WorkflowNodeBinding[int](
                NodeId("a"), agent_node(agent.run, input_mapper=lambda context: context.input_data)
            )
        ],
    )
    task = asyncio.create_task(executor.run(1))
    await asyncio.wait_for(agent.entered.wait(), timeout=2)
    try:
        await runtime.stop_async()
        assert agent.lifecycle_state is LifecycleState.STOPPED
        assert not task.done()
    finally:
        agent.release.set()
        result = await task
    assert result.status is ExecutionStatus.SUCCESS


@pytest.mark.parametrize(
    "error",
    [AgentError(SENTINEL), ToolError(SENTINEL), ValueError(SENTINEL), TimeoutError(SENTINEL)],
)
async def test_runtime_preserves_executor_cause_and_recovers(error: Exception) -> None:
    """Do not normalize a second time or leave Runtime admission active after a failure."""
    runtime = Runtime.from_settings()
    await runtime.initialize_async()
    await runtime.start_async()
    calls = 0

    async def run(value: None) -> None:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise error

    executor = SequentialWorkflowExecutor(
        WorkflowGraph((WorkflowNodeSpec(NodeId("a")),)),
        [
            WorkflowNodeBinding[None](
                NodeId("a"), agent_node(run, input_mapper=lambda context: None)
            )
        ],
    )
    with pytest.raises(WorkflowError) as caught:
        await runtime.run_workflow(executor, None)
    assert caught.value.__cause__ is error
    assert SENTINEL not in str(caught.value)
    assert runtime.state is LifecycleState.STARTED
    assert (await runtime.run_workflow(executor, None)).status is ExecutionStatus.SUCCESS
    await runtime.stop_async()


async def test_no_implicit_logging_or_sensitive_handler_repr(
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Capturing secrets does not expose them through generated reprs or automatic logging."""

    async def invoke(arguments: object) -> ToolResult:
        return ToolResult(SENTINEL, {"secret": SENTINEL})

    tool = tool_node(invoke, input_mapper=lambda context: {"secret": SENTINEL})
    agent = agent_node(EchoAgent(SENTINEL).run, input_mapper=lambda context: AgentContext(SENTINEL))
    assert SENTINEL not in repr(tool)
    assert SENTINEL not in repr(agent)
    await tool(WorkflowNodeContext(NodeId(SENTINEL), SENTINEL, {}))
    await agent(WorkflowNodeContext(NodeId(SENTINEL), SENTINEL, {}))
    assert capsys.readouterr() == ("", "")
    assert caplog.records == []


@pytest.mark.parametrize(
    "outcome",
    [
        ExecutionResult[object].failure(SENTINEL),
        ExecutionResult[None].partial(None),
    ],
)
async def test_manual_non_success_dependency_is_rejected_before_invocation(
    outcome: ExecutionResult[object],
) -> None:
    """Standalone mapper use must still check prerequisite status explicitly."""
    calls: list[bool] = []

    async def invoke(arguments: object) -> ToolResult:
        calls.append(True)
        return ToolResult(None)

    context = WorkflowNodeContext(COUNT, SENTINEL, {ECHO: outcome})
    with pytest.raises(ToolError) as caught:
        await tool_node(invoke, input_mapper=count_arguments)(context)
    assert str(caught.value) == "count requires a successful dependency"
    assert calls == []
