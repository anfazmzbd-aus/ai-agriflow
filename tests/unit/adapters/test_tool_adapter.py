"""Tool adapter mapping snapshots, envelope validation, errors, and conversion."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterator, Mapping, MutableMapping
from typing import cast

import pytest

from agentos.adapters import tool_node
from agentos.base import AgentError, ToolError
from agentos.core import ExecutionResult, ExecutionStatus
from agentos.tools import FunctionTool, ToolCallable, ToolResult, ToolSpec
from agentos.workflows import NodeId, WorkflowNodeContext

SENTINEL = "token=private-tool-sentinel"


def context() -> WorkflowNodeContext[None]:
    """Construct a read-only node view with opaque identity."""
    return WorkflowNodeContext(NodeId("private\nnode"), None, {})


@pytest.mark.parametrize("arguments", [{}, {"zero": 0, "empty": "", "none": None}])
async def test_function_tool_invocation_and_default_conversion(
    arguments: dict[str, object],
) -> None:
    """Preserve raw value identity and invoke once with mapped arguments."""
    raw_value = {"secret": SENTINEL}
    calls: list[Mapping[str, object]] = []

    async def invoke(mapped: Mapping[str, object]) -> ToolResult:
        calls.append(mapped)
        return ToolResult(raw_value, {"secret": SENTINEL})

    tool = FunctionTool(ToolSpec(SENTINEL, SENTINEL), invoke)
    result = await tool_node(tool.invoke, input_mapper=lambda node: arguments)(context())
    assert result.status is ExecutionStatus.SUCCESS
    assert result.value is raw_value
    assert result.metadata == {"secret": SENTINEL}
    assert calls == [arguments]
    assert calls[0] is not arguments


async def test_argument_snapshot_readonly_and_nested_aliasing() -> None:
    """Copy only the outer mapping before invocation; do not freeze nested payloads."""
    nested: list[int] = []
    arguments: dict[str, object] = {"nested": nested}
    entered, release = asyncio.Event(), asyncio.Event()
    seen: list[Mapping[str, object]] = []

    async def invoke(mapped: Mapping[str, object]) -> ToolResult:
        seen.append(mapped)
        with pytest.raises(TypeError):
            cast("MutableMapping[str, object]", mapped)["new"] = "forbidden"
        entered.set()
        await release.wait()
        assert "later" not in mapped
        assert mapped["nested"] is nested
        return ToolResult(None)

    handler = tool_node(invoke, input_mapper=lambda node: arguments)
    task = asyncio.create_task(handler(context()))
    await asyncio.wait_for(entered.wait(), timeout=2)
    arguments["later"] = SENTINEL
    nested.append(1)
    release.set()
    result = await task
    assert result.value is None
    assert result.has_value
    assert seen[0]["nested"] == [1]
    assert arguments == {"nested": nested, "later": SENTINEL}


async def test_metadata_outer_copy_is_readonly_but_nested_values_are_shared() -> None:
    """Preserve metadata without claiming deep immutability."""
    nested: list[str] = [SENTINEL]
    metadata: dict[str, object] = {"nested": nested}

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        return ToolResult(None, metadata)

    result = await tool_node(invoke, input_mapper=lambda node: {})(context())
    metadata["later"] = SENTINEL
    nested.append("later")
    assert "later" not in result.metadata
    assert result.metadata["nested"] is nested
    with pytest.raises(TypeError):
        cast("MutableMapping[str, object]", result.metadata)["new"] = SENTINEL


class Hostile:
    """Never expose this object's representation in generated diagnostics."""

    def __repr__(self) -> str:
        """Detect unsafe representations."""
        raise AssertionError(SENTINEL)

    def __str__(self) -> str:
        """Detect unsafe conversions."""
        raise AssertionError(SENTINEL)


@pytest.mark.parametrize(
    "bad", [None, SENTINEL, [], [(SENTINEL, 1)], {1: SENTINEL}, {Hostile(): SENTINEL}]
)
async def test_invalid_argument_shapes_fail_before_invocation(bad: object) -> None:
    """Reject non-mappings and non-string keys without coercion."""
    calls: list[bool] = []

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        calls.append(True)
        return ToolResult(None)

    def inputs(node: WorkflowNodeContext[None]) -> object:
        return bad

    handler = tool_node(
        invoke,
        input_mapper=cast("Callable[[WorkflowNodeContext[None]], Mapping[str, object]]", inputs),
    )
    with pytest.raises(ToolError) as caught:
        await handler(context())
    assert str(caught.value) == "tool node arguments must be a mapping with string keys"
    assert calls == []


@pytest.mark.parametrize("bad", [None, SENTINEL, Hostile(), {"value": SENTINEL}])
async def test_invalid_result_envelopes_are_rejected_before_access(bad: object) -> None:
    """Do not inspect arbitrary values as ToolResult envelopes."""

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        return cast("ToolResult", bad)

    with pytest.raises(ToolError) as caught:
        await tool_node(invoke, input_mapper=lambda node: {})(context())
    assert str(caught.value) == "tool node operation must return a ToolResult"


@pytest.mark.parametrize("custom", [False, True])
@pytest.mark.parametrize("bad", [None, [], [(SENTINEL, 1)], {1: SENTINEL}, {Hostile(): SENTINEL}])
async def test_invalid_metadata_rejected_even_with_custom_conversion(
    custom: bool,
    bad: object,
) -> None:
    """Validate metadata Mapping/string-key shape without unsafe dict conversion."""
    calls: list[bool] = []

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        return ToolResult(SENTINEL, cast("Mapping[str, object]", bad))

    def convert(result: ToolResult) -> ExecutionResult[None]:
        calls.append(True)
        return ExecutionResult[None].success(None)

    if custom:
        handler = tool_node(invoke, input_mapper=lambda node: {}, result_mapper=convert)
    else:
        handler = tool_node(invoke, input_mapper=lambda node: {})
    with pytest.raises(ToolError) as caught:
        await handler(context())
    assert str(caught.value) == "tool node metadata must be a mapping with string keys"
    assert calls == []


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
async def test_custom_conversion_preserves_original_envelope_and_result(
    mapped: ExecutionResult[None],
) -> None:
    """Invoke the converter once with the original ToolResult, returning its exact outcome."""
    raw = ToolResult(SENTINEL, {"secret": SENTINEL})
    calls: list[str] = []

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        calls.append("invoke")
        return raw

    def convert(result: ToolResult) -> ExecutionResult[None]:
        assert result is raw
        calls.append("convert")
        return mapped

    result = await tool_node(invoke, input_mapper=lambda node: {}, result_mapper=convert)(context())
    assert result is mapped
    assert calls == ["invoke", "convert"]


@pytest.mark.parametrize("bad", [None, SENTINEL, Hostile(), ToolResult(None)])
async def test_invalid_converted_results_fail_with_safe_message(bad: object) -> None:
    """Require actual ExecutionResult without formatting raw converter outputs."""

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        return ToolResult(None)

    def convert(result: ToolResult) -> object:
        return bad

    handler = tool_node(
        invoke,
        input_mapper=lambda node: {},
        result_mapper=cast("Callable[[ToolResult], ExecutionResult[None]]", convert),
    )
    with pytest.raises(ToolError) as caught:
        await handler(context())
    assert str(caught.value) == "tool node result mapper must return an ExecutionResult"
    assert SENTINEL not in repr(handler)


@pytest.mark.parametrize("phase", ["input", "invoke", "result"])
@pytest.mark.parametrize(
    "error",
    [
        AgentError(SENTINEL),
        ToolError(SENTINEL),
        ValueError(SENTINEL),
        TimeoutError(SENTINEL),
        asyncio.CancelledError(SENTINEL),
        KeyboardInterrupt(SENTINEL),
        SystemExit(2),
    ],
)
async def test_errors_and_controls_are_transparent(phase: str, error: BaseException) -> None:
    """Preserve original exception identity from all callback boundaries."""
    calls: list[str] = []

    def inputs(node: WorkflowNodeContext[None]) -> Mapping[str, object]:
        calls.append("input")
        if phase == "input":
            raise error
        return {}

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        calls.append("invoke")
        if phase == "invoke":
            raise error
        return ToolResult(None)

    def convert(result: ToolResult) -> ExecutionResult[None]:
        calls.append("result")
        raise error

    with pytest.raises(type(error)) as caught:
        await tool_node(invoke, input_mapper=inputs, result_mapper=convert)(context())
    assert caught.value is error
    assert caught.value.__traceback__ is not None
    assert caught.value.__cause__ is None
    assert calls == ["input", "invoke", "result"][: ["input", "invoke", "result"].index(phase) + 1]


class ExplodingMapping(Mapping[str, object]):
    """Exercise caller-owned mapping-operation failures without changing their cause."""

    def __init__(self, error: ValueError) -> None:
        """Retain the exact error."""
        self.error = error

    def __iter__(self) -> Iterator[str]:
        """Raise rather than convert unsafe mapping data."""
        raise self.error

    def __len__(self) -> int:
        """Return a stable size."""
        return 1

    def __getitem__(self, key: str) -> object:
        """Keep lookup unused when iteration fails."""
        raise AssertionError("unreachable")


async def test_mapping_operation_error_is_not_replaced() -> None:
    """Custom mapping exceptions remain original exceptions, not generated diagnostics."""
    error = ValueError(SENTINEL)

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        raise AssertionError("must not invoke")

    handler = tool_node(invoke, input_mapper=lambda node: ExplodingMapping(error))
    with pytest.raises(ValueError, match="token=private-tool-sentinel") as caught:
        await handler(context())
    assert caught.value is error


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        (field, bad)
        for field in ("invoke", "input", "result")
        for bad in (None, 1, Hostile())
        if field != "result" or bad is not None
    ],
)
def test_factory_rejects_invalid_callbacks(field: str, bad: object) -> None:
    """Preflight invalid callbacks without invocation, coercion or representation."""

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        raise AssertionError("must not invoke")

    if field == "invoke":
        with pytest.raises(ToolError, match="callable operation"):
            tool_node(cast("ToolCallable", bad), input_mapper=lambda node: {})
    elif field == "input":
        with pytest.raises(ToolError, match="callable input mapper"):
            tool_node(
                invoke,
                input_mapper=cast(
                    "Callable[[WorkflowNodeContext[None]], Mapping[str, object]]", bad
                ),
            )
    else:
        with pytest.raises(ToolError, match="callable result mapper"):
            tool_node(
                invoke,
                input_mapper=lambda node: {},
                result_mapper=cast("Callable[[ToolResult], ExecutionResult[None]]", bad),
            )


async def test_actual_cancellation_cleanup_and_reuse() -> None:
    """Actual task cancellation is transparent and does not poison a reused adapter."""
    entered, release = asyncio.Event(), asyncio.Event()
    seen: list[asyncio.CancelledError] = []
    cleanup: list[bool] = []
    blocked = True

    async def invoke(arguments: Mapping[str, object]) -> ToolResult:
        try:
            if blocked:
                entered.set()
                await release.wait()
        except asyncio.CancelledError as exc:
            seen.append(exc)
            raise
        finally:
            cleanup.append(True)
        return ToolResult(None)

    handler = tool_node(invoke, input_mapper=lambda node: {})
    task = asyncio.create_task(handler(context()))
    await asyncio.wait_for(entered.wait(), timeout=2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError) as caught:
        await task
    assert caught.value is seen[0]
    assert cleanup == [True]
    blocked = False
    assert (await handler(context())).has_value
    assert cleanup == [True, True]
