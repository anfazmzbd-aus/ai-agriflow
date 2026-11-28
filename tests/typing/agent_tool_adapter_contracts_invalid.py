"""Intentional static rejections asserted by the existing exact diagnostic harness."""

from __future__ import annotations

from collections.abc import Mapping

from agentos.adapters import agent_node, tool_node
from agentos.agents import AgentContext, BaseAgent
from agentos.core import ExecutionResult
from agentos.tools import ToolCallable, ToolResult
from agentos.workflows import (
    NodeId,
    SequentialWorkflowExecutor,
    WorkflowNodeBinding,
    WorkflowNodeContext,
    WorkflowNodeHandler,
)


def integers(context: WorkflowNodeContext[int]) -> int:
    """Provide valid component input."""
    return context.input_data


def wrong_input(context: WorkflowNodeContext[int]) -> AgentContext:
    """Provide an incompatible component input."""
    return AgentContext(goal="wrong")


def wrong_arguments(context: WorkflowNodeContext[int]) -> Mapping[int, object]:
    """Reject non-string tool keys statically."""
    return {1: context.input_data}


async def async_mapper(context: WorkflowNodeContext[int]) -> int:
    """Reject asynchronous input conversion."""
    return context.input_data


def raw_conversion(result: str) -> str:
    """Reject output conversion without ExecutionResult."""
    return result


def raw_tool_conversion(result: ToolResult) -> object:
    """Reject raw tool output conversion."""
    return result.value


def nonawaitable(value: int) -> str:
    """Reject synchronous execution."""
    return str(value)


async def raw_handler(context: WorkflowNodeContext[int]) -> str:
    """Reject a node handler without ExecutionResult."""
    return str(context.input_data)


def invalid_adapters(agent: BaseAgent[int, str], invoke: ToolCallable) -> None:
    """Keep each invalid expression visible to the static harness."""
    agent_node(agent.run, input_mapper=wrong_input)  # reject: misc
    tool_node(invoke, input_mapper=wrong_arguments)  # reject: arg-type
    agent_node(agent.run, input_mapper=async_mapper)  # reject: misc
    agent_node(agent.run, input_mapper=integers, result_mapper=raw_conversion)  # reject: arg-type
    tool_node(
        invoke,
        input_mapper=lambda context: {},
        result_mapper=raw_tool_conversion,  # reject: arg-type
    )
    bad_sync: WorkflowNodeHandler[int, str] = agent_node(
        nonawaitable,  # reject: arg-type
        input_mapper=integers,
    )
    agent_node(agent, input_mapper=integers)  # reject: call-overload
    WorkflowNodeBinding[int](NodeId("raw"), raw_handler)  # reject: arg-type
    assert bad_sync is not None


async def invalid_use(
    executor: SequentialWorkflowExecutor[int], context: WorkflowNodeContext[int]
) -> None:
    """Reject incorrect workflow inputs, narrowing and snapshot mutation."""
    await executor.run("wrong")  # reject: arg-type
    concrete: int = context.dependency_result(NodeId("a")).value  # reject: assignment
    executor.results[NodeId("a")] = ExecutionResult[int].success(1)  # reject: index
    assert concrete == 1
