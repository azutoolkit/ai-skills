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
