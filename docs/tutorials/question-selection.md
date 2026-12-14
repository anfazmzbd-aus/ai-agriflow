# Ask AgriFlow offline

Sprint 7 selects existing application catalog workflows from a small documented
set of English questions. It is a deterministic planner, not a language model
or general natural-language system. Unknown paraphrases decline without running
a domain workflow. No forecast, live source, new station or date range is added.

## Try the dashboard

Prepare the unchanged locked dependencies once (setup may need network):

```powershell
uv sync --locked --extra dev --python 3.13
cd agriflow-nextjs
npm ci
npm run build
npm run start -- --hostname 127.0.0.1 --port 3043
```

Open `/dashboard`, enter a question under **Ask AgriFlow**, then activate
**Submit question**. Load/typing does not submit. The question and submit control
are disabled during the single pending request. Editing or submitting clears
old results. Failures offer an explicit retry. Direct historical and fictional
controls remain available; all three endpoints share one Python child per Node
process, not a distributed concurrency limit.

## Exact questions and expected decisions

| Question | Expected outcome |
| --- | --- |
| How much precipitation did Colombo receive from January 1 to January 7, 2020? | Execute agriflow.historical_rainfall |
| Show Colombo rainfall for 2020-01-01 through 2020-01-07. | Execute agriflow.historical_rainfall |
| What was the total rain in Colombo during January 1–7, 2020? | Execute agriflow.historical_rainfall |
| Run the default fictional briefing. | Execute agriflow.dry_spell |
| Show the alternate fictional briefing. | Execute agriflow.dry_spell.alternate |
| How much rain did Colombo get? | Clarify the period; name 2020-01-01 through 2020-01-07 |
| Will it rain in Colombo tomorrow? | Unsupported: no forecasts |
| Show Kandy rainfall for 2020-01-01 through 2020-01-07. | Unsupported: other station |
| Show Colombo rainfall for 2020-01-08 through 2020-01-14. | Unsupported: other dates |
| (empty or whitespace) | Clarify: ask for a question |
| Show Colombo rainfall for January 1–7, 2020 and run the default fictional briefing. | Clarify: ask for one separate request |
| Give me irrigation advice. | Unsupported: outside this catalog |

Case, repeated whitespace, terminal punctuation and equivalent dashes normalize.
For fictional requests, both **Run** and **Show** work with **default** or
**alternate**. Additional words are not ignored to force a match. This limited
coverage avoids silently executing the wrong workflow. The frozen machine
matrix is `tests/fixtures/workflow_questions.json`.

The historical result is the unchanged [Colombo sample](colombo-history.md):
seven NOAA record dates, integer tenths 0, 0, 1123, 0, 18, 0, 0; total 1141
tenths = **114.1 mm**, coverage **7/7**. Shared presentation retains all seven
dated rows, citation, NODD CC0 basis and older CDO discrepancy, GSOD/GTS source S
caveat, absent observation time and unavailable soil moisture. A report with
incomplete observations retains null totals, distinct from execution failure.

Default fictional output retains 5.0 mm / seven days and 18.0% soil moisture;
alternate retains 12.5 mm / three days and 42.0%. Both remain labeled fictional.

## Python and transport boundaries

From the root with the prepared environment:

```powershell
'{"question":"Show Colombo rainfall for 2020-01-01 through 2020-01-07."}' | uv run --locked --no-sync python -m apps.agriflow.question_demo
'{"question":"Run the default fictional briefing."}' | uv run --locked --no-sync python -m apps.agriflow.question_demo
'{"question":"Will it rain in Colombo tomorrow?"}' | uv run --locked --no-sync python -m apps.agriflow.question_demo
```

For direct callers, `plan(question)` in `apps.agriflow.planner` is pure planning;
`await answer_question(question)` plans then calls the existing `run_selected`
exactly once only for an executable decision. The catalog IDs are stable.
No clarification or unsupported decision invokes a domain workflow. The planner
uses no network, credentials or new dependency. Historical execution still uses
real LangGraph; fictional execution retains its native runtime.

`POST /api/questions` accepts application/json (optional charset=utf-8), no
query, and exactly one string property `question`. Maximum question UTF-8 length
is 512 bytes; streaming body limit is 2048 bytes. Empty strings clarify.
Duplicate/extra keys, malformed JSON/UTF-8, non-string values, unpaired surrogates,
other control characters or overflow return 400 before launch. Tab/newline/CR
are permitted and normalize to whitespace. No Content-Length trust is required.

The application-owned command is `python -m apps.agriflow.question_demo`; question
JSON plus LF goes to stdin as data, never argv or shell code. Shared admission
returns 409; timeout 504; integrity/execution/invalid-output failure 502. A valid
decision uses HTTP 200 and schema_version 1 with `decision` containing outcome,
workflow_id and reason, plus `result`. Clarify/unsupported have null ID/result;
execute carries the original catalog result. Output is strict UTF-8 plus LF,
at most 16,384 bytes; timeout remains 15 seconds. Process control exceptions
propagate in Python. No automatic domain retries occur.

## Reproducible checks and limitations

Full matrix execution-count tests are in `tests/integration/test_workflow_planner.py`.
Real 390 px browser cases cover every matrix row, one request per submission,
seven historical dates, all direct controls and failure/recovery. The first
real question demonstration is recorded before this guide's completion.
Fresh installed-wheel acceptance runs every matrix question with isolated
imports and compares selected results with the existing direct outputs.
Fresh extracted-sdist acceptance uses its own locked Python/npm environments.

No general date parser, fuzzy search, LLM, multi-workflow plan, forecast, new
source, live retrieval, farming recommendation or distributed job queue is
provided. Unknown wording must be revised to a documented question. Data and
dependency expansion require separate owner agreement. Published v0.3.0 is intact.
