from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypedDict

from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from agentos.workflows import SimpleWorkflow, WorkflowContext, WorkflowStep


class AdapterState(TypedDict):
    """Vendor graph state containing the framework context."""

    context: WorkflowContext


def _node(step: WorkflowStep) -> Callable[[AdapterState], Awaitable[AdapterState]]:
    async def invoke(state: AdapterState) -> AdapterState:
        return {"context": await step.handler(state["context"])}

    return invoke


@dataclass(frozen=True, slots=True)
class LangGraphAdapter:
    """Adapter boundary for compiling AgentOS workflows into LangGraph graphs."""

    workflow: SimpleWorkflow

    def describe(self) -> dict[str, object]:
        """Return LangGraph-ready workflow metadata without compiling a graph."""
        return {
            "engine": "langgraph",
            "workflow": self.workflow.name,
            "steps": [step.name for step in self.workflow.steps],
        }

    def compile(self) -> CompiledStateGraph[AdapterState, None, AdapterState, AdapterState]:
        """Compile real LangGraph nodes without invoking the native executor."""
        graph = StateGraph(AdapterState)
        previous = START
        for step in self.workflow.steps:
            graph.add_node(step.name, RunnableLambda(_node(step)))
            graph.add_edge(previous, step.name)
            previous = step.name
        graph.add_edge(previous, END)
        return graph.compile(name=self.workflow.name)

    async def run(self, context: WorkflowContext | None = None) -> WorkflowContext:
        """Invoke the compiled graph; failures and cancellation propagate."""
        result = await self.compile().ainvoke({"context": context or WorkflowContext()})
        context_result = result["context"]
        if not isinstance(context_result, WorkflowContext):
            raise TypeError("LangGraph returned invalid workflow context")
        return context_result
