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
