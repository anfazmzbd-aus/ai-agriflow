"""Compose the fictional AgriFlow briefing using existing AgentOS contracts."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Mapping
from dataclasses import dataclass

from agentos.adapters import agent_node, tool_node
from agentos.agents import BaseAgent
from agentos.base import AgentError, ToolError, WorkflowError
from agentos.core import ExecutionResult, ExecutionStatus
from agentos.core.config import AgentOSSettings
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
from apps.agriflow.providers import (
    BriefingRequest,
    RainfallProvider,
    RainfallReading,
    SoilMoistureProvider,
    SoilMoistureReading,
    alternate_rainfall,
    alternate_soil_moisture,
    demo_rainfall,
    demo_soil_moisture,
)

RAINFALL = NodeId("rainfall")
SOIL_MOISTURE = NodeId("soil_moisture")
BRIEFING = NodeId("briefing")


@dataclass(frozen=True, slots=True)
class BriefingInput:
    """The request and exactly two typed direct prerequisite payloads."""

    request: BriefingRequest
    rainfall: RainfallReading
    soil_moisture: SoilMoistureReading


class DrySpellBriefingAgent(BaseAgent[BriefingInput, str]):
    """Format synthetic observations without thresholds, predictions or advice."""

    async def _execute(self, agent_input: BriefingInput) -> str:
        return (
            "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
            f"Site: {agent_input.request.site_label}\n"
            f"Rainfall (fictional, last {agent_input.rainfall.period_days} days): "
            f"{agent_input.rainfall.total_mm:.1f} mm\n"
            f"Soil moisture (fictional): {agent_input.soil_moisture.percent:.1f}%\n"
            "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
            "This is a reference demonstration, not a forecast or farming recommendation."
        )


def _tool_arguments(context: WorkflowNodeContext[BriefingRequest]) -> Mapping[str, object]:
    return {"request": context.input_data}


def _request(arguments: Mapping[str, object]) -> BriefingRequest:
    request = arguments.get("request")
    if not isinstance(request, BriefingRequest):
        raise ToolError("demo provider requires a BriefingRequest")
    return request


def _briefing_input(context: WorkflowNodeContext[BriefingRequest]) -> BriefingInput:
    rainfall = context.dependency_result(RAINFALL)
    moisture = context.dependency_result(SOIL_MOISTURE)
    if (
        rainfall.status is not ExecutionStatus.SUCCESS
        or not rainfall.has_value
        or moisture.status is not ExecutionStatus.SUCCESS
        or not moisture.has_value
    ):
        raise AgentError("demo briefing requires two successful dependencies")
    if not isinstance(rainfall.value, RainfallReading) or not isinstance(
        moisture.value, SoilMoistureReading
    ):
        raise AgentError("demo briefing requires rainfall and soil moisture readings")
    return BriefingInput(context.input_data, rainfall.value, moisture.value)


def build_workflow(
    *,
    rainfall_provider: RainfallProvider,
    soil_moisture_provider: SoilMoistureProvider,
) -> tuple[Runtime, SequentialWorkflowExecutor[BriefingRequest]]:
    """Build fresh unstarted composition with explicit resource-free providers."""
    if not callable(rainfall_provider) or not callable(soil_moisture_provider):
        raise ToolError("demo providers must be callable")

    async def rainfall_tool(arguments: Mapping[str, object]) -> ToolResult:
        reading = await rainfall_provider(_request(arguments))
        if not isinstance(reading, RainfallReading):
            raise ToolError("demo rainfall provider must return a RainfallReading")
        return ToolResult(reading, metadata={"source": "fictional-demo", "provider": "rainfall"})

    async def moisture_tool(arguments: Mapping[str, object]) -> ToolResult:
        reading = await soil_moisture_provider(_request(arguments))
        if not isinstance(reading, SoilMoistureReading):
            raise ToolError("demo soil provider must return a SoilMoistureReading")
        return ToolResult(
            reading, metadata={"source": "fictional-demo", "provider": "soil_moisture"}
        )

    runtime = Runtime.from_settings(
        AgentOSSettings(_env_file=None, environment="demo", log_level="WARNING")
    )
    agent = DrySpellBriefingAgent("demo-briefing")
    runtime.register_component(agent)
    rainfall = FunctionTool(ToolSpec("demo-rainfall", "Read fictional rainfall."), rainfall_tool)
    moisture = FunctionTool(
        ToolSpec("demo-soil-moisture", "Read fictional soil moisture."), moisture_tool
    )
    graph = WorkflowGraph(
        (
            WorkflowNodeSpec(RAINFALL),
            WorkflowNodeSpec(SOIL_MOISTURE),
            WorkflowNodeSpec(BRIEFING, (RAINFALL, SOIL_MOISTURE)),
        )
    )
    executor = SequentialWorkflowExecutor(
        graph,
        [
            WorkflowNodeBinding[BriefingRequest](
                RAINFALL, tool_node(rainfall.invoke, input_mapper=_tool_arguments)
            ),
            WorkflowNodeBinding[BriefingRequest](
                SOIL_MOISTURE, tool_node(moisture.invoke, input_mapper=_tool_arguments)
            ),
            WorkflowNodeBinding[BriefingRequest](
                BRIEFING, agent_node(agent.run, input_mapper=_briefing_input)
            ),
        ],
    )
    return runtime, executor


def _briefing_text(
    report: ExecutionResult[Mapping[NodeId, ExecutionResult[object]]],
) -> str:
    if report.status is not ExecutionStatus.SUCCESS or not report.has_value or report.value is None:
        raise WorkflowError("demo briefing did not complete")
    outcome = report.value.get(BRIEFING)
    if (
        outcome is None
        or outcome.status is not ExecutionStatus.SUCCESS
        or not outcome.has_value
        or not isinstance(outcome.value, str)
    ):
        raise WorkflowError("demo briefing did not produce text")
    return outcome.value


async def run_demo(*, scenario: str = "default") -> str:
    """Run one fixed fictional scenario with managed lifecycle and cleanup."""
    if scenario not in ("default", "alternate"):
        raise ValueError("unknown fictional demo scenario")
    alternate = scenario == "alternate"
    runtime, executor = build_workflow(
        rainfall_provider=alternate_rainfall if alternate else demo_rainfall,
        soil_moisture_provider=alternate_soil_moisture if alternate else demo_soil_moisture,
    )
    primary: BaseException | None = None
    try:
        await runtime.initialize_async()
        await runtime.start_async()
        report = await runtime.run_workflow(
            executor,
            BriefingRequest(
                "Fictional alternate plot, Sri Lanka"
                if alternate
                else "Fictional dry-zone plot, Sri Lanka"
            ),
        )
        return _briefing_text(report)
    except BaseException as exc:
        primary = exc
        raise
    finally:
        try:
            await runtime.stop_async()
        except Exception:
            if primary is None:
                raise
            primary.add_note("AgriFlow demo cleanup also failed.")


def main() -> None:
    """Print demo text or a fixed safe diagnostic; propagate process controls."""
    try:
        text = asyncio.run(run_demo())
    except Exception:
        print("AgriFlow DEMO briefing unavailable.", file=sys.stderr)
        raise SystemExit(1) from None
    print(text)


if __name__ == "__main__":
    main()
