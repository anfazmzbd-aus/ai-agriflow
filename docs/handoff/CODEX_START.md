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
