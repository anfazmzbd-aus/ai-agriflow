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

## Sprint 5 reproducible acceptance

Use unchanged locks and Python 3.13 / Node 24. Keep evidence outside the checkout.
From repository root: `uv sync --locked --extra dev --python 3.13`,
`uv run --locked --no-sync pytest -q`, `uv run --locked --no-sync ruff check .`,
`uv run --locked --no-sync ruff format --check .`, `uv run --locked --no-sync mypy src`
and `uv run --locked --no-sync mypy`. Build strict MkDocs with an external
`--site-dir`, and `uv build --offline --out-dir <external-dist>`.

From agriflow-nextjs: `npm.cmd ci`, locked `npx.cmd --no-install playwright install
--with-deps chromium`, `node --test lib/python-demo-runner.test.mjs`,
`npm.cmd run build`, `npm.cmd run typecheck`, `npm.cmd run test:e2e`.
Build generates next-env.d.ts imports; restore only that observed generated diff.
Playwright owns loopback port 3144, workers=1/retries=0, and external reports.
Both real scenarios assert exact requests, envelopes and DOM text at 390 px.

For fresh-wheel acceptance, export the unchanged runtime lock with hashes, install
it and the new wheel in a fresh Python 3.13 environment, run `uv pip check`, then
invoke `tests/packaging/verify_installed_workflow.py` with `-I -X utf8`,
`--source-root`, `--artifacts` and external `--report`. It verifies isolated
installed imports, archive/source bytes, default text/CLI, recovery, and all three
JSON commands (no arguments, explicit default and alternate). It does not import
from editable checkout paths. See historical reproduction details below for
the full argument forms; choose the new candidate's artifact names.

Extract the exact sdist into a fresh external directory using safe extraction;
prepare its own locked Python environment and npm install, build and run its real
browser tests. Compare archive hygiene/source bytes and record SHA-256 for both
artifacts. These local candidate results are distinct from GitHub exact-head CI.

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

## Sprint 4 reproducible commands

From the repository root (Python verify job):

```powershell
uv sync --locked --extra dev --python 3.13
uv run --locked --no-sync pytest -q
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format --check .
uv run --locked --no-sync mypy src
uv build --offline --out-dir "$env:TEMP\agriflow-handoff-dist"
uv run --locked --no-sync mkdocs build --strict --site-dir "$env:TEMP\agriflow-handoff-site"
```

From agriflow-nextjs (browser CI job, Node 24 / Python 3.13):

```powershell
npm.cmd ci
npx.cmd --no-install playwright install --with-deps chromium
node --test lib/python-demo-runner.test.mjs
npm.cmd run typecheck
npm.cmd run build
npm.cmd run test:e2e
```

Chromium is locked by @playwright/test 1.65.2. The install command includes
Linux system dependencies in CI; Windows installs the matching browser.
Playwright starts and stops the production server on 127.0.0.1:3144, expects
that port to be free, and refuses to reuse an unknown server. Build first.
Reports/traces are external in the OS temporary directory by default (see
playwright.config.ts); PLAYWRIGHT_OUTPUT_DIR can select an external location.
The manual quick start uses port 3043 instead. Stop it with Ctrl+C.

## Evidence provenance

Task 4.4 post-merge CI 47743921346 on 167a62f recorded Python 3.13.18,
634 Python tests, 98.28% coverage (unchanged 80% minimum), 18 Node tests and
13 Playwright tests. Lint, format, source typing and package builds passed;
the Linux browser job passed the real-Python 390 px case. These are merged
baseline results, not fresh Task 4.5 runs. Fresh local Task 4.5 evidence is
recorded separately in STATUS.md. Versioning, tagging and publication remain
separate owner gates; the browser main changes are not in v0.2.0.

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

# Sprint 3 verification and handoff

## Current gate and provenance

Task 3.6 is closed: PR #15, main merge
81895ddd4f9ebd754ad62649d1a728fc1828de14, successful post-merge CI
46379349335 on that exact SHA. Its Python 3.13.18 result was 619 tests and
98.38% coverage. Prior Windows local verification used Python 3.13.14.
Neither is a substitute for the final Task 3.7 candidate verification below.

Task 3.7 implementation, local validation and staged review passed.
Determine the current gate from Git status and explicit owner approvals.
Final local results, exact exits, source fingerprints and package checksums are
recorded in STATUS.md and external evidence. No new Task 3.7 CI result is implied before an authorized
commit/push. Published v0.1.0 remains the Sprint 2 Alpha; these are unreleased
main changes, without release/tag/package publication authorization.

## Recorded Task 3.7 local result — 2026-12-01

Codex executed on Windows Python 3.13.14: 30 focused tests and 625 full tests
passed; repository coverage 98.38%, unchanged minimum 80%. Ruff lint/format,
MyPy source/configured/example/both validation files, strict MkDocs and offline
sdist/wheel builds exited 0. Fresh installed-wheel acceptance and uv pip check
exited 0; all 47 installed versions matched the lock and isolated imports/bytes
matched the final artifacts. CLI root/health/help exited 0; invalid-command 2
was expected. Exact commands, historical failed attempts, final artifact hashes,
candidate fingerprints and preservation evidence are recorded in STATUS.md and
the external Task 3.7 evidence directory. Task 3.7 CI has not run.
Historical gate recorded with these local results (2026-12-01, before staged review):
unstaged candidate review, without commit/merge/sprint-close approval.
For the current gate, consult Git status and explicit owner approvals.


## Acceptance coverage map

| Criterion | Existing test evidence | Task 3.7 addition |
| --- | --- | --- |
| Invalid/deep/cyclic graphs, deterministic order, immutable topology | tests/unit/workflows/test_graph.py | Reuse; no duplicate topology test |
| Binding preflight, all statuses, fail-fast, contexts and result ownership | tests/unit/workflows and static fixtures | Reuse unchanged assertions/config |
| Managed admission, shutdown races, safe causes and cancellation | tests/unit/runtime/test_runtime_workflows.py and integration lifecycle tests | Same real application Runtime/executor recovery |
| Agent/Tool mappings, identity, None, explicit status conversion | tests/unit/adapters | Real two-provider/join-agent failure chains |
| Demo provider failures, timeout, malformed data and cleanup | tests/integration/test_agriflow_workflow.py | Four provider error/timeout recovery cases |
| Cancellation after an already completed prefix | Existing synthetic handler cancellation/reuse tests | Cancel soil after rainfall; explicitly rerun |
| Agent failure after two successful tools | BaseAgent/adapter failure unit coverage | Fail briefing once inside _execute; retain nested causes and rerun |
| Installed package and CLI behavior | Prior Task 3.6 external report | Checked-in stdlib verifier, fresh wheel env, exact artifacts/source comparison |

Six new pytest cases reuse the real AgriFlow composition and real wrappers.
Only the agent execution hook is temporarily instrumented for the agent-failure
case; production source is unchanged. Recovery is an explicit new invocation,
never an automatic retry, queue or restart. Old snapshots must remain unchanged.

## Reproduce local gates (Windows PowerShell)

Run from an authorized isolated Task 3.7 checkout. Capture each command's actual
exit code; stop on failure rather than continuing or treating a later pass as
proof an earlier command succeeded. Keep outputs outside the source tree.

```powershell
$sourceRoot = (Get-Location).Path
$evidenceRoot = Join-Path $env:TEMP ('agentos-task37-verify-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $evidenceRoot | Out-Null
$env:UV_CACHE_DIR = 'E:\Projects.uv-cache-agentos'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:COVERAGE_FILE = Join-Path $evidenceRoot '.coverage'
$env:RUFF_CACHE_DIR = Join-Path $evidenceRoot 'ruff-cache'

uv sync --locked --extra dev --python 3.13
uv run --locked --no-sync python --version
uv run --locked --no-sync pytest tests/e2e/test_sprint3_recovery.py tests/integration/test_agriflow_workflow.py tests/integration/test_agriflow_cli.py -q --no-cov -o "cache_dir=$evidenceRoot/pytest-cache" --basetemp "$evidenceRoot/pytest-focused"
uv run --locked --no-sync pytest -q -o "cache_dir=$evidenceRoot/pytest-cache" --basetemp "$evidenceRoot/pytest-full"
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format --check .
uv run --locked --no-sync mypy src --cache-dir "$evidenceRoot/mypy-src"
uv run --locked --no-sync mypy --cache-dir "$evidenceRoot/mypy-configured"
uv run --locked --no-sync mypy examples/agriflow_dry_spell.py --cache-dir "$evidenceRoot/mypy-example"
uv run --locked --no-sync mypy tests/e2e/test_sprint3_recovery.py tests/packaging/verify_installed_workflow.py --cache-dir "$evidenceRoot/mypy-validation"
uv run --locked --no-sync mkdocs build --strict --site-dir "$evidenceRoot/site"
uv build --offline --out-dir "$evidenceRoot/dist"
git diff --check
```

The repository branch-coverage configuration and minimum 80% gate must remain
unchanged. No skipped/xfail cases, weakened assertions, broad ignores, dependency
upgrade or build/CI configuration change belongs to this task.

Existing GitHub CI runs tests, Ruff, source MyPy and package builds. It does not
separately run configured application/example MyPy, strict docs, an explicitly
offline build or this fresh installed-wheel acceptance. Report those local
checks separately. Do not claim local Windows checks are GitHub Linux evidence.

## Fresh installed-wheel acceptance

```powershell
uv export --locked --offline --no-dev --no-emit-project --format requirements.txt --output-file "$evidenceRoot/runtime-requirements.txt"
uv venv --python 3.13 "$evidenceRoot/wheel-env"
$wheelPython = Join-Path $evidenceRoot 'wheel-env/Scripts/python.exe'
uv pip install --offline --require-hashes --python $wheelPython --requirements "$evidenceRoot/runtime-requirements.txt"
uv pip install --offline --no-deps --python $wheelPython "$evidenceRoot/dist/agentos_agriflow-0.2.0-py3-none-any.whl"
uv pip check --python $wheelPython
uv run --no-project --no-sync --offline --python $wheelPython python -I -X utf8 "$sourceRoot/tests/packaging/verify_installed_workflow.py" --source-root $sourceRoot --artifacts "$evidenceRoot/dist" --report "$evidenceRoot/acceptance-report.json"
```

A missing offline cache is an environment gap, not permission to weaken hashes
or change dependencies. Report it; any recovery must use the unchanged exported
lock pins/hashes and narrowly scoped network permission.

The verifier requires a fresh Python 3.13 virtual environment. It asserts imports
are under its site-packages and compares installed bytes to the new wheel, every
wheel Python module to source, and all sdist source files to the final candidate.
It checks exact deterministic module output with -I -X utf8, provider failure,
cause identity, retained outcomes, explicit same-composition recovery, managed
shutdown and installed CLI root/health/help/invalid-command behavior.
Subprocesses use no shell; CLI children are timed, supervised and settled.
All data is fictional and no agricultural/model/cloud API is called.

The report records SHA-256/size for one wheel and one sdist, backend information,
imports, installed versions, smoke outcomes and CLI exits. Existing packaging
excludes AGENTS.md and handoff documents; the verifier explicitly checks that
policy. README/API/architecture and both validation files are checked in the
sdist. Rebuild and recheck final archives after edits to any packaged source,
test or documentation; old artifacts are not final-candidate evidence.

## Supported limitations

- Sequential in-process execution, one active run per executor/managed Runtime,
  with a single-event-loop coordinator; no thread-safety or component serialization.
- Graph topology, execution results and lifecycle dependencies have separate owners.
  Direct/shared-manager and standalone execution bypass the same-Runtime shutdown guard.
- Payload/nested metadata immutability is shallow. Full cause chains, raw values
  and explicitly displayed labels remain caller-sensitive data.
- Cancellation is cooperative. Cleanup is unshielded and repeated cancellation
  or process controls can interrupt it. Ordinary cleanup failures are handled by
  the demo's primary-error policy; this is not a universal Runtime guarantee.
- Returned CANCELLED is a normal non-success result; actual task cancellation
  propagates. No implicit retries, timeout scheduler, rollback of workflow work,
  durable state, parallel/distributed scheduler or automatic service injection.
- AgriFlow readings/locations are fictional and uncalibrated. No classification,
  forecast, live observation, farming advice or production agricultural API.
- Release preparation, signing, tags, publishing and production deployment remain
  outside Task 3.7. Version 0.1.0 alone does not identify an unreleased candidate.

## Learning notes

WHY: mechanism-level tests do not prove the real application's next run recovers.
WHAT: six cases cross provider/tool/executor/Runtime/agent boundaries.
HOW: explicitly reuse the started composition, inspect snapshots and then shut down.
IMPLEMENT: test instrumentation stays in the two validation files; no production edits.
TEST: run the locked gates and isolated verifier above with exact source provenance.
EXPLAIN THE CODE: the agent failure keeps both wrappers and its nested cause chain;
second-provider cancellation preserves the completed rainfall prefix.
EXERCISE (optional): predict which results remain after soil timeout and after actual
cancellation, then explain why an explicit second call is not an automatic retry.
INTERVIEW QUESTIONS: why can old snapshots remain valid after recovery? Why must an
installed smoke reject editable imports? Which same-Runtime guarantees do direct
manager calls bypass?

## Historical reconstructed-baseline evidence

The following original report is preserved for provenance; its partially verified
status and six-test count describe the original handoff container, not Sprint 3.

# Baseline verification evidence

Environment: handoff container, Python 3.13.5.

- `python -m pytest -q`: FAIL at collection (`ModuleNotFoundError: agentos`) because the package was not installed in this environment.
- `PYTHONPATH=src python -m pytest -q`: PASS, 6 tests.
- `python -m ruff check .`: NOT RUN (Ruff not installed).
- `python -m mypy src`: NOT RUN (mypy not installed).
- `python -m build --no-isolation`: NOT RUN (build not installed).

**Baseline is partially verified only.** Codex must install development dependencies, run all checks and reconcile against the original repository before approving any task.
