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
