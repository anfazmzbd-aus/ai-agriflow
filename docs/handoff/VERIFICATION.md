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
