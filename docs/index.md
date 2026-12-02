# AgentOS AgriFlow

AgentOS AgriFlow is a versioned, production-oriented codebase for building reusable
agent framework components and agriculture-focused workflows.

This repository begins at `v0.1.0` with bootstrap structure, tooling, documentation,
examples, tests, and CI foundations.

Sprint 2 adds executable framework primitives for events, registries, tools, agents,
memory, models, workflows, adapters, telemetry, and runtime composition.

## Sprint 3 release candidate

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
