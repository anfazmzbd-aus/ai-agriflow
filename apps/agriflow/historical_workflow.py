"""Explicit application catalog selection and real LangGraph execution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from agentos.adapters import LangGraphAdapter
from agentos.registry import Registry
from agentos.workflows import SimpleWorkflow, WorkflowContext, WorkflowStep
from apps.agriflow.dry_spell import run_demo
from apps.agriflow.historical import (
    Observation,
    ValidatedWindow,
    aggregate,
    load_observations,
    validate_observations,
)

HISTORICAL_WORKFLOW = "agriflow.historical_rainfall"


@dataclass(frozen=True, slots=True)
class WorkflowChoice:
    """Application-owned stable catalog entry; selection is not planning."""

    engine: str
    scenario: str = "default"


CATALOG: Registry[WorkflowChoice] = Registry()
CATALOG.register("agriflow.dry_spell", WorkflowChoice("native"))
CATALOG.register("agriflow.dry_spell.alternate", WorkflowChoice("native", "alternate"))
CATALOG.register(HISTORICAL_WORKFLOW, WorkflowChoice("langgraph"))


def build_historical_workflow() -> SimpleWorkflow:
    """Define validation and integer aggregation as separate graph nodes."""

    async def validate(context: WorkflowContext) -> WorkflowContext:
        supplied = context.state.get("observations")
        rows = load_observations() if supplied is None else supplied
        if not isinstance(rows, tuple) or not all(isinstance(row, Observation) for row in rows):
            raise TypeError("observations must be an Observation tuple")
        return context.with_state(validated=validate_observations(rows), nodes=("validate",))

    async def summarize(context: WorkflowContext) -> WorkflowContext:
        validated = context.state["validated"]
        if not isinstance(validated, ValidatedWindow):
            raise TypeError("validation state missing")
        return context.with_state(report=aggregate(validated), nodes=("validate", "aggregate"))

    return SimpleWorkflow(
        HISTORICAL_WORKFLOW,
        [
            WorkflowStep("validate", validate),
            WorkflowStep("aggregate", summarize),
        ],
    )


async def run_selected(workflow_id: str) -> dict[str, object]:
    """Execute an explicitly selected catalog entry using its declared engine."""
    choice = CATALOG.get(workflow_id)
    if choice.engine == "native":
        return {"briefing": await run_demo(scenario=choice.scenario)}
    context = await LangGraphAdapter(build_historical_workflow()).run()
    report = cast("dict[str, object]", context.state["report"])
    return {
        "schema_version": 1,
        "status": "success" if report["total_mm"] is not None else "incomplete",
        "workflow": HISTORICAL_WORKFLOW,
        "execution": "langgraph",
        "data_mode": "historical",
        "report": report,
    }
