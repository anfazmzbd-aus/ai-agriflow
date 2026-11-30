from __future__ import annotations

import pytest
from examples.hello_agent import main


def test_hello_agent_example_runs(capsys: pytest.CaptureFixture[str]) -> None:
    """Hello agent example should produce a friendly message."""
    main()

    captured = capsys.readouterr()
    assert "Hello from AgentOS." in captured.out


def test_agriflow_dry_spell_example_runs(capsys: pytest.CaptureFixture[str]) -> None:
    """The checkout runner must print the exact clearly fictional briefing."""
    from examples.agriflow_dry_spell import main as demo_main

    demo_main()
    assert capsys.readouterr() == (
        "AgriFlow DEMO — fictional Sri Lankan dry-spell briefing\n"
        "Site: Fictional dry-zone plot, Sri Lanka\n"
        "Rainfall (fictional, last 7 days): 5.0 mm\n"
        "Soil moisture (fictional): 18.0%\n"
        "Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.\n"
        "This is a reference demonstration, not a forecast or farming recommendation.\n",
        "",
    )
