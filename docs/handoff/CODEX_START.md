# Sprint 7 current gate

Owner authorized tasks 7.1–7.5 through one PR ready for review after final
verify/browser CI. See [SPRINT-7-PLAN.md](SPRINT-7-PLAN.md) and STATUS.md.
Stop before merge, release, tags or publication.

## Earlier checkpoint

# Sprint 6 current gate

Tasks 6.1–6.5 authorized in order through one PR; stop before merge.
See [SPRINT-6-PLAN.md](SPRINT-6-PLAN.md) and [STATUS.md](STATUS.md).
Published v0.3.0 remains intact; no tag, release or dependency upgrade.

## Earlier checkpoint

# Sprint 5 pilot checkpoint — 2026-12-08

[v0.3.0 Sprint 4 Alpha](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.3.0)
is a published GitHub pre-release (release ID 472332237), published 2026-12-07
at 18:54:44 Asia/Colombo. The annotated tag resolves to
227284b17bd6941eb9740edf890e8f8e7bc5ddbf (PR #23).
Sprint 5 starts from later PR #24 maintenance baseline
89c5fa80f00827513e6be6a57fc0e239ddd63d13; that maintenance is outside the release.
This is an Alpha demonstration, not production-ready or a PyPI publication.

The owner authorized Tasks 5.1–5.5 in order, focused commits, branch push, one
draft PR and readiness after final verification. Stop before merge. See
[SPRINT-5-PLAN.md](SPRINT-5-PLAN.md) for scope, contracts and benchmark.

## Historical release-preparation evidence — 2026-12-07

The following dated candidate records retain their original provenance. Their
unpublished wording does not describe the current published release.

# v0.3.0 Sprint 4 Alpha release preparation — 2026-12-07

Version 0.3.0 is in local candidate preparation, not published.
[v0.2.0 Sprint 3 Alpha](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.2.0) remains the published
GitHub pre-release. Sprint 4 Tasks 4.1-4.5 are merged through
[PR #22](https://github.com/anfazmzbd-aus/ai-agriflow/pull/22), baseline
[6211819](https://github.com/anfazmzbd-aus/ai-agriflow/commit/62118195f6eb454ea7e664e9c46035b201164c93).
[Post-merge CI 47780756031](https://github.com/anfazmzbd-aus/ai-agriflow/actions/runs/47780756031) is baseline
evidence: Python 3.13.18, 634 Python tests, 98.28% coverage, 18 Node tests and
13 browser tests. Fresh candidate evidence is recorded separately in STATUS.md.
Consult Git status and explicit owner approvals for the current gate. Staging,
commit, push, PR, merge, annotated-tag creation, tag push and publication each
require separate approval. Preserve existing worktrees, local edits and stash.

## Historical dashboard handoff (earlier checkpoint)

# Sprint 4 dashboard handoff — 2026-12-07

Sprint 4 Tasks 4.1-4.4 are merged. Task 4.5 is a documentation and local
verification candidate based on [167a62f](https://github.com/anfazmzbd-aus/ai-agriflow/commit/167a62fdb7094f4e633d95236e1631e2826478b8).
Consult Git status and explicit owner approvals for the current gate. Staging,
commit, push, PR and merge each require separate approval. No version, tag or
release publication change is included. Versioning, tag creation, tag push and
publication each require separate explicit approval.

[v0.2.0 Sprint 3 Alpha](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.2.0) is a published GitHub
pre-release. Sprint 4 merges are later main changes, not a new published release.
The local dashboard runs fictional synthetic data, not forecasts or farming advice.

## Merged milestones

- 4.1 Python bridge: [PR #18](https://github.com/anfazmzbd-aus/ai-agriflow/pull/18); [post-merge CI 47183337947](https://github.com/anfazmzbd-aus/ai-agriflow/actions/runs/47183337947).
- 4.2 Next.js endpoint: [PR #19](https://github.com/anfazmzbd-aus/ai-agriflow/pull/19); [post-merge CI 47346739698](https://github.com/anfazmzbd-aus/ai-agriflow/actions/runs/47346739698).
- 4.3 Dashboard panel: [PR #20](https://github.com/anfazmzbd-aus/ai-agriflow/pull/20); [post-merge CI 47530478903](https://github.com/anfazmzbd-aus/ai-agriflow/actions/runs/47530478903).
- 4.4 Browser tests and Linux CI: [PR #21](https://github.com/anfazmzbd-aus/ai-agriflow/pull/21); [post-merge CI 47743921346](https://github.com/anfazmzbd-aus/ai-agriflow/actions/runs/47743921346).

The briefing uses only synthetic data. POST /api/demo/dry-spell accepts an
empty body and no query; it admits one run per Node process. This is a local,
in-process demonstration, not a public production service. No retries run
automatically. The browser suite has one real Python case at 390 CSS pixels
(document, panel and result-width assertions) and 12 controlled-response cases.
The earlier Task 4.3 duplicate-request trace remains unexplained historical
evidence; later passing one-click tests do not establish its cause.

Start with AGENTS.md, this checkpoint, STATUS.md and TASKS.md, then inspect
Git status, recent commits and worktrees. Preserve local edits and stashes.

## Historical records (earlier gates; not active instructions)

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
