"""Verify the real executable and fixed subprocess boundary."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys

import pytest
from apps.agriflow import browser_demo

EXPECTED = (
    "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
    "Site: Fictional dry-zone plot, Sri Lanka\n"
    "Rainfall (fictional, last 7 days): 5.0 mm\n"
    "Soil moisture (fictional): 18.0%\n"
    "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
    "This is a reference demonstration, not a forecast or farming recommendation."
)


def test_real_module_utf8() -> None:
    """Execute real providers and Runtime even with an ASCII text-stream setting."""
    result = subprocess.run(
        [sys.executable, "-m", "apps.agriflow.browser_demo"],
        capture_output=True,
        env=dict(os.environ, PYTHONIOENCODING="ascii"),
        timeout=30,
        check=False,
    )
    assert result.returncode == 0
    assert result.stderr == b""
    assert len(result.stdout) <= browser_demo.MAX_DOCUMENT_BYTES
    assert result.stdout.endswith(b"\n")
    assert b"\xe2\x80\x94" in result.stdout
    assert json.loads(result.stdout.decode("utf-8")) == {
        "schema_version": 1,
        "status": "success",
        "workflow": "agriflow.dry_spell",
        "execution": "python",
        "data_mode": "synthetic",
        "briefing": EXPECTED,
    }


def test_delegation(
    monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    """Await run_demo exactly once and forward distinctive text without rewriting."""
    calls = 0

    async def run() -> str:
        nonlocal calls
        calls += 1
        return 'Distinctive — "\\ text\nsecond line'

    monkeypatch.setattr(browser_demo, "run_demo", run)
    browser_demo.main()
    captured = capsysbinary.readouterr()
    assert calls == 1
    assert captured.err == b""
    assert json.loads(captured.out.decode("utf-8"))["briefing"] == (
        'Distinctive — "\\ text\nsecond line'
    )


@pytest.mark.parametrize("error", [ValueError("private payload"), TimeoutError("private timeout")])
def test_safe_failure(
    error: Exception, monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    """Ordinary failures emit no JSON, payload or traceback."""

    async def run() -> str:
        raise error

    monkeypatch.setattr(browser_demo, "run_demo", run)
    with pytest.raises(SystemExit) as caught:
        browser_demo.main()
    assert caught.value.code == 1
    captured = capsysbinary.readouterr()
    assert captured.out == b""
    assert captured.err == b"AgriFlow DEMO briefing unavailable.\n"


@pytest.mark.parametrize("error", [asyncio.CancelledError(), KeyboardInterrupt(), SystemExit(7)])
def test_controls_propagate(
    error: BaseException,
    monkeypatch: pytest.MonkeyPatch,
    capsysbinary: pytest.CaptureFixture[bytes],
) -> None:
    """Cancellation and process controls are never translated into ordinary failure."""

    async def run() -> str:
        raise error

    monkeypatch.setattr(browser_demo, "run_demo", run)
    with pytest.raises(type(error)) as caught:
        browser_demo.main()
    assert caught.value is error
    captured = capsysbinary.readouterr()
    assert captured.out == captured.err == b""


@pytest.mark.parametrize("extra", [0, 1])
def test_document_boundary(
    extra: int, monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    """Count UTF-8 bytes including escaped text and final LF at the exact limit."""
    text = ""

    async def run() -> str:
        return text

    monkeypatch.setattr(browser_demo, "run_demo", run)
    browser_demo.main()
    overhead = len(capsysbinary.readouterr().out)
    remaining = browser_demo.MAX_DOCUMENT_BYTES - overhead
    text = "é" * (remaining // 2) + "x" * (remaining % 2 + extra)
    if extra:
        with pytest.raises(SystemExit) as caught:
            browser_demo.main()
        assert caught.value.code == 1
        captured = capsysbinary.readouterr()
        assert captured.out == b""
        assert captured.err == b"AgriFlow DEMO briefing unavailable.\n"
    else:
        browser_demo.main()
        captured = capsysbinary.readouterr()
        assert len(captured.out) == browser_demo.MAX_DOCUMENT_BYTES
        assert json.loads(captured.out.decode("utf-8"))["briefing"] == text
        assert captured.err == b""
