"""Positive adapter inference and heterogeneous workflow contracts."""

from __future__ import annotations

from collections.abc import Mapping
from typing import assert_type

from agentos.adapters import agent_node, tool_node
from agentos.agents import Agent, AgentContext, AgentResult, BaseAgent, EchoAgent
from agentos.core import ExecutionResult
from agentos.runtime import Runtime
from agentos.tools import FunctionTool, ToolCallable, ToolResult
from agentos.workflows import (
    NodeId,
    SequentialWorkflowExecutor,
    WorkflowNodeBinding,
    WorkflowNodeContext,
    WorkflowNodeHandler,
)


def context_input(context: WorkflowNodeContext[int]) -> AgentContext:
    """Build the legacy input explicitly."""
    return AgentContext(goal=str(context.input_data))


def int_input(context: WorkflowNodeContext[int]) -> int:
    """Keep input inference precise."""
    return context.input_data


def none_input(context: WorkflowNodeContext[int]) -> None:
    """Support legitimate None component inputs."""
    return None


def arguments(context: WorkflowNodeContext[int]) -> Mapping[str, object]:
    """Build typed tool arguments."""
    return {"count": context.input_data}


def text_result(result: AgentResult) -> ExecutionResult[str]:
    """Project output without a cast."""
    return ExecutionResult[str].success(result.content, metadata=result.metadata)


def preserve(result: ExecutionResult[str]) -> ExecutionResult[str]:
    """Explicitly interpret an underlying execution outcome."""
    return result


def tool_none(result: ToolResult) -> ExecutionResult[None]:
    """Retain successful None and metadata."""
    return ExecutionResult[None].success(None, metadata=result.metadata)


def check(
    legacy: Agent,
    specialized: BaseAgent[AgentContext, AgentResult],
    generic: BaseAgent[int, str],
    nullable: BaseAgent[None, None],
    status_agent: BaseAgent[int, ExecutionResult[str]],
    tool: FunctionTool,
    invoke: ToolCallable,
) -> None:
    """Infer every adapter/binding without public Any or caller casts."""
    echo = agent_node(EchoAgent().run, input_mapper=context_input)
    structural = agent_node(legacy.run, input_mapper=context_input)
    context_agent = agent_node(specialized.run, input_mapper=context_input)
    integer = agent_node(generic.run, input_mapper=int_input)
    none = agent_node(nullable.run, input_mapper=none_input)
    converted = agent_node(legacy.run, input_mapper=context_input, result_mapper=text_result)
    status = agent_node(status_agent.run, input_mapper=int_input, result_mapper=preserve)
    opaque = tool_node(tool.invoke, input_mapper=arguments)
    callable_tool = tool_node(invoke, input_mapper=arguments)
    mapped = tool_node(tool.invoke, input_mapper=arguments, result_mapper=tool_none)
    assert_type(echo, WorkflowNodeHandler[int, AgentResult])
    assert_type(structural, WorkflowNodeHandler[int, AgentResult])
    assert_type(context_agent, WorkflowNodeHandler[int, AgentResult])
    assert_type(integer, WorkflowNodeHandler[int, str])
    assert_type(none, WorkflowNodeHandler[int, None])
    assert_type(converted, WorkflowNodeHandler[int, str])
    assert_type(status, WorkflowNodeHandler[int, str])
    assert_type(opaque, WorkflowNodeHandler[int, object])
    assert_type(callable_tool, WorkflowNodeHandler[int, object])
    assert_type(mapped, WorkflowNodeHandler[int, None])
    bindings = [
        WorkflowNodeBinding[int](NodeId("a"), echo),
        WorkflowNodeBinding[int](NodeId("b"), integer),
        WorkflowNodeBinding[int](NodeId("c"), opaque),
        WorkflowNodeBinding[int](NodeId("d"), none),
    ]
    assert_type(bindings, list[WorkflowNodeBinding[int]])


async def managed(runtime: Runtime, executor: SequentialWorkflowExecutor[int]) -> None:
    """Preserve Runtime's exact aggregate type."""
    result = await runtime.run_workflow(executor, 3)
    assert_type(result, ExecutionResult[Mapping[NodeId, ExecutionResult[object]]])
