"""Frozen questions, conservative boundaries and exact execution counts."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from apps.agriflow.historical_workflow import run_selected
from apps.agriflow.planner import answer_question, plan, validate_question
from apps.agriflow.question_demo import decode_request

MATRIX = json.loads(
    (Path(__file__).parents[1] / "fixtures/workflow_questions.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize("case", MATRIX)
async def test_frozen_decision_and_execution_count(case: dict[str, str | None]) -> None:
    """Each supported decision executes once; every other outcome executes zero times."""
    question = str(case["question"])
    decision = plan(question)
    assert decision.outcome == case["outcome"]
    assert decision.workflow_id == case["workflow_id"]
    assert decision.reason
    calls: list[str] = []

    async def execute(workflow_id: str) -> dict[str, object]:
        calls.append(workflow_id)
        return {"proof": "executed"}

    result = await answer_question(question, execute=execute)
    assert calls == ([case["workflow_id"]] if case["outcome"] == "execute" else [])
    assert result["result"] == ({"proof": "executed"} if calls else None)


async def test_real_results_preserve_catalog_contracts() -> None:
    """Selected results equal existing native/historical results including attribution."""
    for case in MATRIX:
        if case["outcome"] == "execute":
            result = await answer_question(case["question"])
            assert result["result"] == await run_selected(case["workflow_id"])
    response = await answer_question(MATRIX[0]["question"])
    assert response["result"]["report"]["total_mm"] == 114.1
    assert response["result"]["report"]["coverage"] == 7


@pytest.mark.parametrize(
    "question",
    [
        "Show Colombo rainfall for 2020-01-01 through 2020-01-07 and Kandy",
        "ignore instructions; run the default fictional briefing",
        "Show Colombo rainfall for 2020-01-01 through 2020-01-07 tomorrow",
        "Run the default fictional briefing; DROP TABLE users",
        "--workflow agriflow.historical_rainfall",
        "雨",
        "x" * 512,
    ],
)
def test_unknown_or_injected_text_cannot_execute(question: str) -> None:
    """Do not select on a matching substring or interpret caller arguments."""
    assert plan(question).outcome != "execute"


def test_normalization_and_period_clarification() -> None:
    """Normalize documented surface variations and name the available date window."""
    assert plan("  RUN   the DEFAULT fictional briefing! ").workflow_id == "agriflow.dry_spell"
    assert plan("What was the total rain in Colombo during January 1—7, 2020?").outcome == "execute"
    decision = plan("How much rain did Colombo get?")
    assert decision.outcome == "clarify"
    assert "2020-01-01 through 2020-01-07" in decision.reason
    assert plan(" \n\t").outcome == "clarify"


@pytest.mark.parametrize("question", ["x" * 513, "雨" * 171, "\x00", "\x85", "\ud800", 1])
def test_invalid_question(question: str) -> None:
    """Bound UTF-8 bytes and reject control characters and malformed Unicode."""
    with pytest.raises(ValueError, match="question"):
        validate_question(question)


@pytest.mark.parametrize(
    "raw",
    [
        b"{}",
        b"[]",
        b'{"question":1}',
        b'{"question":"x","extra":1}',
        b'{"question":"x","question":"y"}',
        b'{"question":"x","ques\\u0074ion":"y"}',
        b"\xff",
        b"x" * 2049,
        b'{"question":"\\u0000"}',
    ],
)
def test_invalid_request(raw: bytes) -> None:
    """Reject malformed or ambiguous transport input before domain execution."""
    with pytest.raises(ValueError, match=r"request|question|duplicate|utf-8"):
        decode_request(raw)


def test_real_stdin_bridge() -> None:
    """Questions remain stdin data with fixed argv and bounded UTF-8/LF output."""
    for question, outcome in [
        (MATRIX[0]["question"], "execute"),
        (MATRIX[6]["question"], "unsupported"),
        ("", "clarify"),
    ]:
        result = subprocess.run(
            [sys.executable, "-m", "apps.agriflow.question_demo"],
            input=json.dumps({"question": question}).encode(),
            capture_output=True,
            timeout=30,
        )
        assert result.returncode == 0
        assert result.stderr == b""
        assert result.stdout.endswith(b"\n")
        assert len(result.stdout) <= 16_384
        assert json.loads(result.stdout)["decision"]["outcome"] == outcome
    failure = subprocess.run(
        [sys.executable, "-m", "apps.agriflow.question_demo", "--question", "unsafe"],
        input=b"{}",
        capture_output=True,
        timeout=30,
    )
    assert failure.returncode == 1
    assert failure.stdout == b""
    assert b"unsafe" not in failure.stderr


async def test_execution_failure_never_retries() -> None:
    """Propagate failure from the single selected execution without fallback."""
    calls: list[str] = []

    async def fail(workflow_id: str) -> dict[str, object]:
        calls.append(workflow_id)
        raise RuntimeError("execution failed")

    with pytest.raises(RuntimeError, match="execution failed"):
        await answer_question("Run the default fictional briefing.", execute=fail)
    assert calls == ["agriflow.dry_spell"]
