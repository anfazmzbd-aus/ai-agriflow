# Sprint 7 — question to workflow selection

## Owner authorization and boundary

Owner authorized 7.1–7.5 in order, implementation, verification, focused task
commits, push feat/sprint-7-workflow-selection and one PR ready for review after
final-head verify/browser CI. This sprint-specific exception overrides per-task
approval stops. Stop before merge. No data-scope, dependency, release or tag
changes. Preserve primary checkout, all prior worktrees and stashes.
Remote main verified at 24130c2dd9b88ef1820fde36122516bed8e8f745 before worktree
creation. Worktree: E:/Projects/ai-agriflow-sprint-7. Version remains 0.3.0.

## Frozen acceptance matrix (before planner implementation)

Exact examples and expected IDs are also in tests/fixtures/workflow_questions.json.
Matching is deterministic, offline and conservative; no language model or general
natural-language understanding is claimed. Case, repeated whitespace, terminal
punctuation and equivalent dash characters may normalize. Additional content
must never turn an unsupported request into an executable decision.

| Question | Outcome | Workflow / reason |
| --- | --- | --- |
| How much precipitation did Colombo receive from January 1 to January 7, 2020? | execute | agriflow.historical_rainfall |
| Show Colombo rainfall for 2020-01-01 through 2020-01-07. | execute | agriflow.historical_rainfall |
| What was the total rain in Colombo during January 1–7, 2020? | execute | agriflow.historical_rainfall |
| Run the default fictional briefing. | execute | agriflow.dry_spell |
| Show the alternate fictional briefing. | execute | agriflow.dry_spell.alternate |
| How much rain did Colombo get? | clarify | Ask for period; identify Colombo 2020-01-01–07 window |
| Will it rain in Colombo tomorrow? | unsupported | Decline outside frozen catalog/data scope |
| Show Kandy rainfall for 2020-01-01 through 2020-01-07. | unsupported | Decline outside frozen catalog/data scope |
| Show Colombo rainfall for 2020-01-08 through 2020-01-14. | unsupported | Decline outside frozen catalog/data scope |
| (empty) | clarify | Ask for a question |
| Show Colombo rainfall for January 1–7, 2020 and run the default fictional briefing. | clarify | Ask for one request at a time |
| Give me irrigation advice. | unsupported | Decline outside frozen catalog/data scope |


Only execute decisions carry a catalog workflow ID and may invoke exactly one
domain workflow. Clarify/unsupported decisions carry null workflow_id and null
result and invoke zero domain workflows. Reasons are short and user-readable.
Preserve historical 114.1 mm / 7 dates, original source attribution/caveats and
both synthetic contracts. Reuse the existing application catalog and run_selected.

## Request and invocation contract

POST /api/questions accepts only application/json with exactly one property:
{"question":"..."}. No query parameters. Empty/whitespace strings are valid
planner input that clarify. Question UTF-8 length is bounded at 512 bytes;
the complete request body at 2048 bytes. Reject malformed JSON, duplicate keys,
extra/missing keys, non-string values, controls other than tab/newline/CR,
invalid UTF-8, bad media types and overflow with 400 before launch. Streaming
body limits apply without trusting Content-Length. No query, command, source,
workflow ID or path supplied by the caller can become process arguments.

Fixed child arguments: -m apps.agriflow.question_demo. Pass exactly one bounded
JSON object plus LF to stdin as data; close stdin. Reuse process-wide admission,
15-second timeout, 16,384-byte output limit, strict UTF-8 and safe error mapping.
Existing direct endpoints and their arguments/body contracts remain unchanged.
Planner envelope: schema_version 1; decision {outcome,workflow_id,reason}; result
is null or the unchanged catalog result (historical envelope or fictional
briefing object). Malformed/integrity/execution failures produce a safe error,
distinct from a valid clarify/unsupported decision or incomplete report.

## Ordered tasks and checks

1. 7.1: Freeze examples, decisions and boundaries; docs and baseline gates.
2. 7.2: Independently testable Python planner/dispatch/bridge; full matrix,
   exactly-once/zero execution, boundaries and existing workflow regressions.
3. 7.3: Accessible question control and bounded endpoint; question passed as
   data, shared admission, stale clearing, shared historical presentation.
4. 7.4: Full matrix evaluation and early real browser demonstration before
   final documentation; historical, fictional and unsupported at 390 px.
5. 7.5: Full gates, fresh wheel/sdist acceptance, exact owner questions,
   package/CI evidence and benchmark. Stop at owner review.

Risks: accidental substring execution, unsupported data implied by an answer,
question injection into argv, unbounded input, duplicate execution, stale UI,
source/caveat loss and package omission. No network/paid APIs in execution/tests.
Benchmark starts at first edit in external events.jsonl; first successful real
question result and review-ready (artifacts + final CI + PR readiness) are
separate milestones. Record nonzero checks, repairs and owner decisions honestly.
Raw evidence stays outside Git at C:/Users/USER/AppData/Local/Temp/agriflow-sprint7-pilot.


## Local acceptance and evidence

Windows Python 3.13.14, Node 24.11.1, npm 11.21.3, uv 0.9.16. Locked pins
unchanged, including LangGraph 1.2.19. Published v0.3.0 remains intact.

| Gate | Actual result |
| --- | --- |
| Focused planner/bridge | 44 passed in Task 7.4 |
| Final full Python | 721 passed; 97.97% coverage; unchanged 80% gate |
| Ruff lint / format --check | Exit 0 |
| Source/configured/example/validation MyPy | All exit 0 |
| Strict external MkDocs | Exit 0 |
| Locked npm setup, typecheck and production build | Exit 0 |
| Final Node runner/request suite | 80 passed |
| Final browser suite, retries disabled | 33 passed |
| Fresh isolated wheel | 47 installed versions match lock; all 12 questions and original direct outputs passed |
| Fresh extracted sdist dashboard | Own offline Python/npm setup; 80 Node / 33 browser passed |
| Offline packages, archive hygiene and source correspondence | Exit 0 |

Exact commands, working directories, start/end times, exit codes and logs are
external in C:/Users/USER/AppData/Local/Temp/agriflow-sprint7-pilot/events.jsonl.
Python used `uv run --locked --no-sync pytest -q` with external cache/basetemp,
Ruff check/format --check, source/configured MyPy, example and both validation
files. Docs used strict MkDocs with external site output. Packages used
`uv build --offline`. Frontend used locked `npm ci`, Node --test, typecheck,
production build and Playwright with retries disabled and external output.
Fresh wheel installation was offline/hash-locked and ran the installed verifier
under Python -I -X utf8 outside the checkout. Fresh sdist used its own .venv and
node_modules. The package verifier exercises all 12 frozen questions from stdin
and compares historical/native results with original direct execution.

Local acceptance artifact SHA-256 (not published release assets):
- agentos_agriflow-0.3.0-py3-none-any.whl: 1eaf940e9c726b8adc81abbd6fa643062b3a219985de184e59ac26a1521dd18a
- agentos_agriflow-0.3.0.tar.gz: b7c8d545bad863e5eba5a8b729128d200e35639a4baa50b4faf05d337935d9fa

Reports: 7.5/wheel-report.json, 7.5/browser/report.json and
7.5/sdist2-browser/report.json under the evidence root. The first extraction's
7.5/sdist-browser failure trace remains preserved. The NODD source and fixture
hashes are unchanged; independent-source-recheck.json rechecks the retained copy.
No bulk source, sample changes, dependency changes or core framework edits.

## Benchmark and rework

First edit: 2026-12-14T12:01:13+05:30. Early first real browser question result:
2026-12-14T06:57:46.825Z; elapsed 1593.825 seconds (**26m 34s** rounded).
Screenshot and timestamp attachment: 7.4/early-browser. All seven dates, exact
114.1 mm, 7/7 coverage and one request were checked before the final operator
guide was written. The first Python end-to-end verification was completed no
later than the successful 7.2-focused command end; that is an upper bound rather
than a claim of a precise per-test timestamp.

Review-ready means local artifact acceptance complete plus verify/browser green
on the final head and PR ready for owner review. Its exact head, UTC time and
elapsed wall time are recorded in the PR and external final report after this
handoff commit. Wall time includes interaction/sandbox waits and rework; no
unmeasured time is subtracted. No additional owner scope/data/dependency decision
was requested. The initial Sprint 7 authorization is the scope authority.

Nonzero verification command attempts (all repaired/rerun before acceptance):
- 7.2-lint-edit: exit 1.
- 7.2-fixed-lint: exit 1.
- 7.3-existing-node: exit 1.
- 7.3-node: exit 1.
- 7.4-bridge-lint: exit 1.
- 7.5-sdist-browser: exit 1.


The first fresh-sdist browser run had one 504 on its initial default fictional
request under the unchanged 15-second timeout; the other 32 cases passed. A
subsequent direct startup diagnostic in that already exercised environment
passed (timing in events.jsonl); it does not measure the failed request or
establish its cause. The identical artifact was extracted again into a distinct
fresh directory with its own offline Python/npm setup, no priming request,
unchanged timeouts and retries disabled. The full second extraction passed.
This observed Windows startup timeout remains a reported limitation; no
production behavior, assertion or timeout was changed to obtain acceptance.

Initial Python lint findings concerned literal formatting/test style; Node found
an over-escaped Unicode validator and a JSON parser rejecting valid input; the
bridge test import order was fixed. No assertions, coverage gates or rules were
weakened. One external edit-script Unicode escaping failure occurred before it
could execute. Repairs are within focused task commits; zero corrective commits
after task completion. If a later exact-head CI repair is needed it must be
recorded separately, never hidden as this already verified candidate.

## Focused commit map

```text
a9a1a13 task(7.1): freeze offline question selection acceptance matrix
d4e7348 task(7.2): plan offline questions and dispatch only supported catalog decisions
a4852fd task(7.3): submit bounded questions and share historical result presentation
8e818ae task(7.4): evaluate real question matrix and mobile recovery journey
```

7.5 is this task(7.5) handoff commit; exact SHA/PR/CI/readiness are external and
in the PR to avoid a self-referential commit. Stop before merge/release/tags.
