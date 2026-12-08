# AgentOS AgriFlow

AgentOS AgriFlow is a versioned, production-oriented codebase for building reusable
agent framework components and agriculture-focused workflows.

This repository begins at `v0.1.0` with bootstrap structure, tooling, documentation,
examples, tests, and CI foundations.

Sprint 2 adds executable framework primitives for events, registries, tools, agents,
memory, models, workflows, adapters, telemetry, and runtime composition.

## Published release and current main

[v0.3.0 Sprint 4 Alpha](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.3.0)
is a published GitHub pre-release (release ID 472332237), published 2026-12-07
at 18:54:44 Asia/Colombo. The annotated tag resolves to
227284b17bd6941eb9740edf890e8f8e7bc5ddbf (PR #23).
Sprint 5 starts from later PR #24 maintenance baseline
89c5fa80f00827513e6be6a57fc0e239ddd63d13; that maintenance is outside the release.
This is an Alpha demonstration, not production-ready or a PyPI publication.

## Historical Sprint 3 candidate checkpoint — before publication

The following records the earlier candidate checkpoint; the published-release
status above supersedes its release-status wording.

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

Sprint 3 adds validated DAG topology, typed contexts, sequential execution, managed
Runtime admission, Agent/Tool adapters and a fictional offline dry-spell demo.
