# AgentOS AgriFlow Platform

AgentOS AgriFlow is an early-stage Python framework and reference application for agentic
workflows. The AgriFlow application is a development reference, not a production agriculture
product.

## Version

Current release: [0.3.0 Sprint 4 Alpha GitHub pre-release](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.3.0).
It is an early-stage release, not production-ready.

Version 0.3.0 was published on 2026-12-07 (GitHub release ID 472332237).
See [release notes](CHANGELOG.md#030--sprint-4-alpha).
The wheel supplies the Python bridge; the sdist includes the frontend source
and lockfile for building the dashboard using its operator guide.

## Stack

- Python >=3.13
- uv for dependency management
- Hatchling for packaging
- Pydantic v2 and Pydantic Settings v2
- structlog for structured logging
- AgentOS contracts for in-process sequential DAG execution; LangGraph isolated behind its adapter
- pytest, Ruff, and mypy for quality gates
- MkDocs Material for documentation
- Docker and GitHub Actions tooling

## Quick Start

```bash
uv sync --locked --extra dev
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv build
```

Run either supported application CLI form:

```bash
uv run agriflow
uv run agriflow health
```

## Sprint 2 and Release Status

As of 2026-11-13, Sprint 2 is complete and the v0.1.0 Alpha is published as a GitHub
pre-release. [PR #8](https://github.com/anfazmzbd-aus/ai-agriflow/pull/8) merged to
main; release tag v0.1.0 targets
073bfb796e473715f1b42f99aa32afe32fdfda1c. The critical certifi fix updates
2026.7.22 to 2026.10.23. The 2026-11-11 offline OSV scan reconciled all 82
third-party locked packages and found no matching advisories in that database snapshot;
this is not a guarantee against unknown or future advisories. The release is not
production-ready. This paragraph records the historical Sprint 2 release checkpoint.

## Sprint 3 release and Sprint 4 dashboard

Version 0.3.0 is the published Sprint 4 Alpha GitHub pre-release. Sprint 4
adds the local dashboard demonstration included in v0.3.0; it is
not included in the older v0.2.0 tag. Sprint 5 changes are unreleased.

Run the fictional briefing using the [Windows dashboard quick start](agriflow-nextjs/README.md#local-dashboard-quick-start).


## Known Limitations

- Runtime rejects managed shutdown while its own workflow is active; it does not drain
  standalone in-flight BaseAgent executions. Its public manager and
  service references can be reassigned, breaking core service-binding identity.
- Direct ComponentManager calls bypass Runtime serialization and telemetry. Cancellation
  can interrupt lifecycle cleanup, and stopping a component from `NEW` skips its stop hook.
- Event delivery is in-process and fail-fast; concurrent publications may interleave.
- The wheel contains the `agentos` and `apps` packages; examples and documentation are
  available from the source distribution or repository, not the wheel.
- Durable workflows, distributed orchestration, and production agricultural integrations
  are not included.

## Repository Layout

- `src/agentos/` contains the reusable framework.
- `apps/agriflow/` contains the AgriFlow application.
- `examples/` contains runnable examples.
- `tests/` contains unit, integration, and end-to-end tests.
- `docs/` contains architecture, ADRs, tutorials, and API documentation.

## Development Standards

- Every Python file starts with `from __future__ import annotations`.
- Public APIs require type hints and docstrings.
- Production modules should have corresponding tests.
- Architectural decisions live in `docs/adr/`.

> **Repository fidelity:** This is a reconstructed handoff baseline and may not match the
> original local project. Reconcile its history, source layout, `pyproject.toml`, and
> `uv.lock` before treating it as a migration or replacing files in an original checkout.

## Branching

- `main` stays stable.
- Feature branches may use names such as `feature/runtime` or `feature/event-bus`.
- Sprint releases should be tagged as `v0.1.0`, `v0.2.0`, and onward.

## Historical Sprint 3 candidate checkpoint — before publication

Sprint 3 Tasks 3.1-3.7 are closed. Task 3.7 merged through PR #16 at
117c47eabeb9bd005ba3524906342654587d4c88. Post-merge CI 46685343554 passed
on that exact baseline: Python 3.13.18, 625 tests, 98.38% coverage, lint,
formatting, source typing and package builds. These are baseline results,
not fresh release-candidate results.

Version 0.2.0 is a locally verified Sprint 3 Alpha release candidate.
It is not published or production-ready. Published v0.1.0 remains the Sprint 2
Alpha. Local candidate verification is recorded separately in the handoff;
the baseline CI results above retain their original provenance.
No frontend version or dependency upgrade is included.

Run the fictional local example with:

```console
uv run --locked --no-sync python -m examples.agriflow_dry_spell
```

It uses injected synthetic readings and offers no forecast or farming advice.
See [verification and package acceptance](docs/handoff/VERIFICATION.md) for commands,
source provenance, known limits and the current gate.

This historical candidate wording predates the published v0.2.0 release;
the active release statement above supersedes it.

## Colombo historical precipitation

The separate offline historical report shows seven NOAA record dates,
coverage 7/7 and **114.1 mm** for CEM00043466, COLOMBO, 2020-01-01–07.
It executes validation and aggregation in real LangGraph nodes. See [operator walkthrough](docs/tutorials/colombo-history.md) for exact rows, commands, quality rules, NODD CC0 attribution and the
unresolved older CDO notice discrepancy. Both fictional scenarios remain.
This is later source work; the published v0.3.0 release remains unchanged.

## Ask AgriFlow

The offline question control selects existing historical/default/alternate
workflows and shows its decision and reason. Ambiguous or unsupported questions
return no domain result. See the [exact owner questions and boundaries](docs/tutorials/question-selection.md).
Direct controls and original sample data remain available.
