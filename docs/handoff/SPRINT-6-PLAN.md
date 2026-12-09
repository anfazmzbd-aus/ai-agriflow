# Sprint 6 — historical Colombo rainfall

Owner authorization (2026-12-09) permits tasks 6.1–6.5 in order, focused commits,
push feat/sprint-6-colombo-rainfall and one PR. This overrides per-task approval
stops only for this sprint. Stop at owner merge approval after final verify and
browser CI. No release, tag or dependency upgrades. Published v0.3.0 is intact.
Base: aab8ea8301f2ce937f904caf35ac6478c5b2518b. Primary checkout/stashes/worktrees
are preserved. Bulk discovery evidence and benchmark logs remain external in
C:/Users/USER/AppData/Local/Temp/agriflow-sprint6-pilot and the retained discovery
directory. Benchmark begins at the first 6.1 edit; compare separately with the
completed Sprint 5 28m 45s benchmark. Owner source selection: NODD CC0, with the
unresolved older CDO discrepancy documented, no further license decision pending.

1. 6.1 Freeze verified seven-row fixture, manifest and answer; compare source and
   subset hashes with retained NODD receipts before copying.
2. 6.2 Resource loader and strict offline validation/aggregation; incomplete
   windows retain null totals, integrity/execution failures remain errors.
3. 6.3 Real compiled LangGraph with observable validation and aggregation nodes;
   stable explicit catalog selection, no planner claim, native flows unchanged.
4. 6.4 Separate historical action/endpoint, shared child admission, mobile real
   click, exact data, incomplete/recovery and existing synthetic regression.
5. 6.5 Full Python/Node/browser/docs/package gates, fresh installed wheel and
   extracted-sdist dashboard, walkthrough, benchmark and exact-head CI evidence.

Risks: source mix-up, inaccurate date/flag interpretation, silent native fallback,
concurrent children, incomplete totals presented as zero, package resource loss.
Acceptance tests must independently catch these failure modes; all execution is
offline. Exact source and frozen answer are in the packaged manifest and tutorial.


## Verified local acceptance

Windows Python 3.13.14; Node 24.11.1; npm 11.21.3; uv 0.9.16.
LangGraph 1.2.19 from the unchanged lock. Version remains 0.3.0; no release edits.

| Gate | Actual result |
| --- | --- |
| Focused historical tests | 26 passed, no coverage gate on focused subset |
| Full Python | 677 passed; 98.14%, unchanged 80% threshold |
| Ruff check / format --check | Both exit 0 |
| MyPy src / configured / example / two validation files | All exit 0 |
| Strict external MkDocs | Exit 0 |
| Locked npm ci / typecheck / production build | Exit 0 |
| Node runner/request checks | 74 passed |
| Playwright, retries disabled | 19 passed, including all three real Python paths |
| Offline wheel and sdist builds | Exit 0 |
| Fresh wheel, hash-locked offline install / pip check / isolated verifier | Exit 0; 47 versions match lock |
| Fresh extracted sdist own offline Python/npm setup | Exit 0 |
| Extracted dashboard Node/typecheck/build/browser | 74 Node and 19 browser passed |
| Diff and archive hygiene/source correspondence | Exit 0 |

Commands are recorded verbatim with working directory, timestamps, exit and
duration in external events.jsonl. The final Python command was
`uv run --locked --no-sync pytest -q` with external cache/basetemp; lint/format,
`mypy src`, configured `mypy`, example and validation-file MyPy; docs used
`mkdocs build --strict --site-dir <external>`. Packages used `uv build --offline`.
Frontend used `npm ci`, `node --test lib/python-demo-runner.test.mjs`,
`npm run typecheck`, `npm run build`, `npm run test:e2e` with external output.
The wheel verifier ran under fresh Python `-I -X utf8`; source correspondence
includes both data resources. Sdist used its own `.venv` and `node_modules`.

Artifact SHA-256 (local acceptance builds, not published release artifacts):
- agentos_agriflow-0.3.0-py3-none-any.whl: f152f6c52eecc90923e5b3a76fa18c1e390ef9c54905464ecc5b969b96ead222
- agentos_agriflow-0.3.0.tar.gz: 72d962b0fa8d2aed94a7df1df8eedb800ea5d8518372cd3effd9769dd3191982


Evidence root: C:/Users/USER/AppData/Local/Temp/agriflow-sprint6-pilot.
Fresh wheel report: 6.5/wheel-report.json; source decimal recheck:
independent-source-recheck.json; real browser screenshots/JSON: 6.5/browser and
6.5/sdist-browser. Bulk NODD source and original discovery evidence remain in
the earlier external discovery directory. Source and fixture hashes are in the
packaged manifest; independently recomputed decimal sum is 114.1 mm.

## Benchmark and rework

First edit: 2026-12-09T11:34:12+05:30. First real historical browser result:
2026-12-09T06:24:14.012Z = 11:54:14.012+05:30; elapsed **20m 02s**.
Review-ready is defined as final-head verify/browser CI green, local artifact
acceptance complete and the PR ready. Its exact time/head/CI are recorded in
the PR and external final report after this handoff commit (avoids self-reference).
Elapsed wall time includes interaction/sandbox waits and diagnostic work; no
unmeasured time is subtracted. The completed Sprint 5 **28m 45s** benchmark
remains separate and is not an equal-scope comparison.

Four nonzero verification command attempts: initial 6.3 lint (line lengths),
6.3 MyPy (two vendor boundary typings), 6.5 pre-format lint (line lengths), and
one full pytest run stopped at 84.234 seconds after test progress reached 100%.
Formatting and a typed RunnableLambda/checked context corrected findings before
the respective task commits. Later serial full gates passed. Two diagnostic
wrappers also exited 0; the earlier STATUS wording about interrupted diagnostics
was imprecise. No root cause is claimed for the apparent post-test delay.
One external commit-helper UTF-8 error was fixed; it changed no production code.
No weakened assertions, skipped tests, upgrades or corrective commits.

Owner decisions: the initial NODD CC0 choice and bounded sprint authorization;
no additional product/scope decision was requested. Merge remains the owner gate.

## Focused commits

- 6.1: 7ded2a1 — verified source, fixture, provenance and frozen answer.
- 6.2: b732e83 — resource integrity, quality validation and integer aggregation.
- 6.3: b483ac2 — real graph execution and explicit catalog selection.
- 6.4: 82f3899 — separate dashboard action/endpoint and shared admission.
- 6.5: this task(6.5) handoff commit; exact SHA is in the PR/external final report.

Final candidate requires both verify and browser CI on its exact head before
readiness. Stop before merge, tagging, publication or further sprint work.
