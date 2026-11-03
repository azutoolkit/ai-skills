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
