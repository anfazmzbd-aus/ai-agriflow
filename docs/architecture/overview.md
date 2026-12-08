# Architecture Overview

The repository is split into two primary layers:

1. `src/agentos/` provides reusable framework capabilities.
2. `apps/agriflow/` composes framework capabilities into the AgriFlow application.

The framework separates topology, result ownership, execution, adapters and managed
lifecycle. Sprint 3 adds deterministic sequential DAG composition without coupling
AgentOS to the AgriFlow application or vendor-specific orchestration.

## Sprint 2 Components

- `base` defines common component contracts and framework exceptions.
- `base.lifecycle` provides an opt-in asynchronous lifecycle contract; identity-only
  components remain lifecycle-free.
- `manager` coordinates explicitly registered lifecycle components in dependency order.
- `events` provides a deterministic sequential in-process event bus with exact and
  global-wildcard subscriptions.
- `registry` provides name-addressable component registration.
- `container` provides explicit type-keyed service registration and synchronous
  dependency resolution; it does not own lifecycle or disposal.
- `tools` wraps asynchronous Python callables as AgentOS tools.
- `agents` defines the backward-compatible agent protocol and deterministic echo
  agent, plus a generic lifecycle-aware `BaseAgent` for typed async execution.
- `memory` provides an in-process memory store.
- `models` defines chat request/response primitives and a deterministic echo model.
- `workflows` retains the linear runner and supplies validated DAGs, contexts and a sequential executor.
- `adapters` supplies Agent/Tool node factories and the separate LangGraph boundary.

Workflow graphs describe prerequisites between graph-local node IDs. Graph validation
and ordering are synchronous and independent of the runtime and lifecycle manager.
The ready node declared earliest is selected at every topological step. Component
dependencies continue to govern lifecycle startup and shutdown independently.
- `telemetry` records structured runtime events.
- `runtime` composes settings, events, registry, telemetry, typed services, and the
  component lifecycle manager.

## Component lifecycle boundary

`Component` and `BaseComponent` define identity only. Components that acquire
resources can opt into `LifecycleComponent`, whose per-instance lock serializes
initialize/start/stop transitions and whose hooks report failure by raising. It does
not perform discovery or cross-component coordination. `ComponentManager` provides
explicit dependency ordering and lifecycle coordination around this contract. Runtime
composes a manager with services, events, registry, settings, and telemetry, but does
not discover components or inject application services automatically. Applications
register lifecycle components and service instances explicitly and resolve/inject
application dependencies themselves.

`BaseAgent` opts into `LifecycleComponent`, requires `STARTED` as an execution
admission check, and returns the raw typed result. It does not coordinate in-flight
execution with shutdown: a concurrent stop may finish while a run is awaiting. Agent
implementations and future adapters own provider-specific behavior; the base class
does not depend on Runtime, EventBus, ServiceContainer, or LangGraph.

`ComponentManager` accepts explicit `LifecycleComponent` instances and named lifecycle
dependencies. It validates the full dependency graph and all initial component states
before invoking hooks, initializes every component in stable topological order, then
starts them in the same order. Shutdown and rollback run in reverse topological order.
An asyncio lock serializes manager lifecycle calls; recursive calls from a component
hook raise `AgentOSRuntimeError`. Registration closes after graph/state preflight and
before lifecycle hooks begin; attempts to register during an active operation fail.
The manager aggregates ordinary rollback and cleanup errors, propagates cancellation
and process-control exceptions without wrapping, and retries cleanup on a later
`stop()` call while failed. It does not construct components, integrate with Runtime,
EventBus, or ServiceContainer, or drain in-flight BaseAgent executions. Cancellation
or repeated interruption can prevent best-effort cleanup from finishing; another
`stop()` call is required to retry remaining component cleanup. Since the existing
`LifecycleComponent.stop()` skips its hook from `NEW`, a process-control exception
during initialization cannot invoke cleanup for that still-new component through
the public lifecycle API.

`EventBus` snapshots matching registrations at publication start and runs exact
handlers before wildcard handlers, sequentially. A handler failure or cancellation
stops that publication; concurrent publications may interleave. The bus is
in-memory only and does not serialize events or provide persistence, retries, or
distributed delivery.

`Runtime` preserves its legacy synchronous `start()` operation for logging and the
historical `runtime.started` telemetry event. Managed orchestration uses the separate
`initialize_async()`, `start_async()`, and `stop_async()` methods. Runtime delegates
state, ordering, rollback, and cleanup to `ComponentManager`; it does not create a
second lifecycle state machine. Managed lifecycle telemetry is best-effort and emitted
after transitions. EventBus is not used for lifecycle notifications. Runtime serializes
its managed entry points and rejects recursive calls. It does not drain active agent
executions. Its public `services` and `component_manager` fields must not be replaced
after construction because Runtime's other fields and type bindings retain their
original object identities.

`ServiceContainer` is separate from the name-based `Registry`. It resolves explicit
class, abstract-class, and Protocol keys through instances or synchronous factories.
Singleton creation is lazy and serialized by a per-container reentrant lock;
transient factories run for each resolution. The container detects recursive
dependency cycles but does not scan constructors, manage lifecycle, dispose services,
or integrate with Runtime yet.

## DAG execution contracts (Task 3.2)

`WorkflowRunState[InputT]` owns an independent in-process result store for a
validated graph. It exposes read-only result snapshots and creates immutable
`WorkflowNodeContext[InputT]` views of direct prerequisites.
`WorkflowNodeHandler[InputT, OutputT]` is an asynchronous callable returning the
existing `ExecutionResult[OutputT]`.

The existing linear `WorkflowContext` carries replacement state between steps.
Extending it would mix state replacement with graph-scoped result ownership, so
the DAG view is distinct and does not inherit from or alter that contract. Giving
handlers the mutable run owner was rejected because it would permit accidental
overwrites and expose unrelated results.

Graph topology remains Task 3.1. Contexts and retention are Task 3.2. Handler
binding, scheduling, invocation, and status-based failure policy belong to Task
3.3; lifecycle admission belongs to Task 3.4. No runtime, manager, agent/tool, or
vendor adapter dependency enters these contracts.

The owner assumes one coordinator. Structural snapshots do not freeze arbitrary
payload objects. Inputs and nested values are borrowed immutable-by-convention
references, and homogeneous run input typing does not establish heterogeneous
dependency output types. The implementation preserves original outcome identity
while erasing its output type only at the private storage boundary.

## Sequential DAG execution (Task 3.3)

`WorkflowNodeBinding[InputT]` keeps topology separate from executable handlers.
Its generic constructor accepts each concrete output type, then privately erases
it for heterogeneous storage. An ordered binding sequence allows duplicate
declarations to be rejected rather than silently overwritten by dictionary input.

`SequentialWorkflowExecutor[InputT]` snapshots bindings, consumes the existing
stable graph order, and creates one independent run store per admitted invocation.
It awaits each handler directly and stops globally at the first non-success.
Read-only progress/final snapshots preserve completed results when errors or
actual cancellation propagate. One active run per executor is enforced without
queueing callers; separate instances may run concurrently.

A stateless function was rejected because cancellation would otherwise lose
access to retained outcomes. A separate run-handle/report hierarchy was deferred
to keep the public interface small. Existing ExecutionResult aggregates as
SUCCESS when all nodes succeed and PARTIAL when a returned non-success leaves
outcomes available. Original node outcomes are retained inside the result map.
Raised errors remain a distinct exception channel with safe chained summaries.

Task 3.1 owns graph validation, Task 3.2 owns context and result storage, and
Task 3.3 owns invocation and fail-fast policy. Task 3.4 retains Runtime integration;
Task 3.5 retains Agent/Tool adapters. ComponentManager lifecycle ordering, cleanup,
and Runtime admission are unchanged. No executor lifecycle ownership is implied.

## Runtime workflow admission (Task 3.4)

Runtime now offers a narrow lifecycle boundary around a supplied
SequentialWorkflowExecutor. It atomically checks STARTED, lifecycle lock idleness
and its one private active-workflow flag before directly awaiting the executor.
The flag is excluded from construction, representation and equality. It is
cleared in finally; executor contracts and outcome ownership remain unchanged.

Two orderings share this boundary. If workflow admission wins, stop_async acquires
the lifecycle lock but rejects before teardown or telemetry. If shutdown wins,
the held lock rejects workflow admission, even before ComponentManager changes
its aggregate STARTED state. The lifecycle lock is never held across workflow
execution; callers settle work and retry rejected shutdown rather than relying
on hidden draining or cancellation.

This is a single-event-loop, same-Runtime guarantee. Direct manager operations,
manager sharing between Runtimes, and standalone executor/agent execution bypass
it. Independent Runtimes with separate managers/executors remain concurrent.
There is no workflow registration, registry/service lookup, queue, background
task, new status hierarchy, or automatic retry/timeout. Agent/Tool adapters are
implemented separately; parallel/durable scheduling remains outside Sprint 3.

## Agent/Tool adapters (Task 3.5)

Two factories bridge caller-owned operations to the existing node contract:

`WorkflowNodeContext -> input_mapper -> bound operation -> optional result_mapper -> ExecutionResult`.

The wrappers do not receive a Runtime, registry, component manager, node ID or
global result store. Explicit dependency mapping keeps topology, invocation and
service/lifecycle ownership separate. Existing WorkflowNodeBinding accepts their
typed handlers and retains the existing private heterogeneous erasure boundary;
the adapters need no casts or public Any.

Default Agent conversion wraps its generic raw output; default Tool conversion
extracts the ToolResult value and shallow-copies metadata. Explicit result mapping
controls projection or status interpretation and retains original outcome identity.
Tool mapping/envelope validation protects the boundary without adding schemas.

Stateless factories were selected over immutable wrapper classes and a unified
executable hierarchy: frozen wrappers would not freeze shared component state,
and a new hierarchy would duplicate existing contracts. Lifecycle and scheduling
remain with their current owners. The factories do not normalize exceptions a
second time; SequentialWorkflowExecutor remains the execution-policy boundary.

Task 3.4's same-Runtime shutdown guard applies when the adapters are executed
through run_workflow. It does not make shared components thread-safe, serialize
different executors, or prevent direct manager shutdown. The application-layer
AgriFlow reference workflow is described below; the adapters contain no domain logic.

## AgriFlow reference workflow (Task 3.6)

The application composes a fictional Sri Lankan dry-spell briefing without
changing AgentOS contracts. Two explicitly injected asynchronous callables
provide RainfallReading and SoilMoistureReading for one BriefingRequest.
Frozen slotted application records reject malformed labels and numeric values;
they do not implement agricultural classification or scientific calibration.

The graph declares rainfall and soil_moisture as independent roots, followed by
briefing with both as direct prerequisites. Declaration-order tie-breaking gives
rainfall -> soil_moisture -> briefing. Execution is sequential, not parallel.
Two FunctionTools use tool_node; a lifecycle-owned BaseAgent uses agent_node.
The final mapper checks SUCCESS, has_value and both concrete reading types.

build_workflow requires both providers, constructs fresh unstarted objects, and
registers only the briefing agent with Runtime. Providers have no acquired
resources or lifecycle. Explicit demo settings disable dotenv loading.
run_demo initializes/starts Runtime, awaits run_workflow, validates final text,
and stops through Runtime in finally. ComponentManager retains startup rollback.
Ordinary cleanup failure cannot replace an existing primary error/cancellation:
the primary is re-raised unchanged with a fixed cleanup note. A cleanup failure
after success is propagated. Repeated cancellation or cleanup process controls
retain existing framework limitations; cleanup is not shielded or guaranteed.

Provider exceptions are not converted by the application tools. The executor
records safe FAILED/TIMEOUT/CANCELLED outcomes and preserves causes. Global
fail-fast means a rainfall failure also prevents the independent soil root.
A soil failure retains the rainfall result and prevents briefing. No retries,
substitute readings, implicit flattening or exception-payload logging are added.
The executable prints a fixed failure message and exits nonzero for ordinary
failure; programmatic callers retain the chain. Nested exception chains remain
sensitive if callers choose to render them.

The fixture's 5.0 mm over seven days and 18.0% soil value are invented examples.
Output labels every reading fictional and makes no forecast, risk classification
or farming recommendation. Existing root/health/help CLI commands are unchanged.
The application imports AgentOS; AgentOS never imports the application.


## System validation and handoff (Task 3.7)

Existing tests already cover invalid/deep/cyclic graphs, binding preflight,
all result statuses, direct dependencies, safe diagnostics, Runtime races and
adapter contracts. Six focused recovery cases extend the real AgriFlow
composition: four provider error/timeout cases, cancellation in the second
provider with a completed prefix, and a briefing-agent execution failure.
Each explicitly reuses the same STARTED Runtime/executor, retains the old
snapshot, verifies fresh successful results, and stops managed components once.
This is test coverage, not new retry or restart machinery.

The stdlib verifier in tests/packaging/verify_installed_workflow.py runs outside
pytest in a fresh wheel environment. It checks installed imports/versions/bytes,
archive correspondence, exact demo output, injected failure/recovery and CLI
behavior. It neither imports editable source nor calls external agricultural APIs.
See handoff/VERIFICATION.md for reproducible commands and supported limits.

One active run per Runtime/executor is not general component serialization or
thread safety. Direct/shared-manager calls bypass the managed workflow guard.
Cancellation may interrupt unshielded cleanup; process controls retain ordinary
Python semantics. Inputs/nested payloads and full cause chains are caller-owned.
There is no durable storage, automatic retry/timeout, parallel/distributed
scheduler, production agricultural integration or new release authorization.


## Sprint 5 fictional scenario boundary

Scenario selection remains application-owned. `run_demo()` retains the default
providers; `run_demo(scenario="alternate")` injects fixed alternate providers and
a fictional alternate request into the same managed DAG. The briefing still
reads both typed prerequisite outcomes; there is no canned alternate response.
HTTP accepts only omitted/default/alternate selection with an empty POST body.
The runner maps that validated identifier to fixed shell-free argument arrays.
No scenario contract enters AgentOS, changes provider signatures or adds live data.
