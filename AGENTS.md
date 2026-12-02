# AgentOS / AgriFlow — Codex Operating Contract

## Mission and boundaries
Build AgentOS, a reusable Python DAG-based AI agent runtime, with AgriFlow as its Sri Lankan agriculture/climate-resilience reference application. Keep the framework independent of the application and of LangGraph-specific APIs; use adapters.

## Current checkpoint

Sprint 3 Tasks 3.1-3.7 are closed. Task 3.7 merged through PR #16 at
117c47eabeb9bd005ba3524906342654587d4c88. Post-merge CI 46685343554 passed
on that exact baseline: Python 3.13.18, 625 tests, 98.38% coverage, lint,
formatting, source typing and package builds. These are baseline results,
not fresh release-candidate results.

Version 0.2.0 is a locally verified Sprint 3 Alpha release candidate, not a
published release. The candidate passed staged review. Published v0.1.0 remains
the Sprint 2 Alpha. Consult Git status and explicit owner approvals for the
current gate. Commit, push, PR, merge, annotated tag creation, tag push and
publication each require separate explicit approval. No frontend version or
dependency upgrade is included.

This remains a reconstructed baseline, not an authoritative migration.

## Mandatory gated workflow
1. Read `docs/handoff/STATUS.md`, `docs/handoff/TASKS.md`, and inspect `git status` and recent commits.
2. Work on exactly ONE numbered task at a time. Before editing, state scope, acceptance criteria, tests, risks, and files to change.
3. Implement production code, matching tests, package exports, example where appropriate, and relevant docs.
4. Run task-specific tests, then full tests, Ruff, mypy, and any applicable build/integration checks. Record actual commands, exit codes and outcomes. Never claim unrun checks passed.
5. Review diff, security, typing, failure paths, backward compatibility, and coverage gaps. Update `docs/handoff/STATUS.md` with evidence.
6. **STOP and request explicit human confirmation.** Passing tests does NOT authorize the next task. Do not commit a task implementation until the user approves the verified diff. Approval to commit one task does not authorize beginning another.
7. After approval, commit only the approved task with `task(2.3.2): ...` style message. Show commit hash and clean/dirty status. STOP again; begin next task only upon separate explicit user instruction.
8. On any failed verification, fix within the same task and rerun checks; never bypass tests, weaken assertions, or silently change acceptance criteria.

## Engineering standards
- Python >=3.13; src layout; typed public APIs; `from __future__ import annotations`.
- Small cohesive modules; standard library for core contracts where practical.
- No secrets in source or Git. No network/paid APIs in unit tests. Mock external integrations.
- Use pytest, Ruff and mypy; no skipped tests without a documented reason and approval.
- Each new behavior must have positive, negative, boundary and regression tests as applicable.
- Each task has independent acceptance criteria and reproducible verification evidence.
- Framework must not import from `apps/agriflow`; isolate LangGraph in adapters.
- Avoid force pushes, rebases of shared branches, destructive resets and unapproved dependency upgrades.
- Never create or modify release signing, cloud resources or production credentials without approval.

## Commit policy
Baseline/bootstrap commits may be prepared for this handoff. Subsequent task implementation commits require explicit approval. Never claim user approval based on silence.

## How to report at the gate
Report: task ID, changed files, implementation summary, commands/results, uncovered risks, `git diff --stat`, and exactly what approval is requested. Ask: **Approve committing this task?**
