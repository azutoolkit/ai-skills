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
