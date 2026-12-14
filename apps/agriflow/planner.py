"""Conservative offline question planning, separate from catalog execution."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from typing import Literal

from apps.agriflow.historical_workflow import CATALOG, HISTORICAL_WORKFLOW, run_selected

MAX_QUESTION_BYTES = 512
AVAILABLE_WINDOW = "Colombo (CEM00043466), 2020-01-01 through 2020-01-07"
Outcome = Literal["execute", "clarify", "unsupported"]
Executor = Callable[[str], Awaitable[dict[str, object]]]


@dataclass(frozen=True, slots=True)
class Decision:
    """A bounded, explainable selection; only execute carries a catalog ID."""

    outcome: Outcome
    workflow_id: str | None
    reason: str


def validate_question(question: str) -> str:
    """Validate caller data before normalization; empty input may clarify."""
    if not isinstance(question, str):
        raise ValueError("question must be a string")
    try:
        size = len(question.encode("utf-8"))
    except UnicodeEncodeError:
        raise ValueError("question must be valid UTF-8") from None
    if size > MAX_QUESTION_BYTES or any(
        unicodedata.category(char) == "Cc" and char not in "\t\r\n" for char in question
    ):
        raise ValueError("question exceeds the supported input contract")
    return question


def _normalize(question: str) -> str:
    normalized = unicodedata.normalize("NFKC", question).casefold()
    normalized = re.sub("[\u2013\u2014\u2212]", "-", normalized)
    return " ".join(normalized.split()).rstrip(".!?")


_HISTORICAL = frozenset(
    _normalize(text)
    for text in (
        "How much precipitation did Colombo receive from January 1 to January 7, 2020?",
        "Show Colombo rainfall for 2020-01-01 through 2020-01-07.",
        "What was the total rain in Colombo during January 1-7, 2020?",
    )
)
_FICTIONAL = {
    f"{verb} the {scenario} fictional briefing": "agriflow.dry_spell"
    + (".alternate" if scenario == "alternate" else "")
    for verb in ("run", "show")
    for scenario in ("default", "alternate")
}


def plan(question: str) -> Decision:
    """Plan without executing; unknown paraphrases never trigger a workflow."""
    text = _normalize(validate_question(question))
    words = set(re.findall(r"[a-z]+", text))
    if not text:
        return Decision(
            "clarify", None, "Please enter a question or an explicit fictional briefing request."
        )
    if "fictional" in words and (
        bool(words & {"colombo", "historical", "precipitation", "rainfall", "rain"})
        or {"default", "alternate"} <= words
    ):
        return Decision(
            "clarify",
            None,
            "Please ask for one workflow at a time; "
            "keep historical and fictional requests separate.",
        )
    if text in _HISTORICAL:
        return Decision(
            "execute",
            HISTORICAL_WORKFLOW,
            "The requested Colombo dates match the packaged seven-day historical window.",
        )
    if text in _FICTIONAL:
        workflow_id = _FICTIONAL[text]
        scenario = "alternate" if workflow_id.endswith(".alternate") else "default"
        return Decision(
            "execute", workflow_id, f"You explicitly requested the {scenario} fictional briefing."
        )
    if words & {"tomorrow", "forecast", "future"}:
        return Decision(
            "unsupported",
            None,
            "Forecasts are unavailable; only a fixed historical sample "
            "and fictional briefings are supported.",
        )
    if text == "how much rain did colombo get":
        return Decision(
            "clarify",
            None,
            f"Please specify the period. Available historical window: {AVAILABLE_WINDOW}.",
        )
    return Decision(
        "unsupported",
        None,
        "That request is outside the supported question patterns. "
        f"Available historical window: {AVAILABLE_WINDOW}; "
        "or request a default or alternate fictional briefing.",
    )


async def answer_question(question: str, *, execute: Executor | None = None) -> dict[str, object]:
    """Execute exactly one catalog entry only after an unambiguous supported plan."""
    decision = plan(question)
    result: dict[str, object] | None = None
    if decision.outcome == "execute":
        if decision.workflow_id is None:
            raise ValueError("executable decision requires a workflow ID")
        CATALOG.get(decision.workflow_id)
        result = await (execute or run_selected)(decision.workflow_id)
    return {"schema_version": 1, "decision": asdict(decision), "result": result}
