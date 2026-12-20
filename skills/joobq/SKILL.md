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
