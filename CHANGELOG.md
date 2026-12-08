# Changelog

Notable changes to AgentOS AgriFlow are recorded here. This changelog also serves as
the release notes for each tagged version.

## Unreleased — Sprint 5 pilot

- Two fixed fictional scenarios through the same injected-provider workflow.
- Strict optional HTTP scenario selection and application-owned Python arguments.
- Accessible selector, exact real-Python browser tests and isolated installed-wheel
  checks for both scenarios. Default bridge output remains unchanged.
- Published v0.3.0 checkpoint reconciled separately from PR #24 maintenance.

## [0.3.0] — Sprint 4 Alpha

Published as a [GitHub pre-release](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.3.0)
on 2026-12-07, release ID 472332237; tag target
227284b17bd6941eb9740edf890e8f8e7bc5ddbf. Later PR #24 maintenance is not in the tag.
The candidate verification records below retain their original provenance.

### Added

- A fixed-input Python JSON execution bridge: `python -m apps.agriflow.browser_demo`
  ([PR #18](https://github.com/anfazmzbd-aus/ai-agriflow/pull/18)).
- Local `POST /api/demo/dry-spell`: accepts an empty body and no query, validates
  the six-field UTF-8 bridge response, bounds output and reports busy, failure
  and timeout outcomes ([PR #19](https://github.com/anfazmzbd-aus/ai-agriflow/pull/19)).
- A one-click dashboard briefing with accessible progress, safe failure feedback,
  exact response text and explicit retry ([PR #20](https://github.com/anfazmzbd-aus/ai-agriflow/pull/20)).
- Chromium browser coverage and an independent Linux CI job, including one real
  Python workflow at 390 px and 12 controlled-response cases
  ([PR #21](https://github.com/anfazmzbd-aus/ai-agriflow/pull/21)).
- A Windows operator guide and reproducible verification instructions
  ([PR #22](https://github.com/anfazmzbd-aus/ai-agriflow/pull/22)).

### Obtaining and running the deliverables

The wheel supplies the Python framework, application and JSON bridge; it does
not install the Next.js dashboard. The source distribution includes the
`agriflow-nextjs` source, committed npm lockfile, operator README and browser
tests. Extract it and follow `agriflow-nextjs/README.md` from the extracted
repository root using Python 3.13, uv, and Node 24 with npm. Build the dashboard
locally; Playwright owns its test server on port 3144, while the manual guide
uses loopback port 3043. No external agricultural API or secret is needed.

### Verification provenance

[Sprint 4 baseline CI 47780756031](https://github.com/anfazmzbd-aus/ai-agriflow/actions/runs/47780756031)
on `62118195f6eb454ea7e664e9c46035b201164c93` passed 634 Python tests with
98.28% coverage, 18 Node tests and 13 Playwright tests. These are merged-baseline
results; fresh candidate and eventual tagged-artifact results are separate.

### Known limitations

All rainfall and soil-moisture readings are fictional synthetic data. The demo
is not a forecast or farming recommendation. One active briefing is admitted
per Node process; this is sequential in-process execution, not a distributed
scheduler or production public service. Authentication, durable execution,
real data providers and automatic retries are outside this release. The earlier
Task 4.3 duplicate-request trace remains unexplained historical evidence.
GitHub publication does not imply PyPI publication.

## [0.2.0] — Sprint 3 Alpha

Published as a [GitHub pre-release](https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.2.0) on
2026-12-03; not production-ready. Earlier candidate evidence below retains
its original provenance.

### Added

- Immutable validated DAG topology and deterministic ordering.
- Typed node contexts, handlers and independent per-run result ownership.
- Sequential asynchronous execution with fail-fast behavior, retained results,
  exception chaining and cancellation propagation.
- Runtime-managed workflow admission and shutdown protection.
- Typed Agent and Tool adapter factories, preserving existing component APIs.
- Fictional Sri Lankan dry-spell briefing with injected rainfall and soil-moisture providers.
- Recovery tests and isolated installed-package verification.

Existing linear workflows remain supported.

### Verification

Sprint 3 baseline 117c47eabeb9bd005ba3524906342654587d4c88 passed 625 tests
with 98.38% coverage on Python 3.13.18 in post-merge CI 46685343554.
Final candidate and tagged-artifact verification must be recorded separately.

### Known limitations

Sequential in-process execution; one active run per executor/managed Runtime;
shallow payload immutability; cooperative cancellation and caller-owned cleanup.
No automatic retry, timeout scheduler, durable execution or distributed orchestration.
The demonstration is fictional and provides no forecast or farming advice.
GitHub pre-release publication does not imply PyPI publication.

## [0.1.0] — Alpha

Initial Sprint 2 framework release. This is an early, in-process framework and
reference application release, not a production agriculture platform.

### Included

- Typed execution status and `ExecutionResult[T]` contracts, plus the AgentOS
  exception hierarchy.
- Named `BaseComponent` identity and asynchronous lifecycle contracts.
- Generic lifecycle-aware `BaseAgent` execution.
- An in-process asynchronous `EventBus` and name-based `Registry`.
- A typed `ServiceContainer` with instance, singleton-factory, and transient
  registrations.
- `ComponentManager` dependency ordering, startup, rollback, shutdown, and cleanup
  retry behavior.
- Runtime composition and managed component lifecycle operations.
- Runtime integration coverage, runnable examples, and the `agriflow health` CLI.

### Verification

Release verification must be run against the final tagged candidate. Historical
Sprint 2 verification results are recorded in `docs/handoff/STATUS.md` and do not
replace release-candidate verification.

### Known limitations

- ServiceContainer does not initialize, stop, or dispose registered services.
- Direct ComponentManager lifecycle calls bypass Runtime serialization and telemetry.
- Runtime does not drain admitted BaseAgent executions; its public service and
  manager references can be reassigned, breaking core service-binding identity.
- Cancellation can interrupt cleanup, and stopping a `LifecycleComponent` from
  `NEW` skips its stop hook.
- Event delivery is in-process and fail-fast; concurrent publications may interleave.
- Durable workflows, distributed orchestration, and production agricultural
  integrations are not included.

[0.1.0]: https://github.com/anfazmzbd-aus/ai-agriflow/releases/tag/v0.1.0
