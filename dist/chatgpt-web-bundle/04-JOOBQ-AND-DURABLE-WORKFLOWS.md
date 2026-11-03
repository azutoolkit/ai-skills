# JoobQ Background Queues, Transactional Outbox & JoobQ Pro Durable Workflows

## Skill: `joobq`

---
name: joobq
description: >-
  Build and operate background jobs and event-sourced workflows with JoobQ and JoobQ Pro
  (JoobQ::Job, Queues, Workers, Encrypted/Secret fields, JoobQPro::Workflows::DSL,
  State/Decider engine, sagas, shielded scopes, updates, continue_as_new, search
  attributes, build IDs, schedules, archive/replay, durable batches, and unique jobs).
  Activate when creating background jobs, configuring Redis queues, or authoring workflows.
metadata:
  short-description: JoobQ background jobs and JoobQPro durable workflows
---

# JoobQ & JoobQ Pro Workflows

`JoobQ` (`lib/joobq`) is a high-throughput Redis background job engine, and `JoobQPro` (`lib/joobq_pro`) layers an event-sourced DAG/saga workflow engine, durable batches, durable unique jobs, sliding-window rate limiting, and lock-free percentile metrics/alerting on top of it.

- **JoobQ Core (`JoobQ::Job`, Queues, Workers, Encryption, Lua Scripts & Drain)**: Read [references/core-queues-and-jobs.md](./references/core-queues-and-jobs.md).
- **JoobQPro Workflows, `JoobQPro::Workflows::DSL`, Sagas, Scopes, Build IDs & Durable Primitives**: Read [references/pro-workflows-and-dsl.md](./references/pro-workflows-and-dsl.md).
- **Complete GitBook `.md` Sitemap & Live `?ask=` Querying**: Read [references/llms-sitemap.md](./references/llms-sitemap.md).

---

## 1. Five Critical JoobQ & JoobQPro Guardrails

1. **Coordinated Shutdown Order (`JoobQPro.shutdown` BEFORE `JoobQ.shutdown`)**:
   Always call `JoobQPro.shutdown(timeout)` **before** `JoobQ.shutdown` so workflow workers resign the scheduler leader lease and stop dispatching activities before `JoobQ` drains its queues and `InFlight.reclaim_unsettled!` runs.
2. **`continued_as_new` is a Closed Status**:
   `terminate`, `cancel`, and `redrive` refuse a workflow run in `continued_as_new` status (`409` naming the successor). Always resolve the active head via `client.current_run(id)` when acting on a continuation chain.
3. **Upgrade All Processes Before First `promote_build` or `repin`**:
   Processes from before worker build IDs cannot parse the `BuildPinned` history event (`build_pinned`).
4. **Redacted Archives Cannot Be Replayed**:
   `FileArchive` redacts secrets and strips state payloads by default; calling `replay` on a redacted archive raises `ArchiveRedacted` (`409 archive_redacted`).
5. **Cooperative Fiber Timeouts (`JoobQ::Timeout`)**:
   Crystal fibers cannot be preemptively killed; `with_timeout` raises `JobTimeoutError` in the caller while the timed-out fiber finishes in the background. Always use `ctx.dedupe_key` to keep external side effects idempotent.


### Reference (joobq/core-queues-and-jobs.md)

# JoobQ Core: Jobs, Queues, Encryption, Atomic Lua Scripts & Graceful Drain

## 1. Defining a Typed `JoobQ::Job` with Encryption & Secret Scrubbing

```crystal
require "joobq"

struct SendEmailJob
  include JoobQ::Job

  @queue   = "mailers"
  @retries = 3
  @expires = 1.day.total_seconds.to_i

  property recipient : String
  property subject : String

  # Encrypted at rest in Redis with AES-256-GCM (multi-key rotation via payload_keys):
  @[JoobQ::Encrypted]
  property body : JoobQ::EncryptedField(String)

  # Scrubbed automatically from error messages, backtraces, and Dead Letter Queue payloads:
  @[JoobQ::Secret]
  property smtp_token : String = ""

  def initialize(@recipient : String, @subject : String, body : String, @smtp_token : String = "")
    @body = JoobQ::EncryptedField(String).new(body)
  end

  def perform
    EmailService.deliver(to: @recipient, subject: @subject, html: @body.value)
  end
end
```

### Job Statuses & Auto-Registration
- Statuses: `Enqueued`, `Running`, `Completed`, `Retrying`, `Dead`, `Scheduled`, `Expired`.
- Every `JoobQ::Job` struct auto-registers with `QueueFactory` via `macro finalized` for dynamic instantiation and JSON Schema generation (`SendEmailJob.json_schema`).
- Alternatively, `encrypted_property body : String` provides transparent getter/setter wrapping over `EncryptedField(T)`.

---

## 2. Queues, Workers, `InFlight` & Graceful Drain

```crystal
JoobQ.configure do
  queue "mailers", 10, SendEmailJob, throttle: { limit: 100, period: 1.minute }
end
```

- **Adaptive Batch Claiming & `InFlight`**:
  Workers claim jobs from `<queue>` into `joobq:processing:<queue>`, track every claimed job in `InFlight`, and execute the middleware pipeline (`Throttle` -> `Retry` -> `Timeout`).
- **Atomic Redis Lua Scripts**:
  State transitions (`REQUEUE`, `PROMOTE_DUE`, `DeadLetterQueue::ADD/REMOVE/REDRIVE`) run as single-round-trip Lua scripts so jobs are never lost or duplicated across crashes.
- **Graceful Shutdown (`Lifecycle.stop!(timeout)`)**:
  Stops claiming new jobs, waits up to `timeout` for active jobs to finish, and calls `InFlight.reclaim_unsettled!` to atomically return any unfinished jobs from `joobq:processing:<queue>` back to `<queue>`.


### Reference (joobq/llms-sitemap.md)

# JoobQ

## JoobQ & JoobQ Pro

- [Introduction](https://docs.joobq.io/readme.md): Background jobs and durable workflows for Crystal applications.
- [Compatibility and feature availability](https://docs.joobq.io/readme/compatibility.md): Choose a reproducible Core or Pro dependency graph before copying examples.
- [Adding Pro](https://docs.joobq.io/readme/adding-pro.md): Install once, configure the features you need, and retain a clear upgrade boundary.
- [Quick Start](https://docs.joobq.io/quick-start.md): Run a typed order-processing job with Crystal and Redis.
- [Use JoobQ in an Azu application](https://docs.joobq.io/quick-start/azu-application.md): Generate jobs and inspect the same application configuration from the CLI.
- [Your first Pro workflow](https://docs.joobq.io/quick-start/first-workflow.md): Run one order-processing activity through the Pro workflow engine.
- [Guides](https://docs.joobq.io/guides.md): Practical walkthroughs for building, testing, and recovering background work.
- [Jobs](https://docs.joobq.io/guides/jobs.md): Write a typed job, admit work, and keep retries safe.
- [Queues](https://docs.joobq.io/guides/queues.md): Connect a concrete job type to the right queue and execution capacity.
- [Scheduling](https://docs.joobq.io/guides/scheduling.md): Choose delayed admission, a local recurring callback, or a durable Pro schedule.
- [Configuration](https://docs.joobq.io/guides/configuration.md): Give producers, workers, and inspection tools one predictable boot configuration.
- [Workers](https://docs.joobq.io/guides/workers.md): Start the correct runtime, check progress, and stop it deliberately.
- [Clients and producers](https://docs.joobq.io/guides/clients.md): Admit jobs and interact with workflow runs without starting another worker.
- [Workflows](https://docs.joobq.io/guides/workflows.md): Build a typed workflow, start a run, and follow its result through the existing engine.
- [Wait for approval](https://docs.joobq.io/guides/wait-for-approval.md): Pause a workflow for an external decision without holding an activity open.
- [Handle failures](https://docs.joobq.io/guides/handle-failures.md): Choose retries, compensation, and replay based on what actually happened.
- [Test workflows](https://docs.joobq.io/guides/test-workflows.md): Test business behavior, graph structure, and real worker execution separately.
- [Design Patterns](https://docs.joobq.io/design-patterns.md): Choose a small, repeatable structure for the work your application needs.
- [Thin jobs](https://docs.joobq.io/design-patterns/thin-jobs.md): Keep a job small so its business operation is easy to test and reuse.
- [Fan-out and join](https://docs.joobq.io/design-patterns/fan-out-and-join.md): Run independent workflow branches together and join them before continuing.
- [Sagas and compensation](https://docs.joobq.io/design-patterns/sagas.md): Recover from a later failure with explicit compensating operations.
- [Transactional outbox](https://docs.joobq.io/design-patterns/transactional-outbox.md): Bridge a database transaction and Redis admission without hiding the crash window.
- [Production Deployment](https://docs.joobq.io/production-deployment.md): Build a deployment around workers, Redis durability, and measurable recovery goals.
- [Deploy workers](https://docs.joobq.io/production-deployment/deploy-workers.md): Run a separate worker service with explicit startup and shutdown ownership.
- [Redis and recovery](https://docs.joobq.io/production-deployment/redis-and-recovery.md): Protect queue history and prove that a backup can restore useful work.
- [Operate and upgrade](https://docs.joobq.io/production-deployment/operate-and-upgrade.md): Monitor completed work and deploy changes without abandoning old runs.
- [JoobQ Cloud](https://docs.joobq.io/joobq-cloud.md): Run JoobQ workers and Redis on the cloud infrastructure you choose.
- [Prepare your application](https://docs.joobq.io/joobq-cloud/prepare-your-application.md): Prepare a versioned worker artifact, runtime configuration, and cloud connection budget.
- [Deploy on Kubernetes](https://docs.joobq.io/joobq-cloud/kubernetes.md): Deploy a tested worker image with private Redis access and enough time to stop.
- [Core Concepts](https://docs.joobq.io/core.md): Understand what a job becomes between enqueueing and completion.
- [Queues and workers](https://docs.joobq.io/core/queues-workers.md): Register the queue you intend to consume and size capacity deliberately.
- [Retries and dead letters](https://docs.joobq.io/core/retries-dlq.md): Recover transient failures without turning replay into duplicate side effects.
- [Scheduling](https://docs.joobq.io/core/scheduling.md): Separate a future job from recurring scheduling and durable workflow schedules.
- [Delivery — Preview](https://docs.joobq.io/core/delivery.md): Use explicit admission, leased claims, and receipts without confusing them with legacy queues.
- [Pro Features](https://docs.joobq.io/pro.md): Add coordination and visibility without replacing the concepts you already know.
- [Workflows and activity execution](https://docs.joobq.io/pro/workflows.md): Coordinate dependent work through a persisted history and explicit recovery rules.
- [Workflow DSL — Preview](https://docs.joobq.io/pro/workflow-dsl.md): Build durable workflows with sequential steps and explicit parallel branches.
- [DSL reference](https://docs.joobq.io/pro/workflow-dsl/reference.md): The complete preview authoring surface, with explicit ordering and data references.
- [Lifecycle controls](https://docs.joobq.io/pro/workflow-dsl/lifecycle.md): Use existing lifecycle capabilities through declarative Crystal helpers.
- [Migration guide](https://docs.joobq.io/pro/workflow-dsl/migration.md): Adopt the DSL without silently changing persisted identities or dependency graphs.
- [Distributed coordination](https://docs.joobq.io/pro/coordination.md): Choose batching, uniqueness, and rate limiting for the guarantee you actually need.
- [Metrics, percentiles, alerts, and logs](https://docs.joobq.io/pro/observability.md): Know what each metric measures before using it to make an operational decision.
- [CLI and terminal management](https://docs.joobq.io/pro/management.md): Inspect Core and Pro through the same command center.
- [Configuration](https://docs.joobq.io/configuration.md): Keep queue definitions, environment settings, and deployment secrets separate.
- [Redis connections and resilience](https://docs.joobq.io/configuration/redis.md): Connect every producer and worker to the same verified Redis service.
- [Concurrency and shutdown](https://docs.joobq.io/configuration/concurrency.md): Tune work in flight without confusing fibers, threads, and connection counts.
- [Management access and Pro credentials](https://docs.joobq.io/configuration/access.md): Separate operational authorization from dependency access and licensing.
- [Best Practices](https://docs.joobq.io/best-practices.md): Make repeated work safe, failures visible, and recovery routine.
- [Write idempotent jobs](https://docs.joobq.io/best-practices/idempotency.md): Retries should repeat the attempt without repeating the business effect.
- [Application architecture](https://docs.joobq.io/best-practices/architecture.md): Keep jobs as small adapters around independently testable services.
- [Recovery and migration](https://docs.joobq.io/best-practices/recovery.md): Recover deliberately when processes, networks, or storage fail.
- [Performance testing](https://docs.joobq.io/best-practices/performance.md): Measure completed work, tail latency, and recovery on your own workload.
- [Troubleshooting](https://docs.joobq.io/best-practices/troubleshooting.md): Start with the installed version, then follow the job through its actual processing path.
- [Documentation validation](https://docs.joobq.io/maintainers/validation.md): Reproduce the documentation checks and understand what they do not establish.
- [Automatic releases](https://docs.joobq.io/maintainers/releasing.md)


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://docs.joobq.io/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.


### Reference (joobq/pro-workflows-and-dsl.md)

# JoobQPro: Event-Sourced Workflow Engine, Preview DSL & Durable Primitives

## 1. Declarative Workflow Authoring (`JoobQPro::Workflows::DSL`)

Import `JoobQPro::Workflows::DSL` to author validated `Blueprint`s and `Catalog`s:

```crystal
require "joobq_pro"

include JoobQPro::Workflows::DSL

OrderFulfilment = workflow "order_fulfilment", version: 1, timeout: 15.minutes do
  step :reserve, ReserveInventory,
    retry: retry_policy(attempts: 3, initial: 1.second, backoff: 2.0, maximum: 30.seconds),
    compensate: compensation(ReleaseInventory, input: output(:reserve))

  wait_for :payment_confirmed, signal: :paid, timeout: 1.hour

  parallel do
    step :receipt, SendReceipt, input: output(:reserve)

    sequence do
      step :pack, PackOrder, input: output(:reserve)
      step :ship, ShipOrder, input: output(:pack)
    end
  end

  step :complete, CompleteOrder, input: {
    order_id: input(:order_id),
    tracking: output(:ship, :tracking_number),
  }
end
```

### Activity Contract
Every activity class needs:
1. A zero-argument `initialize`.
2. Exactly one `perform(input : InputType, context : JoobQPro::Workflows::ActivityContext) : OutputType` where `InputType` and `OutputType` are JSON-serializable.
3. Use `context.dedupe_key` (`"<workflow_id>:<step_name>:<attempt>"`) when calling external APIs so retries are idempotent, and `context.heartbeat` for long-running activities.

### Data Reference Helpers
- `input` (`${input}`), `input(:order_id)` (`${input.order_id}`)
- `output(:charge)` (`${steps.charge.output}`), `output(:charge, :receipt_id)` (`${steps.charge.output.receipt_id}`)
- `ref("input.customer.email")` (`${input.customer.email}`)
- Static validation (`DSLValidation.validate!` & `Definition#validate!`) runs Kahn's algorithm cycle detection and verifies that every referenced step is an upstream dependency (not an unfinished parallel sibling).

---

## 2. Pure Functional Engine (`State` + `Decider`) & 6-Step Priority Order

- **`HistoryEvent`**: 36 immutable event variants appended to `joobq_pro:wf:hist:<id>` via `append.lua` (with `snap:<id>` snapshots every 50 events).
- **`Decider.decide(definition, state, now, replaying = false)`** evaluates in strict priority order:
  1. `state.closed?` -> no-op.
  2. `state.compensating` -> runs saga compensations **one at a time in reverse `completion_seq` order** after waiting for any in-flight `Running` activities.
  3. `state.cancel_requested` -> runs `non_cancellable: true` (`Scopes.shielded`) cleanup steps first, then starts saga compensation.
  4. `terminal_failure` -> unwinds on non-retryable step failure.
  5. `continue_now?` -> triggers `WorkflowContinuedAsNew` when `seq >= max_events` and quiescent.
  6. Normal DAG pass (`Pass#run`) + `Updates.decide`.

---

## 3. Enterprise Workflow Capabilities

- **Cancellation & Shielded Scopes (`Scopes`)**: Cancel a named scope (`client.cancel_scope(id, scope, reason:)`) to compensate only that scope's completed steps while the rest of the workflow continues; or mark a scope `non_cancellable: true` so cleanup steps always run before saga unwinding.
- **Validated Updates (`Updates`)**: Synchronous/async validated mutations into a running workflow (`UpdateAccepted` / `UpdateRejected` / `UpdateCompleted`), deduplicated by `update_id` across `continue_as_new` chains, exposed at `${updates.<name>}`.
- **Continue-As-New (`Continuation`)**: Links runs `<root>--r1`, `<root>--r2`, carrying forward unconsumed signals, last 100 update outcomes, search attributes, schedule pointer, and build pin (`BuildPolicy::Pinned` vs `Upgrade`).
- **Search Attributes (`SearchAttributes`)**: `Keyword` (exact + prefix match), `Int`, `Float`, `Bool`, `Time` (up to 20 attrs/run, 8 filter conditions, queried via `attrs_query.lua`).
- **Worker Build IDs (`BuildIds`)**: Routes pinned runs to `wf_activities~<set>`, with `promote_build`, `repin`, `repin_pinned`, and `retire_build`. Unserved compensations fall back to `wf_activities`.
- **DST-Aware Cron & Interval Schedules (`Schedules`)**: 4 overlap policies (`Skip`, `BufferOne`, `AllowAll`, `CancelPrevious`), deterministic run IDs `<schedule_id>@<nominal_ms>`, CRC32 jitter, `trigger`, and `backfill`.
- **History Archival & Deterministic Replay (`FileArchive` & `Replay`)**: Atomic `fsync`ed `0600` `.json.gz` files sharded by SHA-256 of run ID. `Replay.run` verifies history determinism against updated definitions before `client.migrate`.

---

## 4. Durable Enterprise Primitives (`Batches`, `UniqueJobs`, `RateLimiting`)

- **Durable Batches (`JoobQPro::Durable::Batches`)**: Backed by `JoobQ::Delivery::Journal(BatchDocument)` with deterministic member/callback attempt IDs and CAS terminal callbacks (`on_complete`, `on_success`, `on_failure`).
- **Durable Unique Jobs (`JoobQPro::Durable::UniqueJobs`)**: Two-phase journaled reservation (`UntilExecuting`, `UntilExecuted`, `WhileLocked`) using canonical JSON argument hashing.
- **Clock-Skew-Safe Rate Limiting (`JoobQPro::RateLimiting`)**: Sliding-window ZSET Lua script using Redis server `TIME`; reschedules rate-limited jobs to `DELAYED_SET` without burning retry attempts.


## Skill: `azu-workflow-and-jobs-architect`

---
name: azu-workflow-and-jobs-architect
description: Architect background jobs, transactional outboxes, distributed sagas, and durable multi-step workflows with JoobQ and JoobQ Pro. Use when designing asynchronous tasks, idempotent jobs, encrypted payloads, fan-out batches, saga compensations, signals, timers, child workflows, or replay verification.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.0.0"
---

# Azu Background Jobs & Durable Workflows Architect (`azu-workflow-and-jobs-architect`)

## Overview

Use this skill to choose the right asynchronous execution model in the **Azu Toolkit** and implement fault-tolerant background jobs (`JoobQ::Job`), transactional outboxes (`CQL` + `JoobQ`), and durable event-sourced workflows (`JoobQPro::Workflows::DSL`).

---

## 1. Decision Matrix: Job vs Batch vs Workflow

| Pattern | Use When | Key Primitive |
|---------|----------|---------------|
| **Single `JoobQ::Job`** | Single atomic side effect (send email, webhook, resize image, sync record) | `include JoobQ::Job` |
| **Transactional Outbox + `JoobQ::Job`** | Enqueueing a job must be atomic with a PostgreSQL `CQL` database mutation | CQL `outbox_events` table + Relay Worker |
| **`JoobQPro` Batch Fan-Out/Fan-In** | Processing N independent items in parallel with an aggregate completion callback | `JoobQPro::Batch` |
| **`JoobQPro::Workflows::DSL` Saga** | Multi-step business processes across services needing compensating rollbacks on failure | `step ... compensate:` |
| **`JoobQPro::Workflows::DSL` Long-Running** | Processes waiting hours/days for human approval (`wait_for`), timers (`timer`), or recurring loops (`continue_as_new`) | `JoobQPro::Workflows::DSL` |

---

## 2. The 6 Golden Rules of `JoobQ` & `JoobQPro`

1. **Thin, Primitive Payloads**: Pass scalar IDs (`user_id : Int64`, `order_id : String`), never full CQL models, sockets, or mutable class references.
2. **Idempotency is Mandatory**: Because Crystal timeouts cancel the waiting fiber cooperatively while a blocking IO call may still finish, every `perform` or `step` block MUST be idempotent. Propagate `ctx.dedupe_key` (`"<run_id>:<step_name>:<attempt>"`) to external APIs (`Idempotency-Key` header) and database upserts.
3. **Protect Sensitive Fields**: Annotate PII/PHI with `@[JoobQ::Encrypted]` (AES-256-GCM at rest in Redis) and ephemeral tokens with `@[JoobQ::Secret]` (redacted in logs/UI/DLQ).
4. **Deterministic Workflow Orchestration**: Inside `JoobQPro::Workflows::DSL` orchestration blocks, never call `Time.utc`, `Random.rand`, `sleep`, or raw HTTP/DB calls directly. Put side effects inside `step` blocks and use `ctx.now` and `timer`.
5. **Non-Cancellable Cleanup**: Wrap critical resource cleanup or saga compensations in `Scopes.shielded { ... }` or `step :cleanup, non_cancellable: true` so workflow cancellation does not abort cleanup mid-flight.
6. **Shutdown Order**: Always call `JoobQPro.shutdown` **before** `JoobQ.shutdown` so active workflow continuations and outbox flushes finish before Redis queues close.

---

## 3. Transactional Outbox Pattern (`CQL` -> `JoobQ`)

Because PostgreSQL (`CQL`) and Redis (`JoobQ`) do not share a 2-phase commit, never call `MyJob.enqueue(...)` inside a database transaction if a crash between `COMMIT` and Redis `LPUSH` would lose the job. Instead:

1. Insert an `OutboxEvent` row inside the same `CQL` transaction as your domain model mutation.
2. Have a lightweight Outbox Relay worker claim pending rows (`SELECT ... FOR UPDATE SKIP LOCKED`), enqueue them into `JoobQ` with a deterministic idempotency key, and mark `published_at = Time.utc`.

See [references/workflow-dsl-and-outbox-recipes.md](references/workflow-dsl-and-outbox-recipes.md) for the complete CQL + JoobQ outbox implementation.

---

## 4. Durable Saga & Human-in-the-Loop Workflow Template

```crystal
class SubscriptionUpgradeWorkflow
  include JoobQPro::Workflows::DSL

  workflow "billing.subscription_upgrade", version: 1, queue: "workflows"

  search_attribute :tenant_id, :keyword
  search_attribute :plan_tier, :keyword

  def execute(ctx : WorkflowContext, tenant_id : String, target_plan : String)
    ctx.upsert_search_attributes({"tenant_id" => tenant_id, "plan_tier" => target_plan})

    proration_cents = step :calculate_proration, retries: 3 do |step_ctx|
      BillingService.calculate_proration(tenant_id, target_plan)
    end

    if proration_cents > 100_000 # Require finance approval over $1,000
      step :notify_finance_approvers do |step_ctx|
        NotificationService.request_approval(tenant_id, proration_cents, idempotency_key: step_ctx.dedupe_key)
      end

      approval = wait_for "finance_approval", timeout: 48.hours
      if approval.nil? || approval["approved"]?.try(&.as_bool) != true
        return {"status" => "rejected_or_timed_out"}
      end
    end

    charge_id = step :charge_payment_method,
      retries: 3,
      backoff: :exponential,
      compensate: ->(c_ctx : StepContext, chg_id : String) {
        BillingService.refund_charge(chg_id, idempotency_key: c_ctx.dedupe_key)
      } do |step_ctx|
      BillingService.charge(tenant_id, proration_cents, idempotency_key: step_ctx.dedupe_key)
    end

    step :provision_entitlements,
      retries: 5,
      compensate: ->(c_ctx : StepContext, _res : Bool) {
        EntitlementService.rollback_plan(tenant_id, idempotency_key: c_ctx.dedupe_key)
      } do |step_ctx|
      EntitlementService.activate_plan(tenant_id, target_plan, idempotency_key: step_ctx.dedupe_key)
    end

    {"status" => "upgraded", "charge_id" => charge_id}
  end
end
```

---

## References

- **[references/workflow-dsl-and-outbox-recipes.md](references/workflow-dsl-and-outbox-recipes.md)** — Complete code recipes for CQL + JoobQ transactional outbox, encrypted/secret job payloads, `parallel` + `sequence` + `child` workflows, validated `update` handlers, `continue_as_new`, and `Replay.run` determinism specs.


### Reference (azu-workflow-and-jobs-architect/workflow-dsl-and-outbox-recipes.md)

# Transactional Outbox, Encrypted Jobs & Durable Workflow Recipes

## 1. Transactional Outbox (`CQL` Transaction -> `JoobQ`)

### 1.1 Migration for `outbox_events`

```crystal
class CreateOutboxEvents < CQL::Migration(2026110301)
  def up
    schema.table :outbox_events do
      primary :id, Int64, auto_increment: true
      column :aggregate_type, String
      column :aggregate_id, String
      column :job_queue, String
      column :job_payload, String
      column :dedupe_key, String
      column :created_at, Time
      column :published_at, Time, null: true

      index [:published_at, :id]
      index [:dedupe_key], unique: true
    end
    schema.outbox_events.create!
  end

  def down
    schema.outbox_events.drop!
  end
end
```

### 1.2 Writing Domain Mutation + Outbox Row Atomically

```crystal
AppDB.transaction do |tx|
  order = Order.create!(
    tenant_id: tenant_id,
    amount_cents: 4900,
    status: "pending_fulfillment"
  )

  job = FulfillOrderJob.new(order_id: order.id.not_nil!, tenant_id: tenant_id)

  OutboxEvent.create!(
    aggregate_type: "Order",
    aggregate_id: order.id.to_s,
    job_queue: "fulfillment",
    job_payload: job.to_json,
    dedupe_key: "order:#{order.id}:fulfill",
    created_at: Time.utc
  )
end
```

---

## 2. Encrypted & Redacted Job Payloads (`@[JoobQ::Encrypted]`, `@[JoobQ::Secret]`)

```crystal
struct SendWireTransferJob
  include JoobQ::Job

  @queue   = "payments_critical"
  @retries = 5

  getter transfer_id : Int64

  # Encrypted with AES-256-GCM before storing in Redis; decrypted automatically in worker
  @[JoobQ::Encrypted]
  getter iban_number : String

  # Redacted as "[REDACTED]" in structured logs, error trackers, and JoobQ UI
  @[JoobQ::Secret]
  getter partner_api_key : String

  def initialize(@transfer_id : Int64, @iban_number : String, @partner_api_key : String)
  end

  def perform
    JoobQ::UniqueJob.acquire(key: "wire:#{@transfer_id}", ttl: 30.minutes) do
      WirePartnerClient.submit(
        transfer_id: @transfer_id,
        iban: @iban_number,
        api_key: @partner_api_key
      )
    end
  end
end
```

---

## 3. Advanced Workflow Patterns (`update`, `child`, `Scopes.shielded`, `continue_as_new`, `Replay.run`)

### 3.1 Validated Synchronous Workflow Updates (`update`)

Allow API callers to mutate a running workflow's state synchronously and receive a validated response:

```crystal
class OrderFulfillmentWorkflow
  include JoobQPro::Workflows::DSL

  workflow "orders.fulfillment", version: 1

  @shipping_address : String = ""
  @shipped : Bool = false

  update "change_shipping_address",
    validate: ->(new_address : String) {
      raise ArgumentError.new("Address cannot be empty") if new_address.strip.empty?
      raise "Cannot change address after shipment" if @shipped
    } do |ctx, new_address : String|
    @shipping_address = new_address
    step :sync_address_to_wms do |step_ctx|
      WmsClient.update_address(ctx.workflow_id, new_address, idempotency_key: step_ctx.dedupe_key)
    end
    {"status" => "address_updated", "address" => @shipping_address}
  end

  def execute(ctx : WorkflowContext, initial_address : String)
    @shipping_address = initial_address
    wait_for "warehouse_packed", timeout: 24.hours
    @shipped = true

    # Shielded block guarantees carrier label creation + DB update complete together even if cancelled
    Scopes.shielded do
      step :purchase_shipping_label, non_cancellable: true do |step_ctx|
        CarrierClient.buy_label(ctx.workflow_id, @shipping_address, idempotency_key: step_ctx.dedupe_key)
      end
    end
  end
end
```

### 3.2 Perpetual Polling Workflows with `continue_as_new`

Prevent unbounded event history growth in recurring workflows:

```crystal
class QuotaReconcilerWorkflow
  include JoobQPro::Workflows::DSL

  workflow "ops.quota_reconciler", version: 1

  def execute(ctx : WorkflowContext, tenant_id : String, iteration : Int32 = 0)
    step :reconcile_usage do |step_ctx|
      UsageReconciler.run(tenant_id, idempotency_key: step_ctx.dedupe_key)
    end

    timer 1.hour

    # Compact history every 24 iterations (once per day)
    if iteration >= 24 || ctx.history_size > 1_000
      ctx.continue_as_new(tenant_id, 0)
    else
      ctx.continue_as_new(tenant_id, iteration + 1)
    end
  end
end
```

### 3.3 Deterministic Replay Spec (`Replay.run`)

Add a replay test to CI whenever modifying an existing workflow version:

```crystal
describe SubscriptionUpgradeWorkflow do
  it "replays production event histories without non-determinism errors" do
    history = File.read("spec/fixtures/workflows/subscription_upgrade_v1.json")
    result = JoobQPro::Workflows::Replay.run(SubscriptionUpgradeWorkflow, history_json: history)
    result.deterministic?.should be_true
  end
end
```

