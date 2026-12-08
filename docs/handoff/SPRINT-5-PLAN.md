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
