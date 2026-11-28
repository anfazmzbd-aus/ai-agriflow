"""Typed adaptation of caller-owned asynchronous agent operations."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import overload

from agentos.base import AgentError
from agentos.core import ExecutionResult
from agentos.workflows import WorkflowNodeContext, WorkflowNodeHandler


def _require_result(value: object) -> None:
    """Reject malformed converter outputs without rendering their contents."""
    if not isinstance(value, ExecutionResult):
        raise AgentError("agent node result mapper must return an ExecutionResult")


@overload
def agent_node[W, A, R](
    run: Callable[[A], Awaitable[R]],
    *,
    input_mapper: Callable[[WorkflowNodeContext[W]], A],
) -> WorkflowNodeHandler[W, R]: ...


@overload
def agent_node[W, A, R, O](
    run: Callable[[A], Awaitable[R]],
    *,
    input_mapper: Callable[[WorkflowNodeContext[W]], A],
    result_mapper: Callable[[R], ExecutionResult[O]],
) -> WorkflowNodeHandler[W, O]: ...


def agent_node[W, A, R, O](
    run: Callable[[A], Awaitable[R]],
    *,
    input_mapper: Callable[[WorkflowNodeContext[W]], A],
    result_mapper: Callable[[R], ExecutionResult[O]] | None = None,
) -> WorkflowNodeHandler[W, R] | WorkflowNodeHandler[W, O]:
    """Build a node with explicit input mapping and optional result conversion.

    The bound operation is called positionally. Default conversion retains the
    raw output, including None or a nested ExecutionResult, as successful data.
    An explicit result mapper owns status interpretation and metadata policy.
    Component lifecycle, concurrency and cleanup remain caller-owned.
    """
    if not callable(run):
        raise AgentError("agent node requires a callable operation")
    if not callable(input_mapper):
        raise AgentError("agent node requires a callable input mapper")
    if result_mapper is not None and not callable(result_mapper):
        raise AgentError("agent node requires a callable result mapper")
    if result_mapper is None:

        async def handler(context: WorkflowNodeContext[W]) -> ExecutionResult[R]:
            return ExecutionResult[R].success(await run(input_mapper(context)))

        return handler
    mapper = result_mapper

    async def mapped_handler(context: WorkflowNodeContext[W]) -> ExecutionResult[O]:
        result = mapper(await run(input_mapper(context)))
        _require_result(result)
        return result

    return mapped_handler
