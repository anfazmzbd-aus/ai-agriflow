"""Typed tool nodes with explicit mapping and shallow argument snapshots."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import overload

from agentos.base import ToolError
from agentos.core import ExecutionResult
from agentos.tools import ToolCallable, ToolResult
from agentos.workflows import WorkflowNodeContext, WorkflowNodeHandler


def _snapshot_mapping(value: object, message: str) -> Mapping[str, object]:
    """Validate mapping/string-key shape without coercion or deep copying."""
    if not isinstance(value, Mapping):
        raise ToolError(message)
    copied: dict[str, object] = {}
    for key in value:
        if not isinstance(key, str):
            raise ToolError(message)
        item: object = value[key]
        copied[key] = item
    return MappingProxyType(copied)


def _require_tool_result(value: object) -> None:
    """Validate the envelope before reading its value or metadata."""
    if not isinstance(value, ToolResult):
        raise ToolError("tool node operation must return a ToolResult")


def _require_result(value: object) -> None:
    """Validate converted outcomes while preserving the original instance."""
    if not isinstance(value, ExecutionResult):
        raise ToolError("tool node result mapper must return an ExecutionResult")


@overload
def tool_node[W](
    invoke: ToolCallable,
    *,
    input_mapper: Callable[[WorkflowNodeContext[W]], Mapping[str, object]],
) -> WorkflowNodeHandler[W, object]: ...


@overload
def tool_node[W, O](
    invoke: ToolCallable,
    *,
    input_mapper: Callable[[WorkflowNodeContext[W]], Mapping[str, object]],
    result_mapper: Callable[[ToolResult], ExecutionResult[O]],
) -> WorkflowNodeHandler[W, O]: ...


def tool_node[W, O](
    invoke: ToolCallable,
    *,
    input_mapper: Callable[[WorkflowNodeContext[W]], Mapping[str, object]],
    result_mapper: Callable[[ToolResult], ExecutionResult[O]] | None = None,
) -> WorkflowNodeHandler[W, object] | WorkflowNodeHandler[W, O]:
    """Build a tool handler without adding lifecycle or execution policies.

    Arguments are shallow read-only snapshots. Default conversion retains value
    identity and copies metadata. Custom conversion receives the original
    ToolResult after shape validation and owns the returned status/metadata.
    Mapping-operation and component exceptions propagate unchanged.
    """
    if not callable(invoke):
        raise ToolError("tool node requires a callable operation")
    if not callable(input_mapper):
        raise ToolError("tool node requires a callable input mapper")
    if result_mapper is not None and not callable(result_mapper):
        raise ToolError("tool node requires a callable result mapper")

    async def invoke_result(
        context: WorkflowNodeContext[W],
    ) -> tuple[ToolResult, Mapping[str, object]]:
        arguments = _snapshot_mapping(
            input_mapper(context), "tool node arguments must be a mapping with string keys"
        )
        result = await invoke(arguments)
        _require_tool_result(result)
        metadata = _snapshot_mapping(
            result.metadata, "tool node metadata must be a mapping with string keys"
        )
        return result, metadata

    if result_mapper is None:

        async def handler(context: WorkflowNodeContext[W]) -> ExecutionResult[object]:
            result, metadata = await invoke_result(context)
            return ExecutionResult[object].success(result.value, metadata=metadata)

        return handler
    mapper = result_mapper

    async def mapped_handler(context: WorkflowNodeContext[W]) -> ExecutionResult[O]:
        result, _ = await invoke_result(context)
        converted = mapper(result)
        _require_result(converted)
        return converted

    return mapped_handler
