# Release candidate checkpoint — 2026-12-02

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

## Historical Sprint 3 records and reproducible procedures

Earlier checkpoint statements below retain their original provenance and do not override the current gate above.

# Codex starting instructions

## Current checkpoint — 2026-12-01

Read AGENTS.md, STATUS.md, TASKS.md and VERIFICATION.md first. Inspect Git status,
recent commits and worktrees before any action. Task 3.6 is closed: PR #15,
merge 81895ddd4f9ebd754ad62649d1a728fc1828de14, successful post-merge verify
run 46379349335. Task 3.7 system validation/handoff is a separately authorized
local candidate; use its actual gate in STATUS.md rather than historical prompts.

Preserve original edits and historical worktrees/sites. Do not switch a protected
checkout, infer next-task authorization, weaken checks or treat passing tests as
commit approval. Separate explicit approval is required for staging, commit,
push, PR and merge. Release/tag/package publication requires separate approval.
Published v0.1.0 remains the Sprint 2 Alpha, distinct from unreleased main.

## Historical reconstructed-baseline instructions

The following original startup instructions document an earlier checkpoint.
They are retained for provenance and do not direct the current task.


1. Open the repository root in Codex and read `AGENTS.md`.
2. Inspect `git status`, `git log --oneline -5`, `docs/handoff/STATUS.md`, and `docs/handoff/TASKS.md`.
3. Run the baseline checks in README and compare this reconstructed tree to any existing AgentOS project before merging.
4. **Do not implement Task 2.3.2 yet.** First present the proposed `ExecutionResult[T]` design, invariants, files, tests, and acceptance criteria; request authorization to start.
5. After start authorization, implement only Task 2.3.2, run checks, report evidence, and request separate approval to commit.
6. After commit approval, commit, report SHA, and wait for separate authorization for the next task.
