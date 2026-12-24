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
- **Every documentation page**, generated from the repository's `docs/`: read [references/docs-index.md](./references/docs-index.md). Each entry links the page on https://azutoolkit.org/docs/ and names its `docs/` path, which is in `lib/joobq/docs/` of a project at the installed version.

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


### Reference (joobq/docs-index.md)

# JoobQ documentation

Generated by `scripts/sync_docs.py` from [azutoolkit/joobq](https://github.com/azutoolkit/joobq) `docs/` (default branch). Do not edit by hand.

Each page is on the portal at https://azutoolkit.org/docs/joobq/ and in the repository at `docs/<page>.md`. In a project with `joobq` installed the same page, at the installed version, is `lib/joobq/docs/<page>.md`: read that one when it exists.

## Start

- [Introduction](https://azutoolkit.org/docs/joobq/): Background jobs, durable workflows and a self-hosted operations console for Crystal applications. (`docs/README.md`)

## Tutorials

- [Tutorials](https://azutoolkit.org/docs/joobq/tutorials/): Lessons that take you from an empty project to a working result, one step at a time. (`docs/tutorials/README.md`)
  - [Your first background job](https://azutoolkit.org/docs/joobq/tutorials/first-background-job): Run your first typed background job with Crystal and Redis, in under five minutes. (`docs/tutorials/first-background-job.md`)
  - [Your first Pro workflow](https://azutoolkit.org/docs/joobq/tutorials/first-pro-workflow): Run one activity through the Pro workflow engine and read its result. (`docs/tutorials/first-pro-workflow.md`)
  - [Build a parallel workflow with the DSL](https://azutoolkit.org/docs/joobq/tutorials/parallel-workflow-dsl): Build a workflow whose receipt step and settlement timer run in parallel after the order step. (`docs/tutorials/parallel-workflow-dsl.md`)

## How-to Guides

- [How-to Guides](https://azutoolkit.org/docs/joobq/how-to/): Steps for one task each, from installing JoobQ to running it in production. (`docs/how-to/README.md`)
  - [Install JoobQ and its prerequisites](https://azutoolkit.org/docs/joobq/how-to/install): Install Crystal, Redis and the JoobQ shard, and check that each one works. (`docs/how-to/install.md`)
  - [Use JoobQ in an Azu application](https://azutoolkit.org/docs/joobq/how-to/use-joobq-in-azu): Generate jobs and inspect the same application configuration from the CLI. (`docs/how-to/use-joobq-in-azu.md`)
  - [Write and enqueue jobs](https://azutoolkit.org/docs/joobq/how-to/write-and-enqueue-jobs): Write a typed job, admit work, and keep retries safe. (`docs/how-to/write-and-enqueue-jobs.md`)
  - [Delay and schedule jobs](https://azutoolkit.org/docs/joobq/how-to/schedule-jobs): Run one job later, or enqueue a job at a fixed interval, so that it is processed by the queue's workers. (`docs/how-to/schedule-jobs.md`)
  - [Configure queues and worker counts](https://azutoolkit.org/docs/joobq/how-to/configure-queues): Give each job type its queue and worker count, and keep urgent work on a queue of its own. (`docs/how-to/configure-queues.md`)
  - [Tune concurrency and shutdown](https://azutoolkit.org/docs/joobq/how-to/tune-concurrency-and-shutdown): Tune work in flight without confusing fibers, threads, and connection counts. (`docs/how-to/tune-concurrency-and-shutdown.md`)
  - [Set retries and handle failures](https://azutoolkit.org/docs/joobq/how-to/handle-failures): Choose retries, compensation, and replay based on what actually happened. (`docs/how-to/handle-failures.md`)
  - [Configure an application](https://azutoolkit.org/docs/joobq/how-to/configure-an-application): Give producers, workers, and inspection tools one predictable boot configuration. (`docs/how-to/configure-an-application.md`)
  - [Connect to Redis](https://azutoolkit.org/docs/joobq/how-to/connect-to-redis): Connect every producer and worker to the same verified Redis service. (`docs/how-to/connect-to-redis.md`)
  - [Run workers](https://azutoolkit.org/docs/joobq/how-to/run-workers): Start the correct runtime, check progress, and stop it deliberately. (`docs/how-to/run-workers.md`)
  - [Use clients and producers](https://azutoolkit.org/docs/joobq/how-to/use-clients-and-producers): Admit jobs and interact with workflow runs without starting another worker. (`docs/how-to/use-clients-and-producers.md`)
  - [Write idempotent jobs](https://azutoolkit.org/docs/joobq/how-to/write-idempotent-jobs): Retries should repeat the attempt without repeating the business effect. (`docs/how-to/write-idempotent-jobs.md`)
  - [Keep jobs thin](https://azutoolkit.org/docs/joobq/how-to/thin-jobs): Keep a job small so its business operation is easy to test and reuse. (`docs/how-to/thin-jobs.md`)
  - [Enqueue from a transactional outbox](https://azutoolkit.org/docs/joobq/how-to/transactional-outbox): Bridge a database transaction and Redis admission without hiding the crash window. (`docs/how-to/transactional-outbox.md`)
  - [Add Pro to an existing application](https://azutoolkit.org/docs/joobq/how-to/add-pro): Load JoobQ Pro in an application that already uses JoobQ, switch on one Pro feature, and move over from the retired joobq_pro shard. (`docs/how-to/add-pro.md`)
  - [Rate-limit a job class](https://azutoolkit.org/docs/joobq/how-to/rate-limit-a-job-class): Limit how often a job class starts across every worker process, with Pro's rate limiter. (`docs/how-to/rate-limit-a-job-class.md`)
  - [Run cron and recurring jobs](https://azutoolkit.org/docs/joobq/how-to/run-cron-and-recurring-jobs): Run work on a cron pattern or an interval so that each run is a queued job with retries. (`docs/how-to/run-cron-and-recurring-jobs.md`)
  - [Build and run workflows](https://azutoolkit.org/docs/joobq/how-to/build-and-run-workflows): Build a typed workflow, start a run, and follow its result through the existing engine. (`docs/how-to/build-and-run-workflows.md`)
  - [Wait for approval](https://azutoolkit.org/docs/joobq/how-to/wait-for-approval): Pause a workflow for an external decision without holding an activity open. (`docs/how-to/wait-for-approval.md`)
  - [Fan out and join](https://azutoolkit.org/docs/joobq/how-to/fan-out-and-join): Run independent workflow branches together and join them before continuing. (`docs/how-to/fan-out-and-join.md`)
  - [Compensate with a saga](https://azutoolkit.org/docs/joobq/how-to/sagas-and-compensation): Recover from a later failure with explicit compensating operations. (`docs/how-to/sagas-and-compensation.md`)
  - [Test workflows](https://azutoolkit.org/docs/joobq/how-to/test-workflows): Test business behavior, graph structure, and real worker execution separately. (`docs/how-to/test-workflows.md`)
  - [Migrate to the workflow DSL](https://azutoolkit.org/docs/joobq/how-to/migrate-to-the-workflow-dsl): Adopt the DSL without silently changing persisted identities or dependency graphs. (`docs/how-to/migrate-to-the-workflow-dsl.md`)
  - [Pause queues during an outage](https://azutoolkit.org/docs/joobq/how-to/pause-queues-during-an-outage): Stop workers from taking new jobs from a queue while a dependency is down, and start them again afterwards. (`docs/how-to/pause-queues-during-an-outage.md`)
  - [Deploy and scale workers](https://azutoolkit.org/docs/joobq/how-to/deploy-workers): Run a separate worker service with explicit startup and shutdown ownership. (`docs/how-to/deploy-workers.md`)
  - [Prepare a cloud deployment](https://azutoolkit.org/docs/joobq/how-to/prepare-a-cloud-deployment): Prepare a versioned worker artifact, runtime configuration, and cloud connection budget. (`docs/how-to/prepare-a-cloud-deployment.md`)
  - [Deploy on Kubernetes](https://azutoolkit.org/docs/joobq/how-to/deploy-on-kubernetes): Deploy a tested worker image with private Redis access and enough time to stop. (`docs/how-to/deploy-on-kubernetes.md`)
  - [Set up Redis and recovery](https://azutoolkit.org/docs/joobq/how-to/redis-and-recovery): Protect queue history and prove that a backup can restore useful work. (`docs/how-to/redis-and-recovery.md`)
  - [Operate and upgrade](https://azutoolkit.org/docs/joobq/how-to/operate-and-upgrade): Monitor completed work and deploy changes without abandoning old runs. (`docs/how-to/operate-and-upgrade.md`)
  - [Recover and migrate](https://azutoolkit.org/docs/joobq/how-to/recover-and-migrate): Recover deliberately when processes, networks, or storage fail. (`docs/how-to/recover-and-migrate.md`)
  - [Measure performance](https://azutoolkit.org/docs/joobq/how-to/measure-performance): Measure completed work, tail latency, and recovery on your own workload. (`docs/how-to/measure-performance.md`)
  - [Troubleshoot](https://azutoolkit.org/docs/joobq/how-to/troubleshoot): Start with the installed version, then follow the job through its actual processing path. (`docs/how-to/troubleshoot.md`)
  - [Secure management access](https://azutoolkit.org/docs/joobq/how-to/secure-management-access): Turn on Core's HTTP management API with bearer tokens for the roles you need, and check that each role gets what it should. (`docs/how-to/secure-management-access.md`)

## Reference

- [Reference](https://azutoolkit.org/docs/joobq/reference/): Exact names, defaults, commands, routes and roles, as the code defines them. (`docs/reference/README.md`)
  - [Compatibility](https://azutoolkit.org/docs/joobq/reference/compatibility): What JoobQ's version numbers promise, how deprecations work, which Redis, Crystal and JoobQ versions are supported, and how security fixes are announced. (`docs/reference/compatibility.md`)
  - [Open Source vs Pro vs JoobQUI feature matrix](https://azutoolkit.org/docs/joobq/reference/feature-matrix): Which feature is in the core, in JoobQ Pro and in the JoobQUI console, row by row. (`docs/reference/feature-matrix.md`)
  - [Configuration](https://azutoolkit.org/docs/joobq/reference/configuration): Every JoobQ Core setting (JoobQ.configure properties, YAML keys, JOOBQ_* and REDIS_* environment variables) with its default, and the Pro variables. (`docs/reference/configuration.md`)
  - [Core API](https://azutoolkit.org/docs/joobq/reference/core-api): The public Crystal API of JoobQ Core (the frozen members are listed on [Public API](public-api.md); jobs, queues, workers, dead letters, lifecycle) and its HTTP management routes. (`docs/reference/core-api.md`)
  - [Public API](https://azutoolkit.org/docs/joobq/reference/public-api): The public Crystal API of JoobQ Core that is frozen for 1.0, what is deprecated, and what is not covered. (`docs/reference/public-api.md`)
  - [Error codes](https://azutoolkit.org/docs/joobq/reference/error-codes): The diagnostic codes JoobQ Core puts at the end of its own error messages, with what each means and what to do. (`docs/reference/error-codes.md`)
  - [Delivery guarantees](https://azutoolkit.org/docs/joobq/reference/delivery-guarantees): What JoobQ Core promises after each failure, when a job body can run twice, and what it does not guarantee. (`docs/reference/delivery-guarantees.md`)
  - [Pro API](https://azutoolkit.org/docs/joobq/reference/pro-api): The public Crystal API of JoobQ Pro beyond the workflow DSL: the workflow worker and client, schedules, rate limits, batches, unique jobs and metrics. (`docs/reference/pro-api.md`)
  - [Workflow DSL](https://azutoolkit.org/docs/joobq/reference/workflow-dsl): The complete preview authoring surface, with explicit ordering and data references. (`docs/reference/workflow-dsl.md`)
  - [Workflow lifecycle controls](https://azutoolkit.org/docs/joobq/reference/workflow-lifecycle-controls): Use existing lifecycle capabilities through declarative Crystal helpers. (`docs/reference/workflow-lifecycle-controls.md`)
  - [Azu CLI and terminal dashboard](https://azutoolkit.org/docs/joobq/reference/azu-cli-and-terminal): The JoobQ commands of Azu CLI 0.1.79 and their options, as `azu <command> --help` prints them, and the keys of the terminal dashboard. (`docs/reference/azu-cli-and-terminal.md`)

## Explanation

- [Explanation](https://azutoolkit.org/docs/joobq/explanation/): How JoobQ works and why it is built this way. (`docs/explanation/README.md`)
  - [Why JoobQ](https://azutoolkit.org/docs/joobq/explanation/why-joobq): What JoobQ is good at, for whom, and how to check the claims on your own hardware. (`docs/explanation/why-joobq.md`)
  - [Architecture at a glance](https://azutoolkit.org/docs/joobq/explanation/application-architecture): Where Core, Pro and JoobQUI run, what each keeps in Redis and PostgreSQL, and how a job flows from a request to a worker. (`docs/explanation/application-architecture.md`)
  - [Open Source vs Pro vs JoobQUI](https://azutoolkit.org/docs/joobq/explanation/pro-features): What the core, JoobQ Pro and the JoobQUI console each add, and how a team grows from one to the next. (`docs/explanation/pro-features.md`)
  - [Jobs and payloads](https://azutoolkit.org/docs/joobq/explanation/job-lifecycle): What a JoobQ job is, what its stored JSON holds, and the states it moves through. (`docs/explanation/job-lifecycle.md`)
  - [Queues and priorities](https://azutoolkit.org/docs/joobq/explanation/queues-and-workers): How JoobQ queues order work, and why priority means separate queues with their own workers. (`docs/explanation/queues-and-workers.md`)
  - [Workers and concurrency](https://azutoolkit.org/docs/joobq/explanation/workers-and-concurrency): How many jobs a JoobQ process runs at once, and how it stops without losing work. (`docs/explanation/workers-and-concurrency.md`)
  - [Retries, backoff and the DLQ](https://azutoolkit.org/docs/joobq/explanation/retries-and-dead-letters): How JoobQ retries a failed job, how long it waits between attempts, and what the dead letter queue keeps. (`docs/explanation/retries-and-dead-letters.md`)
  - [Cron and recurring jobs](https://azutoolkit.org/docs/joobq/explanation/delayed-and-recurring-jobs): The four ways JoobQ runs work later or repeatedly, and which of them use the queue, retries and the DLQ. (`docs/explanation/delayed-and-recurring-jobs.md`)
  - [Rate limiting and throttling](https://azutoolkit.org/docs/joobq/explanation/rate-limiting-and-throttling): Core's per-process queue throttle and Pro's cross-process rate limiter, and which one protects a shared API. (`docs/explanation/rate-limiting-and-throttling.md`)
  - [Reliability and recovery](https://azutoolkit.org/docs/joobq/explanation/reliability-and-recovery): Why background work can run twice, which identities JoobQ gives you to recognise a repeat, and what Redis and a restart can and cannot recover. (`docs/explanation/reliability-and-recovery.md`)
  - [Workflows and sagas](https://azutoolkit.org/docs/joobq/explanation/durable-workflows): How a Pro workflow keeps its state in a history, runs steps as activities, and undoes completed steps when a later one fails. (`docs/explanation/durable-workflows.md`)
  - [Batches and unique jobs](https://azutoolkit.org/docs/joobq/explanation/distributed-coordination): Pro's durable batches and unique admission, what they guarantee, and what they leave to you. (`docs/explanation/distributed-coordination.md`)
  - [Delivery](https://azutoolkit.org/docs/joobq/explanation/delivery): Core's opt-in Delivery runtime, with request identities, leases and receipts, and how it differs from ordinary queues. (`docs/explanation/delivery.md`)
  - [Live observability and metrics](https://azutoolkit.org/docs/joobq/explanation/metrics-and-observability): Which signals Core, Pro and JoobQUI record, where each one lives, and which of them a Prometheus server can scrape. (`docs/explanation/metrics-and-observability.md`)

## Maintainers

- [Documentation validation](https://azutoolkit.org/docs/joobq/validation): Reproduce the documentation checks and understand what they do not establish. (`docs/validation.md`)
- [Automatic releases](https://azutoolkit.org/docs/joobq/releasing) (`docs/releasing.md`)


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
description: Architect background jobs, transactional outboxes, distributed sagas, and durable multi-step workflows with JoobQ and JoobQ Pro, and an Azu app's durable runs (azu/runs - approval steps, Runs.memo, Azu::LLM.call model steps). Use when designing asynchronous tasks, work an agent starts and a person approves, model calls inside a process, idempotent jobs, encrypted payloads, fan-out batches, saga compensations, signals, timers, child workflows, or replay verification.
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
| **Azu durable run (`azu/runs`)** | The same workflows inside an Azu app, with who started it (a person, or an agent and its delegator), a person's `approval`, and status only its actor may read | `Azu::Runs.define` |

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

## 5. Durable Runs in an Azu App (`azu/runs`, azu 1.15.0)

`require "azu/runs"` (joobq `~> 0.9`, `require "joobq/pro"`, Redis) wraps JoobQ Pro workflows. It adds who started a
run, a person's approval, a step's context, and the rules for who may read, cancel and decide it. Read
`lib/azu/docs/reference/api/runs.md` ([Runs](https://azutoolkit.org/docs/azu/reference/api/runs)) and `llm.md`
([LLM calls](https://azutoolkit.org/docs/azu/reference/api/llm)).

```crystal
Azu::Runs.define "expense-approval", timeout: 7.days do
  step :classify, Classify, retry: retry_policy(attempts: 3), compensate: compensation(Unclassify)
  approval :review, by: Azu::Access.role("approver"), timeout: 2.days
  step :reimburse, Reimburse, input: input, compensate: compensation(Refund)
  step :record, Record, input: input
end

id = Azu::Runs.start("expense-approval", {id: expense.id}, principal: principal!, id: expense.run_id)
Azu::Runs.approve(id, "review", principal: approver, approve: true, note: "receipt checked")
```

- **Generate it:** `azu g run Refund prepare confirm:approval issue` (azu CLI 0.3.0, azu 1.25) writes `src/runs/refund_run.cr`
  with one activity per step, a spec, and the runs worker in `src/worker.cr`. `name:approval` is a step a person
  decides. Write the steps and their compensations.
- **Declare once, at load time,** in a file the web process and the worker (`Azu::Runs.worker.start`) both require.
- **Start with an id of your own:** starting an id that exists does nothing, so a retried request starts one run.
- **`approval`** waits for `Runs.approve`. A "no", or no answer within `timeout`, fails the run, and later steps
  read the decision with `output(:review, :by)`. `Runs.approve` refuses every agent whatever `by:` says, so call it
  from an endpoint that authenticated the person (`humans_only!`).
- **Inside an activity,** `Azu::Runs.current` has `run_id`, `step`, `attempt`, `actor` (id, `agent?`, `delegator`,
  `request_id`) and `dedupe_key`. Each attempt is tagged with the request that started the run.
- **`Runs.memo(key) { ... }`** keeps a step's answer per run, step and key. A retried attempt gets it back instead of
  calling again; an exception is not stored. Use it around a charge or any call that costs money.
- **Model steps:** `Azu::LLM.call(model: "...", prompt: prompt) { |call| ... }`. The block calls the app's own client,
  reports `call.tokens(input, output)` and answers the result. Each call is recorded as an `Instrumentation::LLMEvent` (model, prompt SHA-256,
  tokens, `ok`/`error`/`replayed`), never with the prompt's text. Inside a step it goes through `Runs.memo`.
- **Reading runs:** `Runs.status`, `list`, `wait`, `output` and `cancel` answer the actor, the person an agent acted
  for, and whom `config.visible` admits. A `Runs::Status` carries names, states and errors, never input or output.
  `config.actor_check` stops a run whose agent was revoked.
- **Check the definitions without running them:** `azu verify`'s `models` step (`require "azu/verify"`) reports a
  wait with no timeout, a `continue_as_new` that never ends, and an activity with no `compensate:` before a step that
  can fail. `azu runs:list|show|cancel|approve` work with runs from the terminal.
- **Tests:** the simulator does not run runs (Redis Lua). Test against a Redis of the test's own, in a namespace of
  its own (`Runs.store = JoobQPro::Workflows::Store.new(redis, namespace: ...)`).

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

