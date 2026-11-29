"""Run a local EchoAgent/tool/generic-agent pipeline through managed Runtime."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping

from agentos.adapters import agent_node, tool_node
from agentos.agents import AgentContext, AgentResult, BaseAgent, EchoAgent
from agentos.base import AgentError, ToolError
from agentos.core import ExecutionStatus
from agentos.runtime import Runtime
from agentos.tools import FunctionTool, ToolResult, ToolSpec
from agentos.workflows import (
    NodeId,
    SequentialWorkflowExecutor,
    WorkflowGraph,
    WorkflowNodeBinding,
    WorkflowNodeContext,
    WorkflowNodeSpec,
)

ECHO, COUNT, FORMAT = NodeId("echo"), NodeId("count"), NodeId("format")


class Formatter(BaseAgent[int, str]):
    """Lifecycle-owned deterministic formatter."""

    async def _execute(self, agent_input: int) -> str:
        return f"characters: {agent_input}"


def echo_input(context: WorkflowNodeContext[str]) -> AgentContext:
    """Build the legacy agent context from run input."""
    return AgentContext(goal=context.input_data)


def count_arguments(context: WorkflowNodeContext[str]) -> Mapping[str, object]:
    """Read and narrow only the direct prerequisite."""
    result = context.dependency_result(ECHO)
    value = result.value
    if result.status is not ExecutionStatus.SUCCESS or not result.has_value:
        raise ToolError("count requires a successful dependency")
    if not isinstance(value, AgentResult):
        raise ToolError("count requires an AgentResult dependency")
    return {"text": value.content}


async def count_characters(arguments: Mapping[str, object]) -> ToolResult:
    """Use deterministic local data, with no weather/model/service API."""
    text = arguments.get("text")
    if not isinstance(text, str):
        raise ToolError("count requires string text")
    return ToolResult(value=len(text), metadata={"source": "local"})


def formatter_input(context: WorkflowNodeContext[str]) -> int:
    """Narrow the tool's object-valued output without an unchecked cast."""
    result = context.dependency_result(COUNT)
    value = result.value
    if result.status is not ExecutionStatus.SUCCESS or not result.has_value:
        raise AgentError("formatter requires a successful dependency")
    if not isinstance(value, int):
        raise AgentError("formatter requires an integer dependency")
    return value


def build_workflow() -> tuple[Runtime, SequentialWorkflowExecutor[str]]:
    """Compose explicit components and bindings without initializing them."""
    runtime = Runtime.from_settings()
    formatter = Formatter("formatter")
    runtime.register_component(formatter)
    tool = FunctionTool(ToolSpec("count", "Count local text characters."), count_characters)
    graph = WorkflowGraph(
        (
            WorkflowNodeSpec(ECHO),
            WorkflowNodeSpec(COUNT, (ECHO,)),
            WorkflowNodeSpec(FORMAT, (COUNT,)),
        )
    )
    executor = SequentialWorkflowExecutor(
        graph,
        [
            WorkflowNodeBinding[str](ECHO, agent_node(EchoAgent().run, input_mapper=echo_input)),
            WorkflowNodeBinding[str](COUNT, tool_node(tool.invoke, input_mapper=count_arguments)),
            WorkflowNodeBinding[str](
                FORMAT, agent_node(formatter.run, input_mapper=formatter_input)
            ),
        ],
    )
    return runtime, executor


async def main() -> None:
    """Settle caller-owned workflow execution before managed shutdown."""
    runtime, executor = build_workflow()
    await runtime.initialize_async()
    await runtime.start_async()
    try:
        result = await runtime.run_workflow(executor, "AgentOS")
        if result.value is not None:
            print(result.value[FORMAT].value)
    finally:
        await runtime.stop_async()


if __name__ == "__main__":
    asyncio.run(main())
