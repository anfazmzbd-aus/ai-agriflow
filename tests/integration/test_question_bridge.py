"""Question subprocess serialization and failure boundaries without a shell."""

from __future__ import annotations

import io
import json
import sys

import pytest
from apps.agriflow import question_demo


def test_bridge_serializes_utf8_data(
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    """Pass Unicode/quoted text as data and serialize before stdout emission."""
    supplied = 'hello "quoted" 雨'
    monkeypatch.setattr(
        sys, "stdin", io.TextIOWrapper(io.BytesIO(json.dumps({"question": supplied}).encode()))
    )
    calls: list[str] = []

    async def answer(question: str) -> dict[str, object]:
        calls.append(question)
        return {"value": question}

    monkeypatch.setattr(question_demo, "answer_question", answer)
    question_demo.main()
    output = capsysbinary.readouterr()
    assert output.err == b""
    assert (
        output.out
        == (
            json.dumps({"value": supplied}, ensure_ascii=False, separators=(",", ":")) + "\n"
        ).encode()
    )
    assert calls == [supplied]


def test_stdin_read_is_bounded(
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    """Stop reading at limit plus one and never produce a partial document."""
    raw = io.BytesIO(b"x" * 4096)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(raw))
    with pytest.raises(SystemExit) as error:
        question_demo.main()
    assert error.value.code == 1
    assert raw.tell() == 2049
    output = capsysbinary.readouterr()
    assert output.out == b""
    assert output.err == b"AgriFlow question could not be completed.\n"


@pytest.mark.parametrize("failure", [RuntimeError("private"), KeyboardInterrupt(), SystemExit(7)])
def test_execution_failure_and_controls(
    failure: BaseException,
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    """Ordinary failures are safe; process control exceptions propagate."""
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b'{"question":""}')))

    async def answer(_: str) -> dict[str, object]:
        raise failure

    monkeypatch.setattr(question_demo, "answer_question", answer)
    with pytest.raises(
        SystemExit if isinstance(failure, RuntimeError) else type(failure)
    ) as caught:
        question_demo.main()
    if not isinstance(failure, RuntimeError):
        assert caught.value is failure
    output = capsysbinary.readouterr()
    assert output.out == b""
    expected = (
        b"AgriFlow question could not be completed.\n" if isinstance(failure, RuntimeError) else b""
    )
    assert output.err == expected


def test_oversized_output_emits_no_partial_result(
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    """Check the serialized byte limit before emitting any success data."""
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b'{"question":""}')))

    async def answer(_: str) -> dict[str, object]:
        return {"value": "x" * 16_384}

    monkeypatch.setattr(question_demo, "answer_question", answer)
    with pytest.raises(SystemExit):
        question_demo.main()
    assert capsysbinary.readouterr().out == b""
