# Sprint 5 — two-scenario pilot

## Owner authorization and baseline

Owner authorization received 2026-12-08 in the implementation request. This is
a Sprint 5-only exception to per-task approval: execute 5.1–5.5 in order; edit,
test, repair in scope, stage, make focused commits, push feat/sprint-5-scenarios,
open one draft PR to main and mark ready after final verification. Continue
between tasks. Preserve standing AGENTS.md policies and existing worktrees,
stashes, backups and generated site. Stop for owner merge approval. No merge,
auto-merge, tag, publication, dependency upgrade, framework API change or Sprint 6
data integration is authorized. Escalate changes to those boundaries.

Workspace: E:/Projects/ai-agriflow-sprint-5. Primary checkout remains intact.
Origin verified: https://github.com/anfazmzbd-aus/ai-agriflow.git.
Baseline main: 89c5fa80f00827513e6be6a57fc0e239ddd63d13.

[v0.3.0 Sprint 4 Alpha](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.3.0)
is a published GitHub pre-release (release ID 472332237), published 2026-12-07
at 18:54:44 Asia/Colombo. The annotated tag resolves to
227284b17bd6941eb9740edf890e8f8e7bc5ddbf (PR #23).
Sprint 5 starts from later PR #24 maintenance baseline
89c5fa80f00827513e6be6a57fc0e239ddd63d13; that maintenance is outside the release.
This is an Alpha demonstration, not production-ready or a PyPI publication.

GitHub release API verified draft=false, prerelease=true, published_at
2026-12-07T13:24:44Z; remote annotated tag 05f3956a resolves to the commit above.

## Frozen product contract

Default: existing site, rainfall 5.0 mm / seven days, moisture 18.0%; preserve
run_demo(), provider/build_workflow contracts and no-argument bridge bytes.
Alternate: fictional alternate site, rainfall 12.5 mm / three days, moisture
42.0%. Both provider values must traverse existing tool nodes and briefing join.

HTTP POST body must be empty. No query or exactly scenario=default maps to
the existing no-argument bridge. Exactly scenario=alternate maps to the fixed
arguments --scenario alternate. Reject blank, unknown, duplicate and extra query
parameters and all nonempty bodies (including whitespace) with 400 before launch.
Preserve GET 405 and 409/502/504 responses. Python accepts explicit default and
alternate; invalid CLI selection exits nonzero with empty stdout and a fixed
diagnostic. Keep shell:false, application-owned arrays, schema 1 six-field
envelope, UTF-8 plus LF, 16,384-byte limit, process-control propagation and cleanup.

### Complete default briefing (frozen before implementation)

```text
AgriFlow DEMO — fictional Sri Lankan dry-spell briefing
Site: Fictional dry-zone plot, Sri Lanka
Rainfall (fictional, last 7 days): 5.0 mm
Soil moisture (fictional): 18.0%
Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.
This is a reference demonstration, not a forecast or farming recommendation.
```

### Complete alternate briefing (frozen before implementation)

```text
AgriFlow DEMO — fictional Sri Lankan dry-spell briefing
Site: Fictional alternate plot, Sri Lanka
Rainfall (fictional, last 3 days): 12.5 mm
Soil moisture (fictional): 42.0%
Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.
This is a reference demonstration, not a forecast or farming recommendation.
```

## Ordered tasks and acceptance

| Task | Scope | Acceptance |
| --- | --- | --- |
| 5.1 | Reconcile checkpoint, metadata and contract | Remote release verified; historical evidence retained; docs and repo gates |
| 5.2 | Python scenarios and installed bridge acceptance | Both injected values, period, exact bytes, defaults, invalid input, safe failures |
| 5.3 | Strict HTTP selector and fixed runner mapping | Valid mappings; rejection before launch; timeout/admission/limits/recovery retained |
| 5.4 | Accessible dashboard selector | Default selected; no request on load/change; stale output cleared; pending disabled; both real 390 px paths |
| 5.5 | Integrated validation, operator guide and benchmark | Full local gates; fresh wheel and extracted-sdist dashboard; exact-head verify/browser CI; stop before merge |

No new dependencies, core framework edits, live data, thresholds or farming advice.
Main risks: accidentally changing default bytes; bypassing one provider; accepting
unbounded bodies; unsafe subprocess input; stale results; confusing historical CI
with local evidence. Tests must exercise these boundaries without external APIs.

## Benchmark method

Implementation start is recorded in the external events.jsonl at the first edit.
Record per-task start/end, commits, outcomes and rework; first real alternate
browser success, first PR CI result and final ready time. Count owner decisions,
failed verification attempts and corrective commits. Filesystem/tool permission
waits are distinct from product decisions. Separate observed CI/approval waits
and implementation wall intervals; hands-on effort may be unavailable.
Compare Sprint 4 PRs #18–22 only, excluding release/maintenance, using GitHub
timestamps for comparable PR-open-to-green intervals. An early draft PR changes
that interval and must be labeled. Do not infer historical owner waits or effort,
or claim percentage speedup from unlike intervals. Raw logs stay outside Git.

External evidence: C:/Users/USER/AppData/Local/Temp/agriflow-sprint5-pilot.


## Measured pilot record — local acceptance 2026-12-08T20:53:35+05:30

All local times below include Asia/Colombo UTC+05:30; GitHub timestamps retain Z.

| Task | Start | End / checkpoint | Commit | Verification |
| --- | --- | --- | --- | --- |
| 5.1 | 2026-12-08T20:32:44+05:30 | 2026-12-08T20:36:06+05:30 | `cb33fdd` | Passed; see STATUS and external logs |
| 5.2 | 2026-12-08T20:36:37+05:30 | 2026-12-08T20:40:38+05:30 | `811784a` | Passed; see STATUS and external logs |
| 5.3 | 2026-12-08T20:41:06+05:30 | 2026-12-08T20:43:16+05:30 | `89d20b2` | Passed; see STATUS and external logs |
| 5.4 | 2026-12-08T20:43:30+05:30 | 2026-12-08T20:45:41+05:30 | `4ca4db0` | Passed; see STATUS and external logs |
| 5.5 | 2026-12-08T20:48:17+05:30 | Local acceptance 2026-12-08T20:53:35+05:30; readiness recorded externally | task(5.5) handoff commit; SHA in external final report | All local/package gates passed; final-head CI still required |

Implementation began 2026-12-08T20:32:44+05:30. First real alternate browser success:
2026-12-08T20:43:48.875+05:30 (Playwright timestamp attachment).
Draft PR [#25](https://github.com/anfazmzbd-aus/ai-agriflow/pull/25) opened
2026-12-08T15:18:14Z before Task 5.5 completion. First PR verify result:
2026-12-08T15:19:27Z; both jobs green at 2026-12-08T15:19:54Z on 4ca4db0,
run [48091888505](https://github.com/anfazmzbd-aus/ai-agriflow/actions/runs/48091888505).
That is 100 seconds from draft opening to both green. This is
intermediate-head evidence, not acceptance of the final handoff commit.
Final exact-head CI, task-5.5 SHA and readiness time go into the PR and external
final-benchmark.json after the final commit, avoiding self-referential Git hashes.

### Historical comparison: Sprint 4 Tasks 4.1–4.5 only

| PR | Opened (UTC) | All PR CI jobs completed (UTC) | Open to green | Job set |
| --- | --- | --- | --- | --- |
| [#18](https://github.com/anfazmzbd-aus/ai-agriflow/pull/18) | 2026-12-03T19:15:15Z | 2026-12-03T19:16:27Z | 72 s | verify |
| [#19](https://github.com/anfazmzbd-aus/ai-agriflow/pull/19) | 2026-12-04T13:38:47Z | 2026-12-04T13:39:38Z | 51 s | verify |
| [#20](https://github.com/anfazmzbd-aus/ai-agriflow/pull/20) | 2026-12-04T16:38:08Z | 2026-12-04T16:39:26Z | 78 s | verify |
| [#21](https://github.com/anfazmzbd-aus/ai-agriflow/pull/21) | 2026-12-07T03:26:20Z | 2026-12-07T03:27:17Z | 57 s | browser, verify |
| [#22](https://github.com/anfazmzbd-aus/ai-agriflow/pull/22) | 2026-12-07T08:23:04Z | 2026-12-07T08:24:08Z | 64 s | browser, verify |

These are GitHub PR creation and exact final-head job completion timestamps,
not hands-on effort. Sprint 4 used five PRs; this pilot uses one early draft PR.
Historical observed delivery window from first PR opening to last PR merge is
2026-12-03T19:15:15Z to 2026-12-07T08:28:59Z (3d 13h 13m 44s), excluding
release and maintenance. Implementation-start/ready timestamps, owner decision
counts, approval waits and rework for Sprint 4 are unavailable. Different scopes,
CI job sets and draft timing prevent a defensible percentage speedup claim.

Pilot scope/product decisions requested during implementation: 0. The owner merge
decision is the separate final gate. Filesystem permission was needed for the
owner-requested worktree outside session writable roots; actual human prompt
count and approval wait duration are unavailable. Do not infer waits from tool
latency. Initial CI overlapped local package work, so it is not additive delivery
time; final-head CI waiting is measured in the external report where observable.
Hands-on effort and a precise wait-subtracted implementation duration are
unavailable; per-task wall intervals above include verification and tool latency.

Failed verification commands: 3 (Task 5.1 pytest: 627 passed/7 setup errors from
missing external basetemp parent; Task 5.2 initial lint/style; Task 5.2 focused
tests: 40 passed/6 Windows stderr-newline failures). Repaired within the same
tasks, followed by successful reruns. One additional harness console-encoding
error occurred after successful MkDocs and was repaired without product changes.
One read-only environment probe failed before setup; it was not a test run.
Corrective commits: 0; repairs occurred before each focused task commit.
No skipped tests, weakened coverage gate, lock changes or framework edits.

### Final local candidate artifacts

- `agentos_agriflow-0.3.0-py3-none-any.whl` SHA-256: `f92cf28fd2410f394543343ff7b70164e69ce09e689d68846fe9997ea6f04e66` (47848 bytes).
- `agentos_agriflow-0.3.0.tar.gz` SHA-256: `1b71c1bf241f8336da145837f250f8bb2a940b11b0631b42e28523853999679f` (241892 bytes).

These are unreleased Sprint 5 local candidates retaining package version 0.3.0;
they are distinct from the published v0.3.0 assets. No version bump/publication.
Fresh installed-wheel report: `C:/Users/USER/AppData/Local/Temp/agriflow-sprint5-pilot/5.5/wheel-report.json`.
Fresh sdist environment/report: `C:/Users/USER/AppData/Local/Temp/agriflow-sprint5-pilot/5.5/sdist-browser/report.json`.
All 47 installed versions matched the lock; source/archive/installed module bytes
matched. JSON commands produced exact UTF-8/LF bytes (471 default; 473 alternate).
Extracted sdist used its own .venv and clean locked npm install; 44 Node and
16 browser tests passed, including both real scenarios at 390 px. Cache/env,
generated Next output and tsbuildinfo archive hygiene passed.

Python 3.13.14; Node 24.11.1; npm 11.21.3; uv 0.9.16; Next 16.4.5;
Playwright 1.65.2. Raw commands with complete argv, cwd, start/end, exit codes,
logs, historical API snapshots and screenshots: `C:/Users/USER/AppData/Local/Temp/agriflow-sprint5-pilot`.

| Final local command group (full argv in events.jsonl) | Exit |
| --- | --- |
| `5.5-python-version` | 0 |
| `5.5-node-version` | 0 |
| `5.5-npm-version` | 0 |
| `5.5-uv-version` | 0 |
| `5.5-clean-npm-ci` | 0 |
| `5.5-chromium` | 0 |
| `5.5-node` | 0 |
| `5.5-frontend-build` | 0 |
| `5.5-typecheck` | 0 |
| `5.5-browser` | 0 |
| `5.5-pytest` | 0 |
| `5.5-lint` | 0 |
| `5.5-format` | 0 |
| `5.5-mypy-src` | 0 |
| `5.5-mypy-app` | 0 |
| `5.5-docs` | 0 |
| `5.5-build` | 0 |
| `5.5-diff` | 0 |
| `5.5-mypy-validation` | 0 |
| `5.5-export` | 0 |
| `5.5-wheel-venv` | 0 |
| `5.5-wheel-runtime` | 0 |
| `5.5-wheel-install` | 0 |
| `5.5-wheel-pip-check` | 0 |
| `5.5-wheel-acceptance` | 0 |
| `5.5-sdist-sync` | 0 |
| `5.5-sdist-npm-ci` | 0 |
| `5.5-sdist-node` | 0 |
| `5.5-sdist-build` | 0 |
| `5.5-sdist-typecheck` | 0 |
| `5.5-sdist-browser` | 0 |

Review: no AgentOS/framework, dependency, lock, build-policy or CI-policy changes.
Default bytes, six-field envelope, child admission/timeout/limits, safe failures,
process controls, managed cleanup and explicit retry remain covered. Scenario
values pass through both actual tool prerequisites; HTTP rejects input before
execution and shell-free argv are fixed. This remains a local synthetic demo,
without authentication, durable execution, live data or farming advice.
